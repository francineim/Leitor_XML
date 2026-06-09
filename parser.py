"""parser.py — Extração de dados de NF-e XML."""

import xml.etree.ElementTree as ET
from typing import Optional

NS = "http://www.portalfiscal.inf.br/nfe"
_NS = f"{{{NS}}}"

# Grupos ICMS reconhecidos
_ICMS_GROUPS = {
    "ICMS00", "ICMS10", "ICMS20", "ICMS30", "ICMS40",
    "ICMS41", "ICMS50", "ICMS51", "ICMS60", "ICMS70",
    "ICMS90", "ICMSSN101", "ICMSSN102", "ICMSSN201",
    "ICMSSN202", "ICMSSN500", "ICMSSN900",
}

_FIN_NFE = {"1": "Normal", "2": "Complementar", "3": "Ajuste", "4": "Devolução"}


def _find(element, path: str) -> Optional[ET.Element]:
    """Tenta localizar com namespace primeiro, depois sem."""
    ns_path = "/".join(f"{_NS}{p}" for p in path.split("/"))
    node = element.find(ns_path)
    if node is not None:
        return node
    return element.find(path)


def _find_all(parent, tag: str) -> list:
    """Retorna todos os filhos com a tag dada, com ou sem namespace."""
    result = parent.findall(f"{_NS}{tag}")
    if result:
        return result
    return parent.findall(tag)


def _text(element, path: str, default: str = "") -> str:
    node = _find(element, path)
    if node is not None and node.text:
        return node.text.strip()
    return default


def _float(element, path: str, default: float = 0.0) -> float:
    node = _find(element, path)
    if node is not None and node.text:
        try:
            return float(node.text.strip())
        except (ValueError, TypeError):
            pass
    return default


def _fmt_data(raw: str) -> str:
    """Formata datas YYYY-MM-DDThh:mm:ss... ou YYYY-MM-DD para dd/mm/aaaa."""
    if not raw:
        return ""
    try:
        date_part = raw.split("T")[0]
        parts = date_part.split("-")
        if len(parts) == 3:
            return f"{parts[2]}/{parts[1]}/{parts[0]}"
    except Exception:
        pass
    return raw


def _extract_icms(imposto_el) -> dict:
    row: dict = {
        "CST ICMS": "", "BC ICMS": 0.0, "pICMS (%)": 0.0,
        "vICMS": 0.0, "vICMS UF Dest": 0.0, "vICMS UF Remet": 0.0,
    }
    icms_el = _find(imposto_el, "ICMS")
    if icms_el is None:
        return row

    # Localizar o grupo ICMSXX como filho direto
    group = None
    for child in icms_el:
        tag = child.tag.replace(_NS, "")
        if tag in _ICMS_GROUPS:
            group = child
            break

    if group is None:
        return row

    cst = _text(group, "CST")
    if not cst:
        cst = _text(group, "CSOSN")
    row["CST ICMS"] = cst
    row["BC ICMS"] = _float(group, "vBC")
    row["pICMS (%)"] = _float(group, "pICMS")
    row["vICMS"] = _float(group, "vICMS")
    row["vICMS UF Dest"] = _float(group, "vICMSUFDest")
    row["vICMS UF Remet"] = _float(group, "vICMSUFRemet")
    return row


def _extract_ipi(imposto_el) -> dict:
    row: dict = {
        "cEnq IPI": "", "CST IPI": "",
        "BC IPI": 0.0, "pIPI (%)": 0.0, "vIPI": 0.0,
    }
    ipi_el = _find(imposto_el, "IPI")
    if ipi_el is None:
        return row

    row["cEnq IPI"] = _text(ipi_el, "cEnq")

    # CST vem de IPITrib ou IPINT
    for sub in ("IPITrib", "IPINT"):
        sub_el = _find(ipi_el, sub)
        if sub_el is not None:
            row["CST IPI"] = _text(sub_el, "CST")
            if sub == "IPITrib":
                row["BC IPI"] = _float(sub_el, "vBC")
                row["pIPI (%)"] = _float(sub_el, "pIPI")
                row["vIPI"] = _float(sub_el, "vIPI")
            break
    return row


