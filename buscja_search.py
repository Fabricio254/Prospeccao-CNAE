import re
import unicodedata
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlsplit

import requests


_BASE_URL = "https://www.buscja.com"
_ALLOWED_HOSTS = {"buscja.com", "www.buscja.com"}
_STATE_CODES = {
    "AC": "ac", "AL": "al", "AP": "ap", "AM": "am", "BA": "ba",
    "CE": "ce", "DF": "df", "ES": "es", "GO": "go", "MA": "ma",
    "MT": "mt", "MS": "ms", "MG": "mg", "PA": "pa", "PB": "pb",
    "PR": "pr", "PE": "pe", "PI": "pi", "RJ": "rj", "RN": "rn",
    "RS": "rs", "RO": "ro", "RR": "rr", "SC": "sc", "SP": "sp",
    "SE": "se", "TO": "to",
}


def _slug(value):
    normalized = unicodedata.normalize("NFKD", str(value))
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    normalized = re.sub(r"[^\w\s-]", " ", normalized.lower(), flags=re.UNICODE)
    return re.sub(r"[\s-]+", "+", normalized.strip())


def search_url(category, city, state):
    state_code = _STATE_CODES.get(str(state).strip().upper())
    city_slug = _slug(city)
    category_slug = _slug(category)
    if (
        not state_code
        or not city_slug
        or not category_slug
        or len(str(city)) > 100
        or len(str(category)) > 100
    ):
        raise ValueError("Informe categoria, cidade e estado válidos.")
    return f"{_BASE_URL}/{state_code}/{city_slug}/{category_slug}"


class _ListingParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cards = []
        self._active_cards = []
        self._stack = []
        self._capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())

        if tag == "div" and {"card", "mt-2"}.issubset(classes):
            self._active_cards.append(
                {
                    "depth": len(self._stack),
                    "listing": {
                        "id": "", "name": "", "phone": "", "address": "",
                        "url": "", "website": "",
                    },
                }
            )
            self.cards.append(self._active_cards[-1]["listing"])

        if self._active_cards:
            listing = self._active_cards[-1]["listing"]
            if tag == "h5" and "card-title" in classes:
                listing["id"] = attrs.get("data-idbi", "").strip()
                listing["url"] = attrs.get("data-url", "")
                self._capture = {"tag": tag, "depth": len(self._stack), "field": "name", "parts": []}
            elif tag == "p" and {"card-text", "text-muted"}.issubset(classes):
                self._capture = {"tag": tag, "depth": len(self._stack), "field": "address", "parts": []}
            elif tag == "button" and "ver-tel" in classes:
                listing["phone"] = attrs.get("data-telefone", "").strip()
            elif tag == "button" and "vai-site" in classes:
                listing["website"] = attrs.get("data-site", "").strip()

        if tag == "br" and self._capture:
            self._capture["parts"].append(" ")
        self._stack.append(tag)

    def handle_endtag(self, tag):
        if self._capture and self._capture["tag"] == tag:
            value = re.sub(r"\s+", " ", "".join(self._capture["parts"])).strip()
            listing = self._active_cards[-1]["listing"] if self._active_cards else None
            if listing is not None:
                listing[self._capture["field"]] = value
            self._capture = None

        if self._stack:
            if tag in self._stack:
                reverse_index = self._stack[::-1].index(tag)
                del self._stack[len(self._stack) - reverse_index - 1:]
            if tag == "div" and self._active_cards:
                card = self._active_cards[-1]
                if card["depth"] == len(self._stack):
                    self._active_cards.pop()

    def handle_data(self, data):
        if self._capture:
            self._capture["parts"].append(data)


def _valid_http_url(value):
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    return parts.scheme in {"http", "https"} and bool(parts.netloc)


def search_businesses(category, city, state):
    """Fetch one user-requested public directory search page and return phone listings."""
    url = search_url(category, city, state)
    try:
        response = requests.get(
            url,
            headers={
                "User-Agent": "ZampaSysLeadSearch/1.0",
                "Accept": "text/html",
            },
            timeout=20,
            allow_redirects=False,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Não foi possível consultar o diretório: {exc}") from exc

    if 300 <= response.status_code < 400:
        raise RuntimeError("O diretório redirecionou a busca; confira o endereço do serviço.")

    final_url = urlsplit(response.url)
    if final_url.hostname not in _ALLOWED_HOSTS:
        raise RuntimeError("O endereço do diretório mudou; a busca foi interrompida.")

    parser = _ListingParser()
    parser.feed(response.text)

    if not any(listing["name"] for listing in parser.cards):
        raise RuntimeError(
            "A página não apresentou anúncios reconhecíveis. "
            "A busca pode não ter resultados ou o diretório pode ter mudado o layout."
        )

    results = []
    seen_ids = set()
    seen_businesses = set()
    for listing in parser.cards:
        name = listing["name"].strip()
        phone = listing["phone"].strip()
        if not name or not phone:
            continue

        phone_digits = re.sub(r"\D", "", phone)
        business_key = (name.casefold(), phone_digits)
        if (
            (listing["id"] and listing["id"] in seen_ids)
            or business_key in seen_businesses
        ):
            continue
        if listing["id"]:
            seen_ids.add(listing["id"])
        seen_businesses.add(business_key)

        detail_url = urljoin(_BASE_URL, listing["url"]) if listing["url"] else url
        if urlsplit(detail_url).hostname not in _ALLOWED_HOSTS:
            detail_url = url
        website = listing["website"] if _valid_http_url(listing["website"]) else ""
        results.append(
            {
                "Empresa": name,
                "Telefone comercial": phone,
                "Endereço": listing["address"],
                "Cidade": city.strip(),
                "UF": str(state).strip().upper(),
                "Site": website,
                "Ficha no diretório": detail_url,
                "Fonte": "BuscJá (redirecionamento do TeleListas.net)",
                "WhatsApp confirmado": "Não verificado",
            }
        )

    return results
