"""exporter.py — Exportação para Excel e CSV."""

import io
from datetime import datetime

import pandas as pd
import streamlit as st
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


_MONEY_FMT = '#.##0,00'
_TOTAL_BG = "D9D9D9"

_MONEY_COLS = {
    "vProd", "vUnCom",
    "BC ICMS", "vICMS", "vICMS UF Dest", "vICMS UF Remet",
    "BC IPI", "vIPI",
    "BC PIS", "vPIS",
    "BC COFINS", "vCOFINS",
    "BC IBS/CBS", "vIBSUF", "vIBSMun", "vCBS",
}


def _write_sheet(ws, df: pd.DataFrame, add_total: bool = False) -> None:
    """Escreve um DataFrame em uma worksheet openpyxl."""
    header_font = Font(bold=True)
    total_fill = PatternFill("solid", fgColor=_TOTAL_BG)
    total_font = Font(bold=True)

    # Cabeçalho
    for c_idx, col_name in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=c_idx, value=col_name)
        cell.font = header_font

    # Dados
    for r_idx, row_data in enumerate(df.itertuples(index=False), start=2):
        for c_idx, value in enumerate(row_data, start=1):
            ws.cell(row=r_idx, column=c_idx, value=value)

    # Linha TOTAL
    if add_total and not df.empty:
        total_row_idx = len(df) + 2
        for c_idx, col_name in enumerate(df.columns, start=1):
            cell = ws.cell(row=total_row_idx, column=c_idx)
            cell.fill = total_fill
            cell.font = total_font
            if c_idx == 1:
                cell.value = "TOTAL"
            elif col_name in _MONEY_COLS and pd.api.types.is_numeric_dtype(df[col_name]):
                cell.value = df[col_name].sum()

    # Formatar colunas monetárias
    for c_idx, col_name in enumerate(df.columns, start=1):
        if col_name in _MONEY_COLS:
            for r_idx in range(2, ws.max_row + 1):
                ws.cell(row=r_idx, column=c_idx).number_format = _MONEY_FMT

    # Ajustar largura das colunas
    for c_idx, col_name in enumerate(df.columns, start=1):
        max_len = len(str(col_name))
        for r_idx in range(2, min(ws.max_row + 1, 1002)):
            val = ws.cell(row=r_idx, column=c_idx).value
            if val is not None:
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[get_column_letter(c_idx)].width = min(max_len + 2, 42)


@st.cache_data
def to_excel_bytes(
    df_itens: pd.DataFrame,
    df_nfe: pd.DataFrame,
    df_cfop: pd.DataFrame,
) -> bytes:
    """Gera .xlsx com 3 planilhas: Itens, Por NF-e, Por CFOP."""
    from openpyxl import Workbook

    wb = Workbook()
    ws_itens = wb.active
    ws_itens.title = "Itens"
    _write_sheet(ws_itens, df_itens, add_total=True)

    ws_nfe = wb.create_sheet("Por NF-e")
    _write_sheet(ws_nfe, df_nfe)

    ws_cfop = wb.create_sheet("Por CFOP")
    _write_sheet(ws_cfop, df_cfop)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Exporta CSV em UTF-8-BOM para compatibilidade com Excel BR."""
    return df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")


def excel_filename() -> str:
    return f"nfe_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
