import unittest
from unittest.mock import Mock, patch

import requests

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

    @patch("apontador_search.requests.get")
    def test_returns_phone_listings_and_deduplicates(self, get):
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

    @patch("apontador_search.requests.get")
    def test_reports_http_failure(self, get):
        get.side_effect = requests.Timeout("timeout")
        with self.assertRaisesRegex(RuntimeError, "Não foi possível consultar"):
            search_businesses("contabilidade", "Vila Velha", "ES")

    @patch("apontador_search.requests.get")
    def test_refuses_redirect(self, get):
        get.return_value = Mock(
            status_code=301,
            url="https://www.apontador.com.br/local/search.html",
        )
        with self.assertRaisesRegex(RuntimeError, "redirecionou"):
            search_businesses("contabilidade", "Vila Velha", "ES")

    @patch("apontador_search.requests.get")
    def test_reports_unrecognized_page(self, get):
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
