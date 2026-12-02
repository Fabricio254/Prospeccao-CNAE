import re
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlsplit

import requests


_BASE_URL = "https://www.apontador.com.br"
_ALLOWED_HOSTS = {"www.apontador.com.br"}
_STATE_CODES = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT",
    "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO",
    "RR", "SC", "SP", "SE", "TO",
}


def search_url(category, city, state):
    category = str(category).strip()
    city = str(city).strip()
    state = str(state).strip().upper()
    if (
        not category
        or not city
        or state not in _STATE_CODES
        or len(category) > 100
        or len(city) > 100
    ):
        raise ValueError("Informe categoria, cidade e estado válidos.")

    query = urlencode({"q": category, "loc": f"{city}, {state}"})
    return f"{_BASE_URL}/local/search.html?{query}"


class _SearchResultsParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.results = []
        self._active_result = None
        self._stack = []
        self._capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())

        if tag == "div" and {"poi", "search-result"}.issubset(classes):
            self._active_result = {
                "depth": len(self._stack),
                "listing": {"name": "", "phone": "", "address": "", "url": ""},
            }
            self.results.append(self._active_result["listing"])

        if self._active_result:
            listing = self._active_result["listing"]
            if tag == "h3" and "title--search-result" in classes:
                self._capture = {"tag": tag, "field": "name", "parts": []}
            elif tag == "a" and self._capture and self._capture["field"] == "name":
                listing["url"] = attrs.get("href", "")
            elif tag == "div" and "search-result__address" in classes:
                self._capture = {"tag": tag, "field": "address", "parts": []}
            elif tag == "a" and "phone" in classes:
                self._capture = {"tag": tag, "field": "phone", "parts": []}

        self._stack.append(tag)

    def handle_endtag(self, tag):
        if self._capture and self._capture["tag"] == tag:
            value = re.sub(r"\s+", " ", "".join(self._capture["parts"])).strip()
            if self._active_result:
                self._active_result["listing"][self._capture["field"]] = value
            self._capture = None

        if self._stack and tag in self._stack:
            reverse_index = self._stack[::-1].index(tag)
            del self._stack[len(self._stack) - reverse_index - 1:]
            if tag == "div" and self._active_result:
                if self._active_result["depth"] == len(self._stack):
                    self._active_result = None

    def handle_data(self, data):
        if self._capture:
            self._capture["parts"].append(data)


def search_businesses(category, city, state):
    """Fetch one public Apontador search page requested by the user."""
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
        raise RuntimeError(f"Não foi possível consultar o Apontador: {exc}") from exc

    if 300 <= response.status_code < 400:
        raise RuntimeError("O Apontador redirecionou a busca; tente novamente mais tarde.")

    final_url = urlsplit(response.url)
    if final_url.hostname not in _ALLOWED_HOSTS:
        raise RuntimeError("O endereço do Apontador mudou; a busca foi interrompida.")

    parser = _SearchResultsParser()
    parser.feed(response.text)
    if not parser.results:
        raise RuntimeError(
            "A página do Apontador não apresentou resultados reconhecíveis. "
            "O diretório pode ter alterado o layout."
        )

    results = []
    seen = set()
    for listing in parser.results:
        name = listing["name"].strip()
        phone = listing["phone"].strip()
        if not name or not phone:
            continue

        phone_digits = re.sub(r"\D", "", phone)
        key = (name.casefold(), phone_digits)
        if key in seen:
            continue
        seen.add(key)

        detail_url = urljoin(_BASE_URL, listing["url"]) if listing["url"] else url
        if urlsplit(detail_url).hostname not in _ALLOWED_HOSTS:
            detail_url = url
        results.append(
            {
                "Empresa": name,
                "Telefone comercial": phone,
                "Endereço": listing["address"],
                "Cidade": city.strip(),
                "UF": str(state).strip().upper(),
                "Ficha no diretório": detail_url,
            }
        )

    return results
