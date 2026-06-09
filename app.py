"""app.py — Entry point Streamlit: Leitor NF-e XML v2.0."""

import pandas as pd
import streamlit as st

from analytics import by_cfop, by_cst_icms, by_ncm, by_nfe, inconsistencias
from exporter import excel_filename, to_csv_bytes, to_excel_bytes
from formatters import build_column_config, fmt_brl, fmt_pct
from parser import parse_nfe_xml

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

COLUMN_ORDER = [
    "nNF", "dhEmi", "finNFe", "serie", "Chave NF-e",
    "CNPJ Emit", "Emitente", "Destinatário",
    "CFOP", "natOp", "cProd", "NCM", "xProd", "uCom", "qCom", "vUnCom", "vProd",
    "nDI",
    "CST ICMS", "BC ICMS", "pICMS (%)", "vICMS", "vICMS UF Dest", "vICMS UF Remet",
    "cEnq IPI", "CST IPI", "BC IPI", "pIPI (%)", "vIPI",
    "CST PIS", "BC PIS", "pPIS (%)", "vPIS",
    "CST COFINS", "BC COFINS", "pCOFINS (%)", "vCOFINS",
    "CST IBS/CBS", "cClassTrib", "BC IBS/CBS",
    "pIBSUF (%)", "vIBSUF", "pIBSMun (%)", "vIBSMun",
    "pCBS (%)", "vCBS", "cCredPresumido",
]

MONEY_COLS = [
    "vProd", "vUnCom",
    "BC ICMS", "vICMS", "vICMS UF Dest", "vICMS UF Remet",
    "BC IPI", "vIPI",
    "BC PIS", "vPIS",
    "BC COFINS", "vCOFINS",
    "BC IBS/CBS", "vIBSUF", "vIBSMun", "vCBS",
]

IBS_COLS = [
    "CST IBS/CBS", "cClassTrib", "BC IBS/CBS",
    "pIBSUF (%)", "vIBSUF", "pIBSMun (%)", "vIBSMun",
    "pCBS (%)", "vCBS", "cCredPresumido",
]

FLOAT_COLS = [
    "qCom", "vUnCom", "vProd",
    "BC ICMS", "pICMS (%)", "vICMS", "vICMS UF Dest", "vICMS UF Remet",
    "BC IPI", "pIPI (%)", "vIPI",
    "BC PIS", "pPIS (%)", "vPIS",
    "BC COFINS", "pCOFINS (%)", "vCOFINS",
    "BC IBS/CBS", "pIBSUF (%)", "vIBSUF", "pIBSMun (%)", "vIBSMun",
    "pCBS (%)", "vCBS",
]

