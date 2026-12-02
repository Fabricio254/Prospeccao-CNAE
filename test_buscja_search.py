import unittest
from unittest.mock import Mock, patch

import requests

from buscja_search import search_businesses, search_url


_RESULTS_HTML = """
<div class="card mt-2">
  <h5 class="card-title" data-idbi="1"
      data-url="/locais/es/vitoria/contabilidade/bu-1/escritorio-a">
    Escritório A
  </h5>
  <p class="card-text text-muted">Rua A, 10<br>Centro - Vitória - ES</p>
  <button class="botao ver-tel" data-telefone="(27) 3333-4444">Telefone</button>
  <button class="botao vai-site" data-site="https://example.com">Site</button>
</div>
<div class="card mt-2">
  <h5 class="card-title" data-idbi="2"
      data-url="/locais/es/vitoria/contabilidade/bu-2/sem-telefone">
    Sem telefone
  </h5>
  <p class="card-text text-muted">Rua B - Vitória - ES</p>
</div>
<div class="card mt-2">
  <h5 class="card-title" data-idbi="1"
      data-url="/locais/es/vitoria/contabilidade/bu-1/escritorio-a">
    Escritório A duplicado
  </h5>
  <button class="botao ver-tel" data-telefone="(27) 3333-4444">Telefone</button>
</div>
<div class="card mt-2">
  <h5 class="card-title" data-idbi="3"
      data-url="/locais/es/vitoria/contabilidade/bu-3/escritorio-a">
    Escritório A
  </h5>
  <button class="botao ver-tel" data-telefone="27 3333-4444">Telefone</button>
</div>
"""


class BuscjaSearchTests(unittest.TestCase):
    def test_builds_category_city_state_route(self):
        self.assertEqual(
            search_url("escritórios de contabilidade", "Vitória", "ES"),
            "https://www.buscja.com/es/vitoria/escritorios+de+contabilidade",
        )

    def test_rejects_missing_location_and_invalid_state(self):
        with self.assertRaises(ValueError):
            search_url("restaurantes", "", "ES")
        with self.assertRaises(ValueError):
            search_url("restaurantes", "Vitória", "XX")

    @patch("buscja_search.requests.get")
    def test_returns_phone_listings_deduplicated_and_skips_missing_phone(self, get):
        response = Mock(status_code=200, url="https://www.buscja.com/es/vitoria/contabilidade")
        response.text = _RESULTS_HTML
        get.return_value = response

        results = search_businesses("contabilidade", "Vitória", "ES")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["Empresa"], "Escritório A")
        self.assertEqual(results[0]["Telefone comercial"], "(27) 3333-4444")
        self.assertIn("Centro - Vitória - ES", results[0]["Endereço"])
        self.assertNotIn("Fonte", results[0])
        self.assertNotIn("WhatsApp confirmado", results[0])
        self.assertTrue(results[0]["Ficha no diretório"].startswith("https://www.buscja.com/"))
        get.assert_called_once()
        self.assertEqual(get.call_args.kwargs["allow_redirects"], False)

    @patch("buscja_search.requests.get")
    def test_reports_http_failure(self, get):
        get.side_effect = requests.Timeout("timeout")
        with self.assertRaisesRegex(RuntimeError, "Não foi possível consultar"):
            search_businesses("contabilidade", "Vitória", "ES")

    @patch("buscja_search.requests.get")
    def test_refuses_unexpected_redirect(self, get):
        response = Mock(status_code=302, url="https://www.buscja.com/es/vitoria/contabilidade")
        get.return_value = response
        with self.assertRaisesRegex(RuntimeError, "redirecionou"):
            search_businesses("contabilidade", "Vitória", "ES")

    @patch("buscja_search.requests.get")
    def test_reports_unrecognized_directory_page(self, get):
        response = Mock(status_code=200, url="https://www.buscja.com/es/vitoria/contabilidade")
        response.text = "<html><body>Unexpected page structure</body></html>"
        get.return_value = response

        with self.assertRaisesRegex(RuntimeError, "anúncios reconhecíveis"):
            search_businesses("contabilidade", "Vitória", "ES")


if __name__ == "__main__":
    unittest.main()
