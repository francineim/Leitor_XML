"""analytics.py — Funções de agregação e análise sobre o DataFrame de itens."""

import pandas as pd


def by_nfe(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por Chave NF-e."""
    if df.empty:
        return pd.DataFrame()

    float_sums = {
        col: "sum" for col in
        ["vProd", "vICMS", "vIPI", "vPIS", "vCOFINS", "vIBSUF", "vIBSMun", "vCBS"]
        if col in df.columns
    }

    agg = df.groupby("Chave NF-e", as_index=False).agg(
        nNF=("nNF", "first"),
        dhEmi=("dhEmi", "first"),
        Emitente=("Emitente", "first"),
        Destinatário=("Destinatário", "first"),
        Itens=("cProd", "count"),
        **{k: (k, v) for k, v in float_sums.items()},
    )
    return agg


def by_cfop(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por CFOP."""
    if df.empty:
        return pd.DataFrame()

    float_sums = {
        col: "sum" for col in
        ["vProd", "BC ICMS", "vICMS", "BC IPI", "vIPI",
         "BC PIS", "vPIS", "BC COFINS", "vCOFINS",
         "BC IBS/CBS", "vIBSUF", "vCBS"]
        if col in df.columns
    }

    agg = df.groupby("CFOP", as_index=False).agg(
        Itens=("cProd", "count"),
        **{k: (k, v) for k, v in float_sums.items()},
    )
    return agg


def by_cst_icms(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por CST ICMS."""
    if df.empty:
        return pd.DataFrame()

    float_sums = {
        col: "sum" for col in ["BC ICMS", "vICMS"]
        if col in df.columns
    }

    agg = df.groupby("CST ICMS", as_index=False).agg(
        Itens=("cProd", "count"),
        **{k: (k, v) for k, v in float_sums.items()},
    )
    return agg


def by_ncm(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por NCM — top 20 por vProd."""
    if df.empty:
        return pd.DataFrame()

    float_sums = {
        col: "sum" for col in ["vProd", "vICMS", "vIPI"]
        if col in df.columns
    }

    agg = df.groupby("NCM", as_index=False).agg(
        Itens=("cProd", "count"),
        **{k: (k, v) for k, v in float_sums.items()},
    )

    sort_col = "vProd" if "vProd" in agg.columns else agg.columns[-1]
    return agg.nlargest(20, sort_col)


def inconsistencias(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna linhas com possíveis inconsistências fiscais."""
    if df.empty:
        return pd.DataFrame()

    motivos: list[str] = []
    mask_list = []

    def _col(name: str):
        return df[name] if name in df.columns else pd.Series([0.0] * len(df))

    def _str_col(name: str):
        return df[name] if name in df.columns else pd.Series([""] * len(df))

    checks = [
        (_col("BC ICMS") > 0) & (_col("vICMS") == 0),
        (_col("BC IPI") > 0) & (_col("vIPI") == 0),
        (_col("BC PIS") > 0) & (_col("vPIS") == 0),
        (_col("BC COFINS") > 0) & (_col("vCOFINS") == 0),
        _str_col("NCM").str.strip() == "",
        _str_col("CST ICMS").str.strip() == "",
    ]
    labels = [
        "BC ICMS > 0 com vICMS = 0",
        "BC IPI > 0 com vIPI = 0",
        "BC PIS > 0 com vPIS = 0",
        "BC COFINS > 0 com vCOFINS = 0",
        "NCM ausente",
        "CST ICMS ausente",
    ]

    combined = pd.Series([False] * len(df), index=df.index)
    motivo_map: dict[int, list[str]] = {}

    for mask, label in zip(checks, labels):
        mask = mask.fillna(False)
        combined = combined | mask
        for idx in df.index[mask]:
            motivo_map.setdefault(idx, []).append(label)

    result = df[combined].copy()
    if result.empty:
        return result

    result.insert(0, "Motivo", result.index.map(
        lambda i: "; ".join(motivo_map.get(i, []))
    ))
    return result
