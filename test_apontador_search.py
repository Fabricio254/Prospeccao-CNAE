import unittest
from unittest.mock import Mock, patch

import requests

import apontador_search
from apontador_search import search_businesses, search_url


_RESULTS_HTML = """
<div class="poi search-result">
  <h3 class="title title--search-result">
    <a href="/local/es/vila_velha/C123/escritorio-a.html">Escritório A</a>
  </h3>
  <div class="search-result__address">Rua A, 10, Centro, Vila Velha - ES</div>
  <a class="phone" href="tel:+55 27 3333-4444">+55 27 3333-4444</a>
</div>
<div class="poi search-result">
  <h3 class="title title--search-result">
    <a href="/local/es/vila_velha/C456/escritorio-b.html">Escritório B</a>
  </h3>
  <div class="search-result__address">Rua B, Vila Velha - ES</div>
</div>
<div class="poi search-result">
  <h3 class="title title--search-result">
    <a href="/local/es/vila_velha/C123/escritorio-a.html">Escritório A</a>
  </h3>
  <div class="search-result__address">Rua A, 10, Centro, Vila Velha - ES</div>
  <a class="phone" href="tel:+55 27 3333-4444">+55 27 3333-4444</a>
</div>
"""

_PAGE_2_HTML = """
<div class="poi search-result">
  <h3 class="title title--search-result">
    <a href="/local/es/vila_velha/C789/escritorio-c.html">Escritório C</a>
  </h3>
  <div class="search-result__address">Rua C, Vila Velha - ES</div>
  <a class="phone" href="tel:+55 27 3333-5555">+55 27 3333-5555</a>
</div>
<div class="poi search-result">
  <h3 class="title title--search-result">
    <a href="/local/es/vila_velha/C123/escritorio-a.html">Escritório A</a>
  </h3>
  <div class="search-result__address">Rua A, 10, Centro, Vila Velha - ES</div>
  <a class="phone" href="tel:+55 27 3333-4444">+55 27 3333-4444</a>
</div>
<ul class="pagination-list">
  <li><a href="/local/search.html?q=contabilidade&amp;loc=Vila+Velha%2C+ES">Anterior</a></li>
</ul>
"""

_PAGE_1_WITH_NEXT = """
""" + _RESULTS_HTML + """
<ul class="pagination-list">
  <li><a href="/local/search.html?q=contabilidade&amp;loc=Vila+Velha%2C+ES&amp;page=2">Próximo</a></li>
</ul>
"""


