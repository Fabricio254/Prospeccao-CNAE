from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import re
import time
import unicodedata
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

import requests


_BASE_URL = "https://www.apontador.com.br"
_ALLOWED_HOSTS = {"www.apontador.com.br"}
_STATE_CODES = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT",
    "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO",
    "RR", "SC", "SP", "SE", "TO",
}
_PAGE_DELAY_SECONDS = 0.75
_MAX_PAGES = 100
_MAX_REQUEST_ATTEMPTS = 4
_TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}
_MAX_RETRY_DELAY_SECONDS = 30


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
        self._in_pagination = False
        self._pagination_link = None
        self.next_page_url = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())

        if tag == "ul" and "pagination-list" in classes:
            self._in_pagination = True
        elif self._in_pagination and tag == "a":
            self._pagination_link = {"href": attrs.get("href", ""), "parts": []}

        if tag == "div" and {"poi", "search-result"}.issubset(classes):
            self._active_result = {
                "depth": len(self._stack),
                "listing": {"name": "", "phones": [], "address": "", "url": ""},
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
        if tag == "a" and self._in_pagination and self._pagination_link:
            label = "".join(self._pagination_link["parts"])
            normalized_label = unicodedata.normalize("NFKD", label)
            normalized_label = "".join(
                char for char in normalized_label
                if not unicodedata.combining(char)
            ).strip().casefold()
            if normalized_label == "proximo":
                self.next_page_url = self._pagination_link["href"]
            self._pagination_link = None

        if self._capture and self._capture["tag"] == tag:
            value = re.sub(r"\s+", " ", "".join(self._capture["parts"])).strip()
            if self._active_result:
                field = self._capture["field"]
                if field == "phone":
                    self._active_result["listing"]["phones"].append(value)
                else:
                    self._active_result["listing"][field] = value
            self._capture = None

        if self._stack and tag in self._stack:
            reverse_index = self._stack[::-1].index(tag)
            del self._stack[len(self._stack) - reverse_index - 1:]
            if tag == "div" and self._active_result:
                if self._active_result["depth"] == len(self._stack):
                    self._active_result = None
        if tag == "ul" and self._in_pagination:
            self._in_pagination = False

    def handle_data(self, data):
        if self._in_pagination and self._pagination_link:
            self._pagination_link["parts"].append(data)
        elif self._capture:
            self._capture["parts"].append(data)


def _validate_next_page_url(current_url, next_page_url):
    candidate = urljoin(current_url, next_page_url)
    parts = urlsplit(candidate)
    current_query = parse_qs(urlsplit(current_url).query)
    next_query = parse_qs(parts.query)
    if (
        parts.scheme != "https"
        or parts.hostname not in _ALLOWED_HOSTS
        or parts.path != "/local/search.html"
        or next_query.get("q") != current_query.get("q")
        or next_query.get("loc") != current_query.get("loc")
    ):
        raise RuntimeError(
            "O Apontador retornou um link de paginação inválido; a busca foi interrompida."
        )
    return candidate


def _phone_digits(phone):
    return re.sub(r"\D", "", phone)


def _is_brazilian_mobile(phone):
    digits = _phone_digits(phone)
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("55") and len(digits) in {12, 13}:
        digits = digits[2:]
    if len(digits) == 12 and digits.startswith("0"):
        digits = digits[1:]
    return len(digits) == 11 and digits[2] == "9"


def _preferred_phone(phones):
    unique_phones = []
    seen_digits = set()
    for phone in phones:
        digits = _phone_digits(phone)
        if digits and digits not in seen_digits:
            unique_phones.append(phone)
            seen_digits.add(digits)

    return next(
        (phone for phone in unique_phones if _is_brazilian_mobile(phone)),
        unique_phones[0] if unique_phones else "",
    )


def _retry_delay(retry_after, attempt):
    delay = None
    if retry_after:
        try:
            delay = float(retry_after)
        except ValueError:
            try:
                retry_time = parsedate_to_datetime(retry_after)
                if retry_time.tzinfo is None:
                    retry_time = retry_time.replace(tzinfo=timezone.utc)
                delay = (retry_time - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                delay = None

    if delay is None:
        delay = 2 ** (attempt - 1)
    return min(max(delay, 0), _MAX_RETRY_DELAY_SECONDS)


def _get_page(session, page_url, page_number):
    request_options = {
        "headers": {
            "User-Agent": "ZampaSysLeadSearch/1.0",
            "Accept": "text/html",
        },
        "timeout": 20,
        "allow_redirects": False,
    }

    for attempt in range(1, _MAX_REQUEST_ATTEMPTS + 1):
        try:
            response = session.get(page_url, **request_options)
        except requests.RequestException as exc:
            if attempt == _MAX_REQUEST_ATTEMPTS:
                raise RuntimeError(
                    f"Não foi possível consultar a página {page_number} do Apontador "
                    f"após {attempt} tentativas. A busca foi interrompida para não "
                    f"mostrar resultados incompletos. Tente novamente. Detalhe: {exc}"
                ) from exc
            time.sleep(_retry_delay(None, attempt))
            continue

        if response.status_code in _TRANSIENT_STATUS_CODES:
            if attempt == _MAX_REQUEST_ATTEMPTS:
                raise RuntimeError(
                    f"O Apontador permaneceu indisponível na página {page_number} "
                    f"(HTTP {response.status_code}) após {attempt} tentativas. "
                    "A busca foi interrompida para não mostrar resultados incompletos. "
                    "Tente novamente mais tarde."
                )
            time.sleep(
                _retry_delay(response.headers.get("Retry-After"), attempt)
            )
            continue

        try:
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Não foi possível consultar a página {page_number} do Apontador: {exc}"
            ) from exc
        return response


def search_businesses(category, city, state):
    """Fetch every unique public Apontador result page for the requested search."""
    page_url = search_url(category, city, state)
    results = []
    seen_listings = set()
    seen_pages = set()
    visited_urls = set()
    page_number = 0
    session = requests.Session()

    try:
        while page_url:
            if page_url in visited_urls:
                break
            visited_urls.add(page_url)
            if page_number:
                time.sleep(_PAGE_DELAY_SECONDS)
            page_number += 1

            response = _get_page(session, page_url, page_number)

            if 300 <= response.status_code < 400:
                raise RuntimeError(
                    f"O Apontador redirecionou a página {page_number}; "
                    "tente novamente mais tarde."
                )

            final_url = urlsplit(response.url)
            if final_url.hostname not in _ALLOWED_HOSTS:
                raise RuntimeError(
                    "O endereço do Apontador mudou; a busca foi interrompida."
                )

            parser = _SearchResultsParser()
            parser.feed(response.text)
            if not parser.results:
                if page_number == 1:
                    raise RuntimeError(
                        "A página do Apontador não apresentou resultados reconhecíveis. "
                        "O diretório pode ter alterado o layout."
                    )
                break

            page_signature = tuple(
                (
                    listing["url"].strip(),
                    listing["name"].strip().casefold(),
                    tuple(sorted(_phone_digits(phone) for phone in listing["phones"])),
                    listing["address"].strip().casefold(),
                )
                for listing in parser.results
            )
            if page_signature in seen_pages:
                break
            seen_pages.add(page_signature)

            for listing in parser.results:
                name = listing["name"].strip()
                phone = _preferred_phone(listing["phones"])
                if not name or not phone:
                    continue

                phone_digits = re.sub(r"\D", "", phone)
                key = (name.casefold(), phone_digits)
                if key in seen_listings:
                    continue
                seen_listings.add(key)

                detail_url = (
                    urljoin(_BASE_URL, listing["url"]) if listing["url"] else page_url
                )
                if urlsplit(detail_url).hostname not in _ALLOWED_HOSTS:
                    detail_url = page_url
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

            if not parser.next_page_url:
                break
            if page_number >= _MAX_PAGES:
                raise RuntimeError(
                    f"A busca ultrapassou o limite de segurança de {_MAX_PAGES} páginas."
                )
            page_url = _validate_next_page_url(page_url, parser.next_page_url)
    finally:
        session.close()

    return results