# ---------------------------------------------------------------------------
# Configuração da página
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Leitor NF-e XML",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS — reduzir fonte dos cards/métricas do dashboard
st.markdown("""
<style>
[data-testid="stMetricLabel"] { font-size: 12px !important; }
[data-testid="stMetricValue"] { font-size: 12px !important; }
[data-testid="stMetricDelta"] { font-size: 12px !important; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("📄 Leitor NF-e XML")
    st.markdown("---")

    st.subheader("⚙ Configurações")
    show_ibs_cols = st.checkbox("Mostrar colunas IBS/CBS", value=True)
    enable_export = st.checkbox("Habilitar exportação", value=True)
    show_inconsistencias = st.checkbox("Mostrar aba Inconsistências", value=True)

    st.markdown("---")
    st.subheader("🔎 Filtros Globais")

    filt_emitente = st.text_input("Emitente (contém)")
    filt_dest = st.text_input("Destinatário (contém)")
    filt_cfop = st.text_input("CFOP (contém)")
    filt_ncm = st.text_input("NCM (contém)")
    filt_cst_icms = st.text_input("CST ICMS (exato)")

    col_de, col_ate = st.columns(2)
    with col_de:
        filt_data_de = st.date_input("Data De", value=None, key="data_de")
    with col_ate:
        filt_data_ate = st.date_input("Data Até", value=None, key="data_ate")

    filt_finalidade = st.multiselect(
        "Finalidade NF-e",
        options=["Normal", "Complementar", "Ajuste", "Devolução"],
        default=[],
    )
    filt_arquivos: list[str] = []  # será populado após upload

    st.markdown("---")
    st.caption("Versão: 2.0")
    st.caption("MP Solutions Consultoria Contábil")

# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------

st.header("📂 Leitor e Analisador de NF-e XML")

uploaded_files = st.file_uploader(
    "📂 Selecione os arquivos XML de NF-e",
    type=["xml"],
    accept_multiple_files=True,
)

# ---------------------------------------------------------------------------
# Processamento
# ---------------------------------------------------------------------------

all_rows: list[dict] = []
all_errors: list[dict] = []

if uploaded_files:
    progress_bar = st.progress(0, text="Processando...")
    total_files = len(uploaded_files)

    for i, f in enumerate(uploaded_files):
        rows, errors = parse_nfe_xml(f.read(), f.name)
        all_rows.extend(rows)
        for e in errors:
            all_errors.append({"Arquivo": f.name, "Erro": e})
        progress_bar.progress((i + 1) / total_files, text=f"Processando {f.name}…")

    progress_bar.empty()

    if all_errors:
        with st.expander(f"⚠ Erros de leitura ({len(all_errors)} ocorrência(s))"):
            st.dataframe(pd.DataFrame(all_errors), use_container_width=True)

# ---------------------------------------------------------------------------
# Montar DataFrame
# ---------------------------------------------------------------------------

if all_rows:
    df_raw = pd.DataFrame(all_rows)

    # Garantir tipos numéricos
    for col in FLOAT_COLS:
        if col in df_raw.columns:
            df_raw[col] = pd.to_numeric(df_raw[col], errors="coerce").fillna(0.0)

    # Atualizar filtro de arquivos na sidebar
    file_names = sorted(df_raw["Arquivo"].unique().tolist())
    with st.sidebar:
        filt_arquivos = st.multiselect(
            "Arquivos",
            options=file_names,
            default=[],
            key="filt_arquivos",
        )

    # -----------------------------------------------------------------------
    # Aplicar filtros globais
    # -----------------------------------------------------------------------

    df = df_raw.copy()

    if filt_emitente:
        df = df[df["Emitente"].str.contains(filt_emitente, case=False, na=False)]
    if filt_dest:
        df = df[df["Destinatário"].str.contains(filt_dest, case=False, na=False)]
    if filt_cfop:
        df = df[df["CFOP"].str.contains(filt_cfop, case=False, na=False)]
    if filt_ncm:
        df = df[df["NCM"].str.contains(filt_ncm, case=False, na=False)]
    if filt_cst_icms:
        df = df[df["CST ICMS"] == filt_cst_icms]
    if filt_finalidade:
        df = df[df["finNFe"].isin(filt_finalidade)]
    if filt_arquivos:
        df = df[df["Arquivo"].isin(filt_arquivos)]

    # Filtro de data — comparar dd/mm/aaaa com objetos date
    if filt_data_de is not None or filt_data_ate is not None:
        def _parse_dmy(s: str):
            try:
                d, m, y = s.split("/")
                from datetime import date
                return date(int(y), int(m), int(d))
            except Exception:
                return None

        dates = df["dhEmi"].apply(_parse_dmy)
        if filt_data_de is not None:
            df = df[dates >= filt_data_de]
            dates = dates[dates >= filt_data_de]
        if filt_data_ate is not None:
            df = df[dates <= filt_data_ate]

    # -----------------------------------------------------------------------
    # Cards de resumo
    # -----------------------------------------------------------------------

    def _sum(col: str) -> float:
        return df[col].sum() if col in df.columns else 0.0

    total_produtos = _sum("vProd")
    total_impostos = sum(_sum(c) for c in [
        "vICMS", "vIPI", "vPIS", "vCOFINS", "vIBSUF", "vIBSMun", "vCBS"
    ])
    carga_pct = (total_impostos / total_produtos * 100) if total_produtos else 0.0

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Arquivos", df["Arquivo"].nunique() if "Arquivo" in df.columns else 0)
    c2.metric("NF-e", df["Chave NF-e"].nunique() if "Chave NF-e" in df.columns else 0)
    c3.metric("Itens", len(df))
    c4.metric("Total Produtos", fmt_brl(total_produtos))
    c5.metric("Total Impostos", fmt_brl(total_impostos))
    c6.metric("Carga Tributária", fmt_pct(carga_pct, 2))

    # -----------------------------------------------------------------------
    # Totalizadores
    # -----------------------------------------------------------------------

    st.markdown("#### Bases de Cálculo")
    t1, t2, t3, t4, t5 = st.columns(5)
    t1.metric("BASE ICMS", fmt_brl(_sum("BC ICMS")))
    t2.metric("BASE IPI", fmt_brl(_sum("BC IPI")))
    t3.metric("BASE PIS", fmt_brl(_sum("BC PIS")))
    t4.metric("BASE COFINS", fmt_brl(_sum("BC COFINS")))
    t5.metric("BASE IBS/CBS", fmt_brl(_sum("BC IBS/CBS")))

    st.markdown("#### Tributos Apurados")
    t1b, t2b, t3b, t4b, t5b, t6b, t7b = st.columns(7)
    t1b.metric("ICMS", fmt_brl(_sum("vICMS")))
    t2b.metric("IPI", fmt_brl(_sum("vIPI")))
    t3b.metric("PIS", fmt_brl(_sum("vPIS")))
    t4b.metric("COFINS", fmt_brl(_sum("vCOFINS")))
    t5b.metric("IBS (UF)", fmt_brl(_sum("vIBSUF")))
    t6b.metric("IBS (Mun)", fmt_brl(_sum("vIBSMun")))
    t7b.metric("CBS", fmt_brl(_sum("vCBS")))

    st.markdown("---")

    # -----------------------------------------------------------------------
    # Ordem de colunas e configuração
    # -----------------------------------------------------------------------

    col_order = [c for c in COLUMN_ORDER if c in df.columns]
    if not show_ibs_cols:
        ibs_set = set(IBS_COLS)
        col_order = [c for c in col_order if c not in ibs_set]

    money_present = [c for c in MONEY_COLS if c in df.columns]
    pct_present = [c for c in df.columns if "(%)" in c]
    col_config = build_column_config(money_present, pct_present)

    # -----------------------------------------------------------------------
    # Abas
    # -----------------------------------------------------------------------

    tab_labels = ["📋 Itens", "📑 Por NF-e", "📊 Por CFOP", "🔢 Por CST ICMS", "📦 Por NCM"]
    if show_inconsistencias:
        tab_labels.append("⚠ Inconsistências")

    tabs = st.tabs(tab_labels)

    # ---- Aba Itens --------------------------------------------------------
    with tabs[0]:
        with st.expander("🔍 Filtros por coluna"):
            fc1, fc2, fc3, fc4, fc5 = st.columns(5)
            fc6, fc7, fc8, fc9, fc10 = st.columns(5)

            fi_nnf = fc1.text_input("nNF", key="fi_nnf")
            fi_serie = fc2.text_input("serie", key="fi_serie")
            fi_cfop2 = fc3.text_input("CFOP", key="fi_cfop2")
            fi_ncm2 = fc4.text_input("NCM", key="fi_ncm2")
            fi_cst_icms2 = fc5.text_input("CST ICMS", key="fi_cst_icms2")
            fi_cst_ipi = fc6.text_input("CST IPI", key="fi_cst_ipi")
            fi_cst_pis = fc7.text_input("CST PIS", key="fi_cst_pis")
            fi_cst_cofins = fc8.text_input("CST COFINS", key="fi_cst_cofins")
            fi_cst_ibs = fc9.text_input("CST IBS/CBS", key="fi_cst_ibs")
            fi_finnfe = fc10.text_input("finNFe", key="fi_finnfe")

        df_display = df.copy()
        inline_filters = [
            ("nNF", fi_nnf),
            ("serie", fi_serie),
            ("CFOP", fi_cfop2),
            ("NCM", fi_ncm2),
            ("CST ICMS", fi_cst_icms2),
            ("CST IPI", fi_cst_ipi),
            ("CST PIS", fi_cst_pis),
            ("CST COFINS", fi_cst_cofins),
            ("CST IBS/CBS", fi_cst_ibs),
            ("finNFe", fi_finnfe),
        ]
        for col_name, val in inline_filters:
            if val and col_name in df_display.columns:
                df_display = df_display[
                    df_display[col_name].astype(str).str.contains(val, case=False, na=False)
                ]

        display_cols = [c for c in col_order if c in df_display.columns]

        st.dataframe(
            df_display[display_cols],
            height=500,
            use_container_width=True,
            column_config=col_config,
        )

        # Linha de TOTAL
        if not df_display.empty:
            total_data = {c: "" for c in display_cols}
            total_data[display_cols[0]] = "TOTAL"
            for c in money_present:
                if c in display_cols:
                    total_data[c] = df_display[c].sum()
            df_total = pd.DataFrame([total_data])
            st.dataframe(
                df_total,
                use_container_width=True,
                column_config=col_config,
                hide_index=True,
            )

        # Exportação
        if enable_export:
            ecol1, ecol2 = st.columns(2)
            with ecol1:
                xlsx_bytes = to_excel_bytes(
                    df_display[display_cols],
                    by_nfe(df),
                    by_cfop(df),
                )
                st.download_button(
                    label="📥 Baixar Excel (.xlsx)",
                    data=xlsx_bytes,
                    file_name=excel_filename(),
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            with ecol2:
                csv_bytes = to_csv_bytes(df_display[display_cols])
                st.download_button(
                    label="📥 Baixar CSV (.csv)",
                    data=csv_bytes,
                    file_name=excel_filename().replace(".xlsx", ".csv"),
                    mime="text/csv",
                )

    # ---- Aba Por NF-e -----------------------------------------------------
    with tabs[1]:
        df_nfe = by_nfe(df)
        if df_nfe.empty:
            st.info("Nenhum dado para exibir.")
        else:
            money_nfe = [c for c in MONEY_COLS if c in df_nfe.columns]
            st.dataframe(
                df_nfe,
                use_container_width=True,
                column_config=build_column_config(money_nfe, []),
            )

    # ---- Aba Por CFOP -----------------------------------------------------
    with tabs[2]:
        df_cfop = by_cfop(df)
        if df_cfop.empty:
            st.info("Nenhum dado para exibir.")
        else:
            money_cfop = [c for c in MONEY_COLS if c in df_cfop.columns]
            st.dataframe(
                df_cfop,
                use_container_width=True,
                column_config=build_column_config(money_cfop, []),
            )

    # ---- Aba Por CST ICMS -------------------------------------------------
    with tabs[3]:
        df_cst = by_cst_icms(df)
        if df_cst.empty:
            st.info("Nenhum dado para exibir.")
        else:
            money_cst = [c for c in MONEY_COLS if c in df_cst.columns]
            st.dataframe(
                df_cst,
                use_container_width=True,
                column_config=build_column_config(money_cst, []),
            )

    # ---- Aba Por NCM ------------------------------------------------------
    with tabs[4]:
        df_ncm = by_ncm(df)
        if df_ncm.empty:
            st.info("Nenhum dado para exibir.")
        else:
            money_ncm = [c for c in MONEY_COLS if c in df_ncm.columns]
            st.dataframe(
                df_ncm,
                use_container_width=True,
                column_config=build_column_config(money_ncm, []),
            )

    # ---- Aba Inconsistências ----------------------------------------------
    if show_inconsistencias:
        with tabs[5]:
            df_inc = inconsistencias(df)
            if df_inc.empty:
                st.success("Nenhuma inconsistência encontrada nas linhas filtradas.")
            else:
                st.warning(f"{len(df_inc)} inconsistência(s) encontrada(s).")
                inc_cols = ["Motivo"] + [c for c in col_order if c in df_inc.columns]
                st.dataframe(
                    df_inc[inc_cols],
                    use_container_width=True,
                    column_config={
                        **col_config,
                        "Motivo": st.column_config.TextColumn("Motivo", width="large"),
                    },
                )

else:
    st.info("👆 Faça o upload de arquivos XML de NF-e para começar.")
    st.markdown("""
    **Funcionalidades:**
    - Leitura de múltiplos arquivos XML de NF-e (estruturas `nfeProc` e `NFe`)
    - Extração completa de ICMS, IPI, PIS, COFINS e IBS/CBS (NT 2025.002 / LC 214/2025)
    - Filtros globais e por coluna
    - Totalizadores e carga tributária em tempo real
    - Exportação para Excel (.xlsx) com 3 planilhas e CSV
    - Identificação de inconsistências fiscais
    """)