class ApontadorSearchTests(unittest.TestCase):
    def test_builds_category_city_state_query(self):
        self.assertEqual(
            search_url("hotéis", "Vila Velha", "ES"),
            "https://www.apontador.com.br/local/search.html?q=hot%C3%A9is&loc=Vila+Velha%2C+ES",
        )

    def test_rejects_missing_query_values_and_invalid_state(self):
        for values in (
            ("", "Vila Velha", "ES"),
            ("hotéis", "", "ES"),
            ("hotéis", "Vila Velha", "XX"),
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                search_url(*values)

    @patch("apontador_search.requests.Session")
    @patch("apontador_search.time.sleep")
    def test_returns_phone_listings_and_deduplicates(self, sleep, session_factory):
        get = session_factory.return_value.get
        response = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=contabilidade",
        )
        response.text = _RESULTS_HTML
        get.return_value = response

        results = search_businesses("contabilidade", "Vila Velha", "ES")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["Empresa"], "Escritório A")
        self.assertEqual(results[0]["Telefone comercial"], "+55 27 3333-4444")
        self.assertEqual(results[0]["Endereço"], "Rua A, 10, Centro, Vila Velha - ES")
        self.assertTrue(
            results[0]["Ficha no diretório"].startswith(
                "https://www.apontador.com.br/local/"
            )
        )
        get.assert_called_once()
        self.assertFalse(get.call_args.kwargs["allow_redirects"])
        sleep.assert_not_called()

    @patch("apontador_search.requests.Session")
    @patch("apontador_search.time.sleep")
    def test_fetches_all_pages_and_deduplicates_between_pages(
        self, sleep, session_factory
    ):
        get = session_factory.return_value.get
        first_page = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=contabilidade",
            text=_PAGE_1_WITH_NEXT,
        )
        second_page = Mock(
            status_code=200,
            url=(
                "https://www.apontador.com.br/local/search.html"
                "?q=contabilidade&loc=Vila+Velha%2C+ES&page=2"
            ),
            text=_PAGE_2_HTML,
        )
        get.side_effect = [first_page, second_page]

        results = search_businesses("contabilidade", "Vila Velha", "ES")

        self.assertEqual(len(results), 2)
        self.assertEqual(
            [result["Empresa"] for result in results],
            ["Escritório A", "Escritório C"],
        )
        self.assertEqual(get.call_count, 2)
        self.assertIn("page=2", get.call_args_list[1].args[0])
        sleep.assert_called_once()

    @patch("apontador_search.requests.Session")
    @patch("apontador_search.time.sleep")
    def test_stops_when_directory_repeats_a_page(self, sleep, session_factory):
        get = session_factory.return_value.get
        first_page = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=contabilidade",
            text=_PAGE_1_WITH_NEXT,
        )
        repeated_page = Mock(
            status_code=200,
            url=(
                "https://www.apontador.com.br/local/search.html"
                "?q=contabilidade&loc=Vila+Velha%2C+ES&page=2"
            ),
            text=_PAGE_1_WITH_NEXT.replace("page=2", "page=3"),
        )
        get.side_effect = [first_page, repeated_page]

        results = search_businesses("contabilidade", "Vila Velha", "ES")

        self.assertEqual(len(results), 1)
        self.assertEqual(get.call_count, 2)
        sleep.assert_called_once()

    @patch("apontador_search.requests.Session")
    def test_rejects_external_pagination_link(self, session_factory):
        get = session_factory.return_value.get
        response = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=contabilidade",
        )
        response.text = _PAGE_1_WITH_NEXT.replace(
            "/local/search.html?q=contabilidade&amp;loc=Vila+Velha%2C+ES&amp;page=2",
            "https://example.com/search?page=2",
        )
        get.return_value = response

        with self.assertRaisesRegex(RuntimeError, "link de paginação inválido"):
            search_businesses("contabilidade", "Vila Velha", "ES")
        get.assert_called_once()

    @patch("apontador_search.requests.Session")
    @patch("apontador_search._MAX_PAGES", 1)
    def test_reports_safety_limit_instead_of_returning_partial_results(
        self, session_factory
    ):
        get = session_factory.return_value.get
        response = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=contabilidade",
            text=_PAGE_1_WITH_NEXT,
        )
        get.return_value = response

        with self.assertRaisesRegex(RuntimeError, "limite de segurança"):
            search_businesses("contabilidade", "Vila Velha", "ES")

    @patch("apontador_search.requests.Session")
    def test_reports_http_failure(self, session_factory):
        get = session_factory.return_value.get
        get.side_effect = requests.Timeout("timeout")
        with self.assertRaisesRegex(RuntimeError, "Não foi possível consultar"):
            search_businesses("contabilidade", "Vila Velha", "ES")

    @patch("apontador_search.requests.Session")
    def test_refuses_redirect(self, session_factory):
        get = session_factory.return_value.get
        get.return_value = Mock(
            status_code=301,
            url="https://www.apontador.com.br/local/search.html",
        )
        with self.assertRaisesRegex(RuntimeError, "redirecionou"):
            search_businesses("contabilidade", "Vila Velha", "ES")

    @patch("apontador_search.requests.Session")
    def test_reports_unrecognized_page(self, session_factory):
        get = session_factory.return_value.get
        response = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html",
        )
        response.text = "<html><body>Unexpected page structure</body></html>"
        get.return_value = response

        with self.assertRaisesRegex(RuntimeError, "resultados reconhecíveis"):
            search_businesses("contabilidade", "Vila Velha", "ES")


if __name__ == "__main__":
    unittest.main()
