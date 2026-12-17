# Automated Healthcare Billing Reconciliation
### Conciliação automatizada de faturamento e repasses de convênios

Aplicação em Python para cruzar guias faturadas com extratos de pagamento, identificar diferenças financeiras e gerar um relatório executivo em Excel.

> **Portfólio / demonstração:** os arquivos de entrada incluídos neste repositório contêm exclusivamente dados fictícios. Não utilize dados pessoais, dados de pacientes ou informações financeiras confidenciais em repositórios públicos.

## Objetivo

Demonstrar como análise de dados e automação podem apoiar rotinas administrativas e financeiras, reduzindo conferências manuais e facilitando a identificação de valores pendentes.

## Funcionalidades

- Leitura de arquivos CSV e Excel (`.xlsx`).
- Padronização de identificadores e nomes de convênios.
- Validação de colunas, datas, valores e identificadores duplicados.
- Conciliação por `guia_id` + `convenio`.
- Consolidação de múltiplos pagamentos para uma mesma guia.
- Classificação de pagamentos integrais, parciais/glosas, pagamentos a maior, guias sem pagamento e atrasos.
- Identificação de pagamentos sem guia correspondente.
- Indicadores gerais e visão consolidada por convênio.
- Exportação de relatório Excel com abas separadas.

## Tecnologias

- Python 3.10+
- Pandas
- OpenPyXL
- Pytest

## Estrutura do projeto

```text
automated-healthcare-billing-reconciliation/
├── data/
│   ├── input/
│   │   ├── guias_faturadas.csv
│   │   └── extratos_pagamento.csv
│   └── output/
├── src/
│   └── reconciliation/
│       ├── __init__.py
│       ├── engine.py
│       └── cli.py
├── tests/
│   └── test_engine.py
├── .gitignore
├── requirements.txt
├── run.py
└── README.md
```

## Como executar

### 1. Clone o repositório

```bash
git clone https://github.com/mfrodrigues-dev/automated-healthcare-billing-reconciliation.git
cd automated-healthcare-billing-reconciliation
```

### 2. Crie e ative um ambiente virtual (recomendado)

Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Execute com os dados demonstrativos

```bash
python run.py
```

O relatório será criado em:

```text
data/output/relatorio_conciliacao.xlsx
```

### 5. Execute com suas próprias planilhas

```bash
python run.py --guias caminho/guias.xlsx --pagamentos caminho/extrato.xlsx --saida relatorio.xlsx --data-referencia 2026-12-01
```

Também é possível informar CSV. Para classificar guias sem pagamento como atrasadas após outro prazo:

```bash
python run.py --prazo-atraso 45
```

## Layout esperado dos arquivos

### Guias faturadas

| Coluna | Descrição |
|---|---|
| `guia_id` | Identificador único da guia |
| `convenio` | Nome do convênio |
| `data_faturamento` | Data do faturamento |
| `valor_faturado` | Valor cobrado |

### Extratos de pagamento

| Coluna | Descrição |
|---|---|
| `pagamento_id` | Identificador único do lançamento |
| `guia_id` | Identificador da guia relacionada |
| `convenio` | Nome do convênio |
| `data_pagamento` | Data do pagamento |
| `valor_pago` | Valor recebido |

Os nomes das colunas devem seguir exatamente o padrão acima. Datas devem ser reconhecíveis pelo Pandas e valores devem ser numéricos.

## Como funciona a classificação

- **PAGO INTEGRALMENTE:** valor recebido igual ao faturado, considerando tolerância de R$ 0,01.
- **PAGAMENTO PARCIAL / GLOSA:** valor recebido menor que o faturado.
- **PAGAMENTO A MAIOR:** valor recebido superior ao faturado.
- **SEM PAGAMENTO:** ainda não há pagamento e a guia está dentro do prazo configurado.
- **ATRASADO:** ainda não há pagamento e a guia ultrapassou o prazo configurado.
- **PAGAMENTO SEM GUIA:** lançamento de pagamento cujo par `guia_id` + `convenio` não existe na base de guias.

**Nota importante:** o sistema identifica saldo pendente e divergência entre faturado e recebido. Ele não determina sozinho se uma diferença é uma glosa formal; essa classificação exige conferência com o demonstrativo do convênio. A regra de atraso é parametrizável e deve ser ajustada às condições contratuais de cada convênio.

## Abas do relatório

1. `resumo` — indicadores gerais da conciliação.
2. `conciliacao` — situação de cada guia.
3. `por_convenio` — faturado, recebido e pendente por convênio.
4. `guias_atrasadas_ou_sem_pagamento` — guias sem recebimento.
5. `pagamentos_sem_guia` — lançamentos sem guia correspondente.

## Testes

```bash
pytest -q
```

## Próximas evoluções

- Interface web com Streamlit.
- Importação direta de arquivos `.xlsx` com mapeamento de colunas.
- Regras específicas por convênio e prazo contratual.
- Histórico de conciliações e comparação mensal.
- Gráficos de indicadores e painel gerencial.

## Autoria

**Maria Fernanda Rodrigues Ferreira**  
Portfólio profissional: https://mfrodrigues-dev.github.io/  
GitHub: https://github.com/mfrodrigues-dev  
LinkedIn: https://www.linkedin.com/in/maria-fernanda-rodrigues-ferreira
