
from __future__ import annotations

from pathlib import Path
from typing import Iterable
import pandas as pd

GUIDE_REQUIRED = {"guia_id", "convenio", "data_faturamento", "valor_faturado"}
PAYMENT_REQUIRED = {"pagamento_id", "guia_id", "convenio", "data_pagamento", "valor_pago"}

def _read_table(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, dtype={"guia_id": "string", "pagamento_id": "string"})
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, dtype={"guia_id": "string", "pagamento_id": "string"})
    raise ValueError("Formato não suportado. Utilize CSV ou Excel (.xlsx).")

def _validate_columns(df: pd.DataFrame, required: set[str], label: str) -> None:
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes em {label}: {', '.join(sorted(missing))}")

def _clean_text(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.upper()

def load_and_prepare(guide_path: str | Path, payment_path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    guides = _read_table(guide_path)
    payments = _read_table(payment_path)

    _validate_columns(guides, GUIDE_REQUIRED, "guias")
    _validate_columns(payments, PAYMENT_REQUIRED, "pagamentos")

    guides = guides.copy()
    payments = payments.copy()

    for col in ("guia_id", "convenio"):
        guides[col] = _clean_text(guides[col])
        payments[col] = _clean_text(payments[col])

    guides["data_faturamento"] = pd.to_datetime(guides["data_faturamento"], errors="coerce", format="mixed", dayfirst=True)
    payments["data_pagamento"] = pd.to_datetime(payments["data_pagamento"], errors="coerce", format="mixed", dayfirst=True)
    guides["valor_faturado"] = pd.to_numeric(guides["valor_faturado"], errors="coerce")
    payments["valor_pago"] = pd.to_numeric(payments["valor_pago"], errors="coerce")

    if guides[["data_faturamento", "valor_faturado"]].isna().any().any():
        raise ValueError("Há datas ou valores inválidos na planilha de guias.")
    if payments[["data_pagamento", "valor_pago"]].isna().any().any():
        raise ValueError("Há datas ou valores inválidos na planilha de pagamentos.")
    if guides["guia_id"].isna().any() or payments["guia_id"].isna().any():
        raise ValueError("O identificador da guia não pode estar vazio.")
    if (guides["valor_faturado"] < 0).any() or (payments["valor_pago"] < 0).any():
        raise ValueError("Os valores não podem ser negativos.")

    if guides["guia_id"].duplicated().any():
        raise ValueError("A planilha de guias contém guia_id duplicado. Cada guia deve aparecer uma vez.")
    if payments["pagamento_id"].duplicated().any():
        raise ValueError("A planilha de pagamentos contém pagamento_id duplicado.")

    return guides, payments

def reconcile(guides: pd.DataFrame, payments: pd.DataFrame, as_of: str | pd.Timestamp | None = None,
              overdue_days: int = 30, tolerance: float = 0.01) -> dict[str, pd.DataFrame]:
    """Reconcile payment totals against each billed guide.

    Matching key: guia_id + convenio. Multiple payment rows for one guide are
    aggregated. A guide with no payment is marked overdue only after overdue_days.
    """
    if as_of is None:
        as_of_date = pd.Timestamp.today().normalize()
    else:
        as_of_date = pd.Timestamp(as_of).normalize()

    payment_totals = (
        payments.groupby(["guia_id", "convenio"], dropna=False)
        .agg(valor_pago_total=("valor_pago", "sum"),
             data_ultimo_pagamento=("data_pagamento", "max"),
             quantidade_pagamentos=("pagamento_id", "count"))
        .reset_index()
    )

    matched = guides.merge(payment_totals, on=["guia_id", "convenio"], how="left", indicator=True)
    matched["valor_pago_total"] = matched["valor_pago_total"].fillna(0.0)
    matched["quantidade_pagamentos"] = matched["quantidade_pagamentos"].fillna(0).astype(int)
    matched["saldo_pendente"] = (matched["valor_faturado"] - matched["valor_pago_total"]).round(2)
    matched["dias_desde_faturamento"] = (as_of_date - matched["data_faturamento"].dt.normalize()).dt.days

    def classify(row):
        if row["valor_pago_total"] <= tolerance:
            return "SEM PAGAMENTO" if row["dias_desde_faturamento"] <= overdue_days else "ATRASADO"
        if row["saldo_pendente"] > tolerance:
            return "PAGAMENTO PARCIAL / GLOSA"
        if row["saldo_pendente"] < -tolerance:
            return "PAGAMENTO A MAIOR"
        return "PAGO INTEGRALMENTE"

    matched["status"] = matched.apply(classify, axis=1)
    matched["valor_glosa_ou_pendente"] = matched["saldo_pendente"].clip(lower=0).round(2)
    matched["valor_pago_a_maior"] = (-matched["saldo_pendente"]).clip(lower=0).round(2)

    payment_keys = guides[["guia_id", "convenio"]].drop_duplicates()
    unmatched_payments = payments.merge(payment_keys, on=["guia_id", "convenio"], how="left", indicator=True)
    unmatched_payments = unmatched_payments[unmatched_payments["_merge"] == "left_only"].drop(columns="_merge")

    late_or_unpaid = matched[matched["status"].isin(["ATRASADO", "SEM PAGAMENTO"])].copy()
    summary = pd.DataFrame([{
        "total_guias": int(len(guides)),
        "total_faturado": round(float(guides["valor_faturado"].sum()), 2),
        "total_recebido": round(float(payment_totals["valor_pago_total"].sum()), 2),
        "saldo_pendente_total": round(float(matched["valor_glosa_ou_pendente"].sum()), 2),
        "pagamentos_a_maior": round(float(matched["valor_pago_a_maior"].sum()), 2),
        "guias_pagas_integralmente": int((matched["status"] == "PAGO INTEGRALMENTE").sum()),
        "guias_parciais_ou_glosadas": int((matched["status"] == "PAGAMENTO PARCIAL / GLOSA").sum()),
        "guias_atrasadas": int((matched["status"] == "ATRASADO").sum()),
        "guias_sem_pagamento_no_prazo": int((matched["status"] == "SEM PAGAMENTO").sum()),
        "pagamentos_sem_guia": int(len(unmatched_payments)),
        "data_referencia": as_of_date.date().isoformat()
    }])

    by_insurer = matched.groupby("convenio", dropna=False).agg(
        quantidade_guias=("guia_id", "count"),
        valor_faturado=("valor_faturado", "sum"),
        valor_recebido=("valor_pago_total", "sum"),
        saldo_pendente=("valor_glosa_ou_pendente", "sum")
    ).reset_index()
    for col in ["valor_faturado", "valor_recebido", "saldo_pendente"]:
        by_insurer[col] = by_insurer[col].round(2)

    columns = [
        "guia_id", "convenio", "data_faturamento", "valor_faturado",
        "valor_pago_total", "data_ultimo_pagamento", "quantidade_pagamentos",
        "saldo_pendente", "valor_glosa_ou_pendente", "valor_pago_a_maior",
        "dias_desde_faturamento", "status"
    ]
    return {
        "resumo": summary,
        "conciliacao": matched[columns].sort_values(["status", "convenio", "guia_id"]),
        "por_convenio": by_insurer.sort_values("convenio"),
        "guias_atrasadas_ou_sem_pagamento": late_or_unpaid[columns],
        "pagamentos_sem_guia": unmatched_payments.drop(columns="_merge", errors="ignore"),
    }

def export_report(results: dict[str, pd.DataFrame], output_path: str | Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for sheet_name, frame in results.items():
            frame.to_excel(writer, sheet_name=sheet_name[:31], index=False)
            ws = writer.sheets[sheet_name[:31]]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for column_cells in ws.columns:
                max_length = max((len(str(cell.value)) if cell.value is not None else 0) for cell in column_cells)
                ws.column_dimensions[column_cells[0].column_letter].width = min(max(max_length + 2, 12), 34)
    return output_path
