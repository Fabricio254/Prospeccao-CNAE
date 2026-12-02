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


_MULTIPLE_PHONES_HTML = """
<div class="poi search-result">
  <h3 class="title title--search-result">
    <a href="/local/es/vila_velha/C123/oficina-a.html">Oficina A</a>
  </h3>
  <div class="search-result__address">Rua A, 10</div>
  <a class="phone" href="tel:+55 27 3333-4444">+55 27 3333-4444</a>
  <a class="phone" href="tel:+55 27 99999-1234">+55 27 99999-1234</a>
  <a class="phone" href="tel:+55 27 99999-1234">+55 27 99999-1234</a>
</div>
"""

_MULTIPLE_LANDLINES_HTML = """
<div class="poi search-result">
  <h3 class="title title--search-result">
    <a href="/local/es/vila_velha/C123/oficina-a.html">Oficina A</a>
  </h3>
  <div class="search-result__address">Rua A, 10</div>
  <a class="phone" href="tel:+55 27 3333-4444">+55 27 3333-4444</a>
  <a class="phone" href="tel:+55 27 3333-5555">+55 27 3333-5555</a>
</div>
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

    def test_retry_delay_uses_retry_after_and_caps_wait(self):
        self.assertEqual(apontador_search._retry_delay("3", 1), 3)
        self.assertEqual(
            apontador_search._retry_delay("120", 1),
            apontador_search._MAX_RETRY_DELAY_SECONDS,
        )
        self.assertEqual(apontador_search._retry_delay(None, 3), 4)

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
    def test_prefers_brazilian_mobile_when_listing_has_multiple_phones(
        self, sleep, session_factory
    ):
        response = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=oficina",
            text=_MULTIPLE_PHONES_HTML,
        )
        session_factory.return_value.get.return_value = response

        results = search_businesses("oficina", "Vila Velha", "ES")

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["Telefone comercial"], "+55 27 99999-1234"
        )

    @patch("apontador_search.requests.Session")
    @patch("apontador_search.time.sleep")
    def test_uses_first_number_when_no_mobile_can_be_identified(
        self, sleep, session_factory
    ):
        response = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=oficina",
            text=_MULTIPLE_LANDLINES_HTML,
        )
        session_factory.return_value.get.return_value = response

        results = search_businesses("oficina", "Vila Velha", "ES")

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["Telefone comercial"], "+55 27 3333-4444"
        )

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
        self.assertEqual(len(results), 2)
        self.assertEqual(
            [result["Telefone comercial"] for result in results],
            ["+55 27 3333-4444", "+55 27 3333-5555"],
        )
        self.assertEqual(get.call_count, 2)
        self.assertIn("page=2", get.call_args_list[1].args[0])
        sleep.assert_called_once()

    @patch("apontador_search.requests.Session")
    @patch("apontador_search.time.sleep")
    def test_retries_temporary_503_on_later_page(self, sleep, session_factory):
        get = session_factory.return_value.get
        first_page = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=contabilidade",
            text=_PAGE_1_WITH_NEXT,
        )
        unavailable = Mock(
            status_code=503,
            headers={"Retry-After": "3"},
            url=(
                "https://www.apontador.com.br/local/search.html"
                "?q=contabilidade&loc=Vila+Velha%2C+ES&page=2"
            ),
        )
        second_page = Mock(
            status_code=200,
            url=(
                "https://www.apontador.com.br/local/search.html"
                "?q=contabilidade&loc=Vila+Velha%2C+ES&page=2"
            ),
            text=_PAGE_2_HTML,
        )
        get.side_effect = [first_page, unavailable, second_page]

        results = search_businesses("contabilidade", "Vila Velha", "ES")

        self.assertEqual(len(results), 2)
        self.assertEqual(get.call_count, 3)
        self.assertEqual(
            [call.args[0] for call in sleep.call_args_list],
            [apontador_search._PAGE_DELAY_SECONDS, 3],
        )

    @patch("apontador_search.requests.Session")
    @patch("apontador_search.time.sleep")
    @patch("apontador_search._MAX_REQUEST_ATTEMPTS", 2)
    def test_stops_without_partial_results_after_retries_exhausted(
        self, sleep, session_factory
    ):
        get = session_factory.return_value.get
        first_page = Mock(
            status_code=200,
            url="https://www.apontador.com.br/local/search.html?q=contabilidade",
            text=_PAGE_1_WITH_NEXT,
        )
        unavailable = Mock(
            status_code=503,
            headers={},
            url=(
                "https://www.apontador.com.br/local/search.html"
                "?q=contabilidade&loc=Vila+Velha%2C+ES&page=2"
            ),
        )
        get.side_effect = [first_page, unavailable, unavailable]

        with self.assertRaisesRegex(
            RuntimeError, "página 2.*HTTP 503.*resultados incompletos"
        ):
            search_businesses("contabilidade", "Vila Velha", "ES")

        self.assertEqual(get.call_count, 3)
        sleep.assert_any_call(apontador_search._PAGE_DELAY_SECONDS)
        sleep.assert_any_call(1)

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
    @patch("apontador_search.time.sleep")
    def test_reports_http_failure_after_retries(self, sleep, session_factory):
        get = session_factory.return_value.get
        get.side_effect = requests.Timeout("timeout")
        with self.assertRaisesRegex(RuntimeError, "Não foi possível consultar"):
            search_businesses("contabilidade", "Vila Velha", "ES")
        self.assertEqual(get.call_count, 4)
        self.assertEqual(sleep.call_count, 3)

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
