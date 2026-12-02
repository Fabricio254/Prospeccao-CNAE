import unittest

import pandas as pd

from whatsapp_links import (
    build_phone_copy_table_html,
    is_brazilian_mobile,
    linkify_phone_column,
    whatsapp_display_text,
    whatsapp_web_url,
)


class WhatsappLinksTests(unittest.TestCase):
    def test_adds_brazil_country_code_to_local_phone(self):
        self.assertEqual(
            whatsapp_web_url("(27) 3333-4444"),
            "https://web.whatsapp.com/send?phone=552733334444",
        )

    def test_preserves_country_code(self):
        self.assertEqual(
            whatsapp_web_url("+55 27 99999-1234"),
            "https://web.whatsapp.com/send?phone=5527999991234",
        )

    def test_removes_international_dialing_prefix(self):
        self.assertEqual(
            whatsapp_web_url("0055 (27) 3333-4444"),
            "https://web.whatsapp.com/send?phone=552733334444",
        )

    def test_rejects_missing_or_incomplete_phone(self):
        for value in ("", None, "sem telefone", "3333-4444"):
            with self.subTest(value=value):
                self.assertEqual(whatsapp_web_url(value), "")

    def test_identifies_brazilian_mobile_number_formats(self):
        for value in (
            "(27) 99999-1234",
            "+55 27 99999-1234",
            "0055 27 99999-1234",
            "027 99999-1234",
        ):
            with self.subTest(value=value):
                self.assertTrue(is_brazilian_mobile(value))

        for value in (
            "(27) 3333-4444",
            "+1 212 555 0199",
            "",
            None,
        ):
            with self.subTest(value=value):
                self.assertFalse(is_brazilian_mobile(value))

    def test_link_text_extracts_phone_number(self):
        self.assertIn(r"phone=(\d+)", whatsapp_display_text())

    def test_linkify_returns_display_copy_and_preserves_export_data(self):
        source = pd.DataFrame(
            {"Telefone comercial": ["(27) 3333-4444"], "Empresa": ["Oficina A"]}
        )

        display = linkify_phone_column(source, "Telefone comercial")

        self.assertEqual(
            display.iloc[0]["Telefone comercial"],
            "https://web.whatsapp.com/send?phone=552733334444",
        )
        self.assertEqual(source.iloc[0]["Telefone comercial"], "(27) 3333-4444")
        self.assertIsNot(display, source)

    def test_copy_table_has_copy_button_and_whatsapp_link(self):
        source = pd.DataFrame(
            {
                "Telefone comercial": ["(27) 3333-4444"],
                "Empresa": ["Oficina A"],
                "Ficha": ["https://example.com/empresa"],
            }
        )

        table_html = build_phone_copy_table_html(
            source, "Telefone comercial", {"Ficha": "Abrir anúncio"}
        )

        self.assertIn('data-phone="552733334444"', table_html)
        self.assertIn(
            'href="https://web.whatsapp.com/send?phone=552733334444"', table_html
        )
        self.assertIn('title="Copiar número"', table_html)
        self.assertIn('placeholder="Pesquisar resultados"', table_html)
        self.assertIn("data-sort-index", table_html)
        self.assertIn("Abrir anúncio", table_html)
        self.assertEqual(source.iloc[0]["Telefone comercial"], "(27) 3333-4444")

    def test_copy_table_mobile_filter_marks_mobile_and_landline_rows(self):
        source = pd.DataFrame(
            {
                "Telefone comercial": [
                    "(27) 99999-1234",
                    "(27) 3333-4444",
                    "",
                ],
                "Empresa": ["Móvel", "Fixo", "Sem telefone"],
            }
        )

        table_html = build_phone_copy_table_html(
            source, "Telefone comercial", show_mobile_filter=True
        )

        self.assertIn('class="mobile-filter" type="checkbox"', table_html)
        self.assertIn("Somente com celular", table_html)
        self.assertEqual(table_html.count('data-mobile="true"'), 1)
        self.assertEqual(table_html.count('data-mobile="false"'), 1)

    def test_copy_table_escapes_cells_and_rejects_non_http_links(self):
        source = pd.DataFrame(
            {
                "Telefone comercial": ["(27) 3333-4444"],
                "Empresa": ['<img src=x onerror="alert(1)">'],
                "Ficha": ["javascript:alert(1)"],
            }
        )

        table_html = build_phone_copy_table_html(
            source, "Telefone comercial", {"Ficha": "Abrir anúncio"}
        )

        self.assertIn("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;", table_html)
        self.assertNotIn('href="javascript:alert(1)"', table_html)
        self.assertIn("javascript:alert(1)", table_html)

    def test_apontador_listing_column_is_removed_from_display_only(self):
        source = pd.DataFrame(
            [
                {
                    "Empresa": "Oficina A",
                    "Telefone comercial": "+55 27 3333-4444",
                    "Endereço": "Rua A, 10",
                    "Cidade": "Vila Velha",
                    "UF": "ES",
                    "Ficha no diretório": "https://example.com/anuncio",
                }
            ]
        )
        display = source.drop(columns=["Ficha no diretório"])

        table_html = build_phone_copy_table_html(
            display,
            "Telefone comercial",
        )

        self.assertIn("Oficina A", table_html)
        self.assertIn(
            'href="https://web.whatsapp.com/send?phone=552733334444"', table_html
        )
        self.assertNotIn("Ficha no diretório", table_html)
        self.assertNotIn("Abrir anúncio", table_html)
        self.assertIn("Ficha no diretório", source.columns)


if __name__ == "__main__":
    unittest.main()
