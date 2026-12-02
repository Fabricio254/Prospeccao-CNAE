import html
import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit

import pandas as pd


_WHATSAPP_DISPLAY_TEXT = r"https://web\.whatsapp\.com/send\?phone=(\d+)"


def is_brazilian_mobile(phone):
    """Return whether a phone matches the Brazilian mobile-number pattern."""
    if phone is None or pd.isna(phone):
        return False
    value = str(phone).strip()
    digits = re.sub(r"\D", "", value)
    if digits.startswith("00"):
        digits = digits[2:]
    if value.startswith("+") and not digits.startswith("55"):
        return False
    if digits.startswith("55") and len(digits) in {12, 13}:
        digits = digits[2:]
    if len(digits) == 12 and digits.startswith("0"):
        digits = digits[1:]
    return len(digits) == 11 and digits[2] == "9"


def whatsapp_web_url(phone):
    """Return a WhatsApp Web link for a valid-looking phone number."""
    value = str(phone or "").strip()
    digits = re.sub(r"\D", "", value)
    if digits.startswith("00"):
        digits = digits[2:]

    if len(digits) in {11, 12} and digits.startswith("0"):
        digits = digits[1:]

    if len(digits) in {10, 11}:
        digits = f"55{digits}"
    elif not (
        digits.startswith("55") and len(digits) in {12, 13}
        or value.startswith("+") and 10 <= len(digits) <= 15
    ):
        return ""

    return "https://web.whatsapp.com/send?" + urlencode({"phone": digits})


def whatsapp_display_text():
    return _WHATSAPP_DISPLAY_TEXT


def linkify_phone_column(frame, column):
    """Create a display-only copy with phone numbers linked to WhatsApp Web."""
    if column not in frame.columns:
        raise KeyError(f"Coluna de telefone ausente: {column}")

    display_frame = frame.copy()
    display_frame[column] = display_frame[column].map(whatsapp_web_url)
    return display_frame


