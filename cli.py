
from __future__ import annotations
import argparse
from pathlib import Path
from .engine import load_and_prepare, reconcile, export_report

def main():
    parser = argparse.ArgumentParser(
        description="Concilia guias faturadas com extratos de pagamento de convênios."
    )
    parser.add_argument("--guias", default="data/input/guias_faturadas.csv", help="CSV/XLSX de guias faturadas")
    parser.add_argument("--pagamentos", default="data/input/extratos_pagamento.csv", help="CSV/XLSX de pagamentos")
    parser.add_argument("--saida", default="data/output/relatorio_conciliacao.xlsx", help="Caminho do relatório Excel")
    parser.add_argument("--data-referencia", default=None, help="Data-base no formato AAAA-MM-DD")
    parser.add_argument("--prazo-atraso", type=int, default=30, help="Dias até classificar guia sem pagamento como atrasada")
    args = parser.parse_args()

    guides, payments = load_and_prepare(args.guias, args.pagamentos)
    results = reconcile(guides, payments, as_of=args.data_referencia, overdue_days=args.prazo_atraso)
    output = export_report(results, args.saida)

    print("\\nCONCILIAÇÃO CONCLUÍDA")
    print(results["resumo"].to_string(index=False))
    print(f"\\nRelatório gerado em: {output.resolve()}")

if __name__ == "__main__":
    main()
