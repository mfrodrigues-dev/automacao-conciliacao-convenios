
import pandas as pd
from reconciliation.engine import reconcile

def test_reconcile_statuses_and_unmatched_payment():
    guides = pd.DataFrame([
        {"guia_id":"A1","convenio":"X","data_faturamento":pd.Timestamp("2026-01-01"),"valor_faturado":100.0},
        {"guia_id":"A2","convenio":"X","data_faturamento":pd.Timestamp("2026-01-01"),"valor_faturado":200.0},
        {"guia_id":"A3","convenio":"Y","data_faturamento":pd.Timestamp("2026-01-01"),"valor_faturado":50.0},
    ])
    payments = pd.DataFrame([
        {"pagamento_id":"P1","guia_id":"A1","convenio":"X","data_pagamento":pd.Timestamp("2026-01-10"),"valor_pago":100.0},
        {"pagamento_id":"P2","guia_id":"A2","convenio":"X","data_pagamento":pd.Timestamp("2026-01-10"),"valor_pago":120.0},
        {"pagamento_id":"P3","guia_id":"Z9","convenio":"Y","data_pagamento":pd.Timestamp("2026-01-10"),"valor_pago":10.0},
    ])
    result = reconcile(guides, payments, as_of="2026-02-15", overdue_days=30)
    statuses = dict(zip(result["conciliacao"]["guia_id"], result["conciliacao"]["status"]))
    assert statuses["A1"] == "PAGO INTEGRALMENTE"
    assert statuses["A2"] == "PAGAMENTO PARCIAL / GLOSA"
    assert statuses["A3"] == "ATRASADO"
    assert len(result["pagamentos_sem_guia"]) == 1
