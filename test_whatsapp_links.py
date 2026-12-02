import unittest

import pandas as pd

from whatsapp_links import (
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


if __name__ == "__main__":
    unittest.main()