def build_phone_copy_table_html(
    frame, phone_column, link_columns=None, show_mobile_filter=False
):
    """Build a results table with WhatsApp links and per-phone copy buttons."""
    if phone_column not in frame.columns:
        raise KeyError(f"Coluna de telefone ausente: {phone_column}")

    link_columns = link_columns or {}
    missing_columns = set(link_columns) - set(frame.columns)
    if missing_columns:
        raise KeyError(f"Colunas de link ausentes: {', '.join(sorted(missing_columns))}")

    def cell_text(value):
        if value is None or pd.isna(value):
            return ""
        return str(value)

    headers = "".join(
        f'<th><button class="sort-button" type="button" data-sort-index="{index}">'
        f'{html.escape(str(column))}<span aria-hidden="true"> ↕</span></button></th>'
        for index, column in enumerate(frame.columns)
    )
    rows = []
    for _, row in frame.iterrows():
        cells = []
        for column in frame.columns:
            value = cell_text(row[column])
            escaped_value = html.escape(value)
            if column == phone_column and value:
                whatsapp_url = whatsapp_web_url(value)
                is_mobile = str(is_brazilian_mobile(value)).lower()
                phone_display = (
                    parse_qs(urlsplit(whatsapp_url).query).get("phone", [value])[0]
                    if whatsapp_url
                    else value
                )
                copy_value = html.escape(phone_display, quote=True)
                copy_button = (
                    f'<button class="copy-button" type="button" '
                    f'data-phone="{copy_value}" title="Copiar número" '
                    f'aria-label="Copiar número {html.escape(phone_display, quote=True)}">'
                    '<svg viewBox="0 0 16 16" aria-hidden="true">'
                    '<path d="M5 4V2.5A1.5 1.5 0 0 1 6.5 1h7A1.5 1.5 0 0 1 15 2.5v9a1.5 1.5 0 0 1-1.5 1.5H12v.5a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 2 13.5v-8A1.5 1.5 0 0 1 3.5 4H5Zm1.5-1.5V4h4A1.5 1.5 0 0 1 12 5.5V11h1.5v-9h-7ZM3.5 5.5v8h7v-8h-7Z"/>'
                    '</svg></button>'
                )
                phone_link = (
                    f'<a href="{html.escape(whatsapp_url, quote=True)}" '
                    f'target="_blank" rel="noopener noreferrer">{html.escape(phone_display)}</a>'
                    if whatsapp_url
                    else escaped_value
                )
                cells.append(
                    f'<td class="phone-cell" data-mobile="{is_mobile}">'
                    f'{copy_button}{phone_link}</td>'
                )
            elif column in link_columns and value:
                parsed_url = urlsplit(value)
                if parsed_url.scheme.lower() in {"http", "https"}:
                    label = html.escape(link_columns[column])
                    cells.append(
                        f'<td><a href="{html.escape(value, quote=True)}" '
                        f'target="_blank" rel="noopener noreferrer">{label}</a></td>'
                    )
                else:
                    cells.append(f"<td>{escaped_value}</td>")
            else:
                cells.append(f"<td>{escaped_value}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")

    table_body = "".join(rows)
    copy_icon = (
        '<svg viewBox="0 0 16 16" aria-hidden="true">'
        '<path d="M5 4V2.5A1.5 1.5 0 0 1 6.5 1h7A1.5 1.5 0 0 1 15 2.5v9a1.5 1.5 0 0 1-1.5 1.5H12v.5a1.5 1.5 0 0 1-1.5 1.5h-7A1.5 1.5 0 0 1 2 13.5v-8A1.5 1.5 0 0 1 3.5 4H5Zm1.5-1.5V4h4A1.5 1.5 0 0 1 12 5.5V11h1.5v-9h-7ZM3.5 5.5v8h7v-8h-7Z"/>'
        "</svg>"
    )
    script = """
    const table = document.querySelector("table");
    const search = document.querySelector(".table-search");
    const sortState = new Map();
    document.querySelectorAll(".sort-button").forEach((button) => {
      button.addEventListener("click", () => {
        const index = Number(button.dataset.sortIndex);
        const direction = sortState.get(index) === "asc" ? "desc" : "asc";
        sortState.clear();
        sortState.set(index, direction);
        const rows = Array.from(table.tBodies[0].rows);
        const collator = new Intl.Collator(undefined, {numeric: true, sensitivity: "base"});
        rows.sort((a, b) => {
          const result = collator.compare(a.cells[index].innerText, b.cells[index].innerText);
          return direction === "asc" ? result : -result;
        });
        rows.forEach((row) => table.tBodies[0].appendChild(row));
      });
    });
    search.addEventListener("input", () => {
      filterRows();
    });
    const mobileFilter = document.querySelector(".mobile-filter");
    if (mobileFilter) mobileFilter.addEventListener("change", filterRows);
    function filterRows() {
      const query = search.value.trim().toLocaleLowerCase();
      const mobileOnly = mobileFilter && mobileFilter.checked;
      Array.from(table.tBodies[0].rows).forEach((row) => {
        const matchesSearch = row.innerText.toLocaleLowerCase().includes(query);
        const phoneCell = row.querySelector(".phone-cell");
        const matchesMobile = !mobileOnly || (phoneCell && phoneCell.dataset.mobile === "true");
        row.hidden = !matchesSearch || !matchesMobile;
      });
    }
    document.addEventListener("click", async (event) => {
      const button = event.target.closest(".copy-button");
      if (!button) return;
      const phone = button.dataset.phone;
      try {
        let copied = false;
        if (navigator.clipboard && window.isSecureContext) {
          try {
            await navigator.clipboard.writeText(phone);
            copied = true;
          } catch (error) {}
        }
        if (!copied) {
          const input = document.createElement("textarea");
          input.value = phone;
          input.style.position = "fixed";
          input.style.opacity = "0";
          document.body.appendChild(input);
          input.select();
          const copied = document.execCommand("copy");
          input.remove();
          if (!copied) throw new Error("Falha ao copiar");
        }
        button.innerHTML = '<span aria-hidden="true">✓</span>';
        button.title = "Número copiado";
        window.setTimeout(() => {
          button.innerHTML = COPY_ICON;
          button.title = "Copiar número";
        }, 1200);
      } catch (error) {
        button.title = "Não foi possível copiar o número";
      }
    });
    """
    mobile_filter_control = (
        '<label class="mobile-filter-label">'
        '<input class="mobile-filter" type="checkbox">'
        '<span>Somente com celular</span></label>'
        if show_mobile_filter
        else ""
    )
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<style>
body {{ margin: 0; color: #31333f; font: 13px Arial, sans-serif; }}
.toolbar {{ padding: 4px 0 8px; }}
.toolbar-content {{ display: flex; align-items: center; flex-wrap: wrap; gap: 12px; }}
.table-search {{ box-sizing: border-box; width: min(320px, 100%); padding: 7px 9px;
  border: 1px solid #d5d9e0; border-radius: 5px; font: inherit; }}
.mobile-filter-label {{ display: inline-flex; align-items: center; gap: 6px;
  cursor: pointer; color: #31333f; }}
.mobile-filter {{ width: 16px; height: 16px; accent-color: #c83d50; cursor: pointer; }}
.table-wrap {{ max-height: 470px; overflow: auto; border: 1px solid #e6eaf1;
  border-radius: 6px; }}
table {{ border-collapse: collapse; width: 100%; }}
th {{ position: sticky; top: 0; z-index: 1; background: #f0f2f6;
  text-align: left; font-weight: 500; white-space: nowrap; }}
th, td {{ border-bottom: 1px solid #e6eaf1; padding: 8px 7px; }}
td {{ vertical-align: middle; }}
tr:hover td {{ background: #f8f9fb; }}
a {{ color: #1769aa; text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
.sort-button {{ border: 0; padding: 0; background: transparent; color: inherit;
  font: inherit; cursor: pointer; }}
.sort-button span {{ color: #8a9099; }}
.phone-cell {{ white-space: nowrap; }}
.copy-button {{ display: inline-flex; align-items: center; justify-content: center;
  width: 23px; height: 23px; margin-right: 5px; padding: 3px; border: 1px solid transparent;
  border-radius: 4px; background: transparent; color: #64748b; cursor: pointer;
  vertical-align: middle; }}
.copy-button:hover, .copy-button:focus-visible {{ border-color: #cbd5e1; background: #eef2f7; }}
.copy-button svg {{ width: 15px; height: 15px; fill: currentColor; }}
</style>
</head>
<body>
<div class="toolbar"><div class="toolbar-content">
<input class="table-search" type="search" placeholder="Pesquisar resultados"
  aria-label="Pesquisar resultados">{mobile_filter_control}</div></div>
<div class="table-wrap"><table><thead><tr>{headers}</tr></thead>
<tbody>{table_body}</tbody></table></div>
<script>const COPY_ICON = {json.dumps(copy_icon)};{script}</script>
</body>
</html>"""