def _extract_pis(imposto_el) -> dict:
    row: dict = {"CST PIS": "", "BC PIS": 0.0, "pPIS (%)": 0.0, "vPIS": 0.0}
    pis_el = _find(imposto_el, "PIS")
    if pis_el is None:
        return row

    for sub in ("PISAliq", "PISQtde", "PISNT", "PISOutr"):
        sub_el = _find(pis_el, sub)
        if sub_el is not None:
            row["CST PIS"] = _text(sub_el, "CST")
            row["BC PIS"] = _float(sub_el, "vBC")
            row["pPIS (%)"] = _float(sub_el, "pPIS")
            row["vPIS"] = _float(sub_el, "vPIS")
            break
    return row


def _extract_cofins(imposto_el) -> dict:
    row: dict = {"CST COFINS": "", "BC COFINS": 0.0, "pCOFINS (%)": 0.0, "vCOFINS": 0.0}
    cofins_el = _find(imposto_el, "COFINS")
    if cofins_el is None:
        return row

    for sub in ("COFINSAliq", "COFINSQtde", "COFINSNT", "COFINSOutr"):
        sub_el = _find(cofins_el, sub)
        if sub_el is not None:
            row["CST COFINS"] = _text(sub_el, "CST")
            row["BC COFINS"] = _float(sub_el, "vBC")
            row["pCOFINS (%)"] = _float(sub_el, "pCOFINS")
            row["vCOFINS"] = _float(sub_el, "vCOFINS")
            break
    return row


def _extract_ibscbs(imposto_el) -> dict:
    row: dict = {
        "CST IBS/CBS": "", "cClassTrib": "", "BC IBS/CBS": 0.0,
        "pIBSUF (%)": 0.0, "vIBSUF": 0.0,
        "pIBSMun (%)": 0.0, "vIBSMun": 0.0,
        "pCBS (%)": 0.0, "vCBS": 0.0,
        "cCredPresumido": "",
    }
    ibs_el = _find(imposto_el, "IBSCBS")
    if ibs_el is None:
        return row

    row["CST IBS/CBS"] = _text(ibs_el, "CST")
    row["cClassTrib"] = _text(ibs_el, "cClassTrib")

    g = _find(ibs_el, "gIBSCBS")
    if g is not None:
        row["BC IBS/CBS"] = _float(g, "vBC")

        uf = _find(g, "gIBSUF")
        if uf is not None:
            row["pIBSUF (%)"] = _float(uf, "pIBSUF")
            row["vIBSUF"] = _float(uf, "vIBSUF")

        mun = _find(g, "gIBSMun")
        if mun is not None:
            row["pIBSMun (%)"] = _float(mun, "pIBSMun")
            row["vIBSMun"] = _float(mun, "vIBSMun")

        cbs = _find(g, "gCBS")
        if cbs is not None:
            row["pCBS (%)"] = _float(cbs, "pCBS")
            row["vCBS"] = _float(cbs, "vCBS")

    gcred = _find(ibs_el, "gCred")
    if gcred is not None:
        row["cCredPresumido"] = _text(gcred, "cCredPresumido")

    return row


