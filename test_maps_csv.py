import io
import unittest

import pandas as pd

from maps_csv import guess_column, normalize_maps_leads, read_maps_csv, safe_export_frame


class MapsCsvTests(unittest.TestCase):
    def test_reads_semicolon_csv_and_preserves_phone_as_text(self):
        frame = read_maps_csv(
            "Nome da Empresa;Telefone;Cidade\nOficina Exemplo;+55 27 3333-4444;Vitória".encode()
        )

        self.assertEqual(frame.iloc[0]["Telefone"], "+55 27 3333-4444")
        self.assertEqual(guess_column(frame.columns, "company"), "Nome da Empresa")
        self.assertEqual(guess_column(frame.columns, "phone"), "Telefone")

    def test_normalizes_external_leads_and_marks_whatsapp_unverified(self):
        frame = pd.DataFrame(
            {
                "Estabelecimento": ["Oficina Exemplo"],
                "Telefone comercial": ["(27) 3333-4444"],
                "Município": ["Vitória"],
                "UF": ["ES"],
            }
        )

        leads = normalize_maps_leads(
            frame,
            {
                "company": "Estabelecimento",
                "phone": "Telefone comercial",
                "city": "Município",
                "state": "UF",
            },
        )

        self.assertEqual(leads.iloc[0]["Empresa"], "Oficina Exemplo")
        self.assertEqual(leads.iloc[0]["Telefone comercial listado"], "(27) 3333-4444")
        self.assertEqual(leads.iloc[0]["WhatsApp confirmado"], "Não verificado")
        self.assertIn("maps/search", leads.iloc[0]["Link da ficha/fonte"])

    def test_rejects_non_http_map_links_and_generates_search_link(self):
        frame = pd.DataFrame(
            {
                "Name": ["Oficina Exemplo"],
                "Phone": ["(27) 3333-4444"],
                "Maps URL": ["javascript:alert(1)"],
            }
        )

        leads = normalize_maps_leads(
            frame,
            {"company": "Name", "phone": "Phone", "maps_url": "Maps URL"},
        )

        self.assertTrue(leads.iloc[0]["Link da ficha/fonte"].startswith("https://"))

    def test_export_escapes_spreadsheet_formulas(self):
        frame = pd.DataFrame({"Empresa": ["=HYPERLINK(\"https://example.com\")"], "Telefone": ["+5527999999999"]})

        safe = safe_export_frame(frame)
        excel = io.BytesIO()
        safe.to_excel(excel, index=False, sheet_name="Leads")

        self.assertEqual(safe.iloc[0]["Empresa"][0], "'")
        self.assertEqual(safe.iloc[0]["Telefone"], "'+5527999999999")
        self.assertTrue(excel.getvalue().startswith(b"PK"))


if __name__ == "__main__":
    unittest.main()
