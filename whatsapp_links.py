import re
from urllib.parse import urlencode


_WHATSAPP_DISPLAY_TEXT = r"https://web\.whatsapp\.com/send\?phone=(\d+)"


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
