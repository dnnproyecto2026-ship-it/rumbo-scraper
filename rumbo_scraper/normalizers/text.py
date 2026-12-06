"""Text normalization shared by parsers."""

import re
import unicodedata


_DOBLE_CODIFICADO = re.compile("[\u00c3\u00c2][\u0080-\u00bf]")
_CONTROL_C1 = re.compile("[\u0080-\u009f]")


def repair_encoding(texto: str) -> str:
    """Undo the mis-encodings some sources serve (audit 2026-12-06).

    "MalargÃ¼e" is UTF-8 read as Latin-1: it goes back. INFoD writes the
    ü of Malargüe and Bilingüe as "í" plus the control character U+009C.
    Any other C1 control character is a Windows-1252 dash or quote read as
    Latin-1 ("\x96" is "–"); the five bytes Windows-1252 leaves undefined go.
    """
    if _DOBLE_CODIFICADO.search(texto):
        try:
            texto = texto.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
    texto = texto.replace("\u00ed\u009c", "\u00fc")
    return _CONTROL_C1.sub(lambda m: m.group().encode("latin-1").decode("cp1252", errors="ignore"), texto)


def clean_text(value: str | None) -> str:
    """Collapse whitespace, remove invisible non-breaking spaces and repair
    mis-encoded letters (`repair_encoding`).

    A missing value normalizes to the empty string. Parsers read optional
    fields straight from the source documents, so raising here would only turn
    an absent label into a crash far from its cause.
    """
    if value is None:
        return ""
    return re.sub(r"\s+", " ", repair_encoding(str(value)).replace("\xa0", " ")).strip()


def comparison_key(value: str | None) -> str:
    """Return a lowercase, accent-free key suitable for comparisons."""
    normalized = unicodedata.normalize("NFKD", clean_text(value))
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()
