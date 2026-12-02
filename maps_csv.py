import io
import re
import unicodedata
from urllib.parse import quote_plus, urlsplit

import pandas as pd


_COLUMN_ALIASES = {
    "company": {
        "empresa", "estabelecimento", "nome", "nomeempresa", "nomedaempresa",
        "nomedoestabelecimento", "nomefantasia", "businessname", "business",
        "title", "place",
    },
    "phone": {
        "telefone", "telefone1", "telefone2", "telefonecomercial",
        "numerodetelefone", "phone", "phone1", "phonenumber", "tel",
        "whatsapp",
    },
    "address": {"endereco", "address", "localizacao", "location"},
    "city": {"cidade", "municipio", "city", "locality"},
    "state": {"uf", "estado", "state"},
    "category": {"categoria", "category", "tipo", "segmento"},
    "maps_url": {
        "googlemaps", "googlemapsurl", "googlemapslink", "maps", "mapsurl",
        "mapslink", "perfil", "profile", "profileurl", "placeurl",
    },
}


def _normalize_header(value):
    normalized = unicodedata.normalize("NFKD", str(value))
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]", "", normalized.lower())


def guess_column(columns, field):
    aliases = _COLUMN_ALIASES[field]
    for column in columns:
        if _normalize_header(column) in aliases:
            return column
    return ""


def read_maps_csv(content):
    if not content:
        raise ValueError("O arquivo está vazio.")

    text = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("Não foi possível identificar a codificação do CSV.")

    try:
        frame = pd.read_csv(
            io.StringIO(text),
            sep=None,
            engine="python",
            dtype=str,
            keep_default_na=False,
        )
    except pd.errors.EmptyDataError as exc:
        raise ValueError("O arquivo não contém uma tabela CSV válida.") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(f"Não foi possível interpretar o CSV: {exc}") from exc

    if not len(frame.columns):
        raise ValueError("O arquivo não contém colunas.")
    return frame


def normalize_maps_leads(frame, mapping):
    if not mapping.get("company") or not mapping.get("phone"):
        raise ValueError("Selecione as colunas de nome da empresa e telefone.")

    leads = pd.DataFrame(index=frame.index)
    leads["Empresa"] = frame[mapping["company"]].astype(str).str.strip()
    leads["Telefone comercial listado"] = frame[mapping["phone"]].astype(str).str.strip()

    for field, label in (
        ("address", "Endereço"),
        ("city", "Cidade"),
        ("state", "UF"),
        ("category", "Categoria"),
    ):
        column = mapping.get(field)
        leads[label] = frame[column].astype(str).str.strip() if column else ""

    maps_column = mapping.get("maps_url")
    if maps_column:
        leads["Link da ficha/fonte"] = frame[maps_column].astype(str).str.strip()
        leads["Link da ficha/fonte"] = leads.apply(
            lambda row: row["Link da ficha/fonte"]
            if _is_http_url(row["Link da ficha/fonte"])
            else _maps_search_url(
                row["Empresa"], row["Endereço"], row["Cidade"], row["UF"]
            ),
            axis=1,
        )
    else:
        leads["Link da ficha/fonte"] = leads.apply(
            lambda row: _maps_search_url(
                row["Empresa"], row["Endereço"], row["Cidade"], row["UF"]
            ),
            axis=1,
        )

    leads["Origem do contato"] = "CSV importado manualmente (ferramenta externa)"
    leads["WhatsApp confirmado"] = "Não verificado"
    return leads.reset_index(drop=True)


def _maps_search_url(company, address, city, state):
    location = ", ".join(part for part in (address, city, state, "Brasil") if part)
    query = " ".join(part for part in (company, location) if part)
    if not query:
        return ""
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(query)


def _is_http_url(value):
    try:
        parsed = urlsplit(str(value).strip())
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def safe_export_frame(frame):
    safe = frame.copy()
    for column in safe.columns:
        safe[column] = safe[column].map(
            lambda value: "'" + value if isinstance(value, str)
            and value.lstrip().startswith(("=", "+", "-", "@"))
            else value
        )
    return safe
