"""PDFs set in Calibri whose "ti" and "fí" ligatures have no Unicode (IUGNA's plans): every
extractor reads both as U+FFFD ("Matemá�co", "geo�sica"). The two glyphs differ in
width (as a share of the letter size: "fí" 0.529-0.536, "ti" 0.557-0.564, in all 450 of them in
IUGNA's eleven plans), so each is told from the document itself. In bold only the headings'
"título" appears. A glyph none of this accounts for stays as it is read."""

from __future__ import annotations

import io

ROTA = "�"


def _letras(fuente: str, ancho: float, sigue: str) -> str:
    nombre = fuente.split("+")[-1]
    if nombre == "Calibri":
        if 0.525 <= ancho <= 0.540:
            return "fí"
        if 0.553 <= ancho <= 0.568:
            return "ti"
    if nombre == "Calibri-Bold" and sigue.startswith("tulo"):
        return "tí"
    return ROTA


def texto_reparado(documento: bytes | str) -> str | None:
    """The PDF's text with those ligatures read, line by line; ``None`` if it has none of them."""
    import pdfplumber

    paginas: list[str] = []
    habia = False
    with pdfplumber.open(io.BytesIO(documento) if isinstance(documento, bytes) else documento) as pdf:
        for pagina in pdf.pages:
            letras = pagina.chars
            for i, c in enumerate(letras):
                if c["text"] == ROTA:
                    habia = True
                    sigue = "".join(x["text"] for x in letras[i + 1:i + 5])
                    c["text"] = _letras(c["fontname"], (c["x1"] - c["x0"]) / c["size"], sigue)
            paginas.append(pagina.extract_text(x_tolerance=1.5) or "")
    return "\n".join(paginas) if habia else None