def parse_nfe_xml(xml_bytes: bytes, filename: str) -> tuple[list[dict], list[str]]:
    """Retorna (lista_de_linhas, lista_de_erros)."""
    rows: list[dict] = []
    errors: list[str] = []

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        errors.append(f"{filename}: XML malformado — {exc}")
        return rows, errors

    # Verificar se é evento SEFAZ — ignorar
    root_tag = root.tag.replace(_NS, "")
    if root_tag == "procEvento" or root_tag == "evento":
        errors.append(f"{filename}: Arquivo de evento SEFAZ ignorado.")
        return rows, errors

    # Suportar nfeProc (retorno SEFAZ) e NFe direto
    if root_tag == "nfeProc":
        nfe_el = _find(root, "NFe")
    elif root_tag == "NFe":
        nfe_el = root
    else:
        # Tentar encontrar NFe em qualquer posição
        nfe_el = _find(root, "NFe")
        if nfe_el is None:
            errors.append(f"{filename}: Tag <NFe> não encontrada (tag raiz: {root_tag}).")
            return rows, errors

    if nfe_el is None:
        errors.append(f"{filename}: Tag <NFe> não encontrada.")
        return rows, errors

    inf_nfe = _find(nfe_el, "infNFe")
    if inf_nfe is None:
        errors.append(f"{filename}: Tag <infNFe> não encontrada.")
        return rows, errors

    # Chave NF-e — atributo Id sem prefixo "NFe"
    chave_raw = inf_nfe.get("Id", "")
    chave = chave_raw.lstrip("NFe") if chave_raw.startswith("NFe") else chave_raw

    ide = _find(inf_nfe, "ide")
    if ide is None:
        errors.append(f"{filename}: Tag <ide> não encontrada.")
        return rows, errors

    n_nf = _text(ide, "nNF")
    serie = _text(ide, "serie")
    nat_op = _text(ide, "natOp")

    # Data emissão — dhEmi (NF-e 4.x) ou dEmi (legado 2.x)
    dh_emi_raw = _text(ide, "dhEmi") or _text(ide, "dEmi")
    dh_emi = _fmt_data(dh_emi_raw)

    fin_nfe_code = _text(ide, "finNFe") or "1"
    fin_nfe = _FIN_NFE.get(fin_nfe_code, "Normal")

    emit = _find(inf_nfe, "emit")
    cnpj_emit = _text(emit, "CNPJ") if emit is not None else ""
    emitente = _text(emit, "xNome") if emit is not None else ""

    dest = _find(inf_nfe, "dest")
    destinatario = _text(dest, "xNome") if dest is not None else ""

    # Itens — cada <det> vira uma linha
    dets = _find_all(inf_nfe, "det")
    if not dets:
        errors.append(f"{filename}: Nenhum item <det> encontrado.")
        return rows, errors

    for det in dets:
        prod = _find(det, "prod")
        if prod is None:
            continue

        # Declarações de Importação — múltiplas DIs
        di_list = _find_all(prod, "DI")
        n_di_parts = []
        for di in di_list:
            ndi = _text(di, "nDI")
            if ndi:
                n_di_parts.append(ndi)
        n_di = "; ".join(n_di_parts)

        imposto = _find(det, "imposto")

        icms_row = _extract_icms(imposto) if imposto is not None else {
            "CST ICMS": "", "BC ICMS": 0.0, "pICMS (%)": 0.0,
            "vICMS": 0.0, "vICMS UF Dest": 0.0, "vICMS UF Remet": 0.0,
        }
        ipi_row = _extract_ipi(imposto) if imposto is not None else {
            "cEnq IPI": "", "CST IPI": "", "BC IPI": 0.0, "pIPI (%)": 0.0, "vIPI": 0.0,
        }
        pis_row = _extract_pis(imposto) if imposto is not None else {
            "CST PIS": "", "BC PIS": 0.0, "pPIS (%)": 0.0, "vPIS": 0.0,
        }
        cofins_row = _extract_cofins(imposto) if imposto is not None else {
            "CST COFINS": "", "BC COFINS": 0.0, "pCOFINS (%)": 0.0, "vCOFINS": 0.0,
        }
        ibs_row = _extract_ibscbs(imposto) if imposto is not None else {
            "CST IBS/CBS": "", "cClassTrib": "", "BC IBS/CBS": 0.0,
            "pIBSUF (%)": 0.0, "vIBSUF": 0.0,
            "pIBSMun (%)": 0.0, "vIBSMun": 0.0,
            "pCBS (%)": 0.0, "vCBS": 0.0,
            "cCredPresumido": "",
        }

        row: dict = {
            # Identificação
            "Arquivo": filename,
            "Chave NF-e": chave,
            "nNF": n_nf,
            "serie": serie,
            "natOp": nat_op,
            "dhEmi": dh_emi,
            "finNFe": fin_nfe,
            # Partes
            "CNPJ Emit": cnpj_emit,
            "Emitente": emitente,
            "Destinatário": destinatario,
            # Produto
            "CFOP": _text(prod, "CFOP"),
            "cProd": _text(prod, "cProd"),
            "NCM": _text(prod, "NCM"),
            "xProd": _text(prod, "xProd"),
            "uCom": _text(prod, "uCom"),
            "qCom": _float(prod, "qCom"),
            "vUnCom": _float(prod, "vUnCom"),
            "vProd": _float(prod, "vProd"),
            "nDI": n_di,
            **icms_row,
            **ipi_row,
            **pis_row,
            **cofins_row,
            **ibs_row,
        }
        rows.append(row)

    return rows, errors
