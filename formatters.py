"""formatters.py — Utilitários de formatação para exibição."""

import streamlit as st


def fmt_brl(val) -> str:
    """Formata float para R$ 1.234.567,89"""
    try:
        v = float(val)
    except (TypeError, ValueError):
        return "R$ 0,00"
    formatted = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def fmt_pct(val, casas: int = 4) -> str:
    """Formata float para '12,3456%'"""
    try:
        v = float(val)
    except (TypeError, ValueError):
        return f"0,{'0' * casas}%"
    fmt_str = f"{{:.{casas}f}}"
    return fmt_str.format(v).replace(".", ",") + "%"


def fmt_data(raw: str) -> str:
    """Converte YYYY-MM-DDThh:mm:ss-03:00 ou YYYY-MM-DD para dd/mm/aaaa."""
    if not raw:
        return ""
    try:
        date_part = str(raw).split("T")[0]
        parts = date_part.split("-")
        if len(parts) == 3:
            return f"{parts[2]}/{parts[1]}/{parts[0]}"
    except Exception:
        pass
    return str(raw)


def build_column_config(money_cols: list, pct_cols: list) -> dict:
    """Retorna dict para st.dataframe column_config."""
    config: dict = {}

    for col in money_cols:
        config[col] = st.column_config.NumberColumn(
            col,
            format="R$ %.2f",
            width="medium",
        )

    for col in pct_cols:
        config[col] = st.column_config.NumberColumn(
            col,
            format="%.4f %%",
            width="small",
        )

    config["qCom"] = st.column_config.NumberColumn(
        "qCom",
        format="%.4f",
        width="small",
    )

    config["dhEmi"] = st.column_config.TextColumn(
        "dhEmi",
        width="small",
    )

    config["Chave NF-e"] = st.column_config.TextColumn(
        "Chave NF-e",
        width="large",
    )

    config["xProd"] = st.column_config.TextColumn(
        "xProd",
        width="large",
    )

    return config
