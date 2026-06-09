# Leitor NF-e XML — v2.0
**MP Solutions Consultoria Contábil**

Aplicação Python/Streamlit para leitura, análise e exportação de arquivos XML de NF-e.

## Funcionalidades

- Leitura de múltiplos XMLs de NF-e (estruturas `nfeProc` e `NFe` direto)
- Extração completa por item: ICMS, IPI, PIS, COFINS e **IBS/CBS** (NT 2025.002 / LC 214/2025)
- Filtros globais (Emitente, Destinatário, CFOP, NCM, CST ICMS, datas, finalidade, arquivos)
- Filtros por coluna inline na aba Itens
- Cards de resumo: Arquivos, NF-e, Itens, Total Produtos, Total Impostos, Carga Tributária
- Totalizadores de Bases e Tributos Apurados
- 6 abas analíticas: Itens, Por NF-e, Por CFOP, Por CST ICMS, Por NCM, Inconsistências
- Exportação Excel (.xlsx) com 3 planilhas (Itens, Por NF-e, Por CFOP) e CSV UTF-8-BOM

## Instalação

```bash
pip install -r requirements.txt
```

## Execução

```bash
streamlit run app.py
```

## Estrutura

```
app.py          # Entry point Streamlit
parser.py       # Extração XML (parse_nfe_xml)
formatters.py   # Formatação de valores
analytics.py    # Agregações e inconsistências
exporter.py     # Exportação Excel/CSV
requirements.txt
```

## Requisitos

- Python 3.10+
- Streamlit 1.35+
- pandas 2.0+
- lxml 5.0+
- openpyxl 3.1+

## Suporte a NF-e

- NF-e 4.x (dhEmi com timezone) e legado 2.x (dEmi)
- Estruturas `nfeProc` (retorno SEFAZ) e `NFe` direto
- Todos os grupos ICMS: ICMS00–ICMS90, ICMSSN101–ICMSSN900
- PIS/COFINS: PISAliq, PISQtde, PISNT, PISOutr e equivalentes COFINS
- IBS/CBS opcional (NT 2025.002) — ausência não gera erro
- Múltiplas DIs por item concatenadas com `"; "`
- NF-e sem destinatário (exportação exterior) tolerada
