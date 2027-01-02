"""The readers a model writes: one file for one site, tried apart, adopted by code and undone by code.

A new reader never touches the parsers everybody shares. It is ``rumbo_scraper/parsers/de_sitio/<site>.py`` in a worktree of its own, with

    def leer(html: str, programa: str, nivel: str) -> dict   # {"duracion_anios": 4.0, "titulo": "...", "modalidad": "Presencial"}; None for what it cannot read

and, once adopted, a copy in this machine's folder (``maquina_fija/agentes/lectores/``), which only that site's pages use. Undoing it is taking that
file away. What it reads goes through the same proof, the same second reading and the same audit as everything else.

``permitido`` refuses by its text any reader that reaches for a file, the network or another process. It is a filter and not a cell: that is why
the trial also runs in another process with no keys in its environment.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType
from typing import Any

from rumbo_scraper.agentes.cola import CARPETA

EN_EL_REPO = "rumbo_scraper/parsers/de_sitio"
_IMPORTA = {"re", "html", "unicodedata", "json", "math", "typing", "dataclasses", "__future__", "bs4", "rumbo_scraper.normalizers.text", "rumbo_scraper.parsers.duracion",
            "rumbo_scraper.parsers.titulo", "rumbo_scraper.parsers.datos_posgrado", "rumbo_scraper.parsers.generico"}
_NI_NOMBRAR = {"open", "exec", "eval", "compile", "globals", "locals", "vars", "getattr", "setattr", "delattr", "input", "breakpoint", "memoryview", "os", "sys", "io", "subprocess",
               "shutil", "pathlib", "Path", "importlib", "builtins", "modules", "socket", "httpx", "requests", "urllib", "codecs", "system", "popen", "ctypes", "pickle", "threading"}

_carpeta = CARPETA
_cargados: dict[Path, tuple[str, ModuleType | None]] = {}


def usar(carpeta: Path) -> None:
    global _carpeta
    _carpeta = Path(carpeta)


def nombre(sitio: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", sitio.lower()).strip("_")


def instalado(sitio: str) -> Path:
    return _carpeta / "lectores" / f"{nombre(sitio)}.py"


def permitido(codigo: str, prueba: bool = False) -> str | None:
    """Why this text may not run here, or None."""
    if len(codigo) > 30_000:
        return "es demasiado largo para un lector"
    try:
        arbol = ast.parse(codigo)
    except SyntaxError as error:
        return f"no es Python: {error.msg}"
    for n in ast.walk(arbol):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            modulos = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]
            for m in modulos:
                propio = prueba and (m == "unittest" or m.startswith(EN_EL_REPO.replace("/", ".")))
                if m not in _IMPORTA and not propio or getattr(n, "level", 0):
                    return f"importa {m or 'algo relativo'}"
            usados = [a.name for a in n.names] if isinstance(n, ast.ImportFrom) else []
        else:
            usados = [n.id] if isinstance(n, ast.Name) else [n.attr] if isinstance(n, ast.Attribute) else []
        for x in usados:
            if x in _NI_NOMBRAR or x.startswith("__") and x not in ("__name__", "__file__") or x == "*":
                return f"usa {x}"
    if not prueba and not any(isinstance(n, ast.FunctionDef) and n.name == "leer" for n in arbol.body):
        return "no tiene la función leer(html, programa, nivel)"
    return None


def _modulo(ruta: Path) -> ModuleType | None:
    codigo = ruta.read_text(encoding="utf-8")
    huella = hashlib.sha256(codigo.encode()).hexdigest()
    if _cargados.get(ruta, ("",))[0] != huella:
        modulo = None
        if permitido(codigo) is None:
            espec = importlib.util.spec_from_file_location(f"_lector_{ruta.stem}", ruta)
            modulo = importlib.util.module_from_spec(espec)
            espec.loader.exec_module(modulo)
        _cargados[ruta] = (huella, modulo)
    return _cargados[ruta][1]


def leer(sitio: str, html: str, programa: str, nivel: str) -> dict[str, Any]:
    """What the site's own reader says, if it has one; nothing if it breaks."""
    ruta = instalado(sitio)
    try:
        modulo = _modulo(ruta) if sitio and ruta.exists() else None
        dicho = modulo.leer(html, programa, nivel) if modulo else {}
    except Exception:
        return {}
    bueno = {"duracion_anios": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool), "titulo": lambda v: isinstance(v, str) and bool(v.strip()),
             "modalidad": lambda v: v in ("Presencial", "Virtual", "Semipresencial")}
    return {c: v for c, v in (dicho or {}).items() if c in bueno and v is not None and bueno[c](v)}


# ------------------------------------------------------------------------------------------------ the pages that taught something
def guardar_caso(carpeta: Path, pais: str, caso: dict[str, Any], por_sitio: int, por_pais: int) -> None:
    """Keep a page with what it said: a later change has to read the same. A few of each site, and each country its own."""
    destino = Path(carpeta) / "casos" / pais
    destino.mkdir(parents=True, exist_ok=True)
    clase = "no_leido" if caso["pendiente"] else "leido" if caso["esperado"] else "no_dice"
    archivo = destino / f"{nombre(caso['sitio'])}-{clase}-{hashlib.sha256((caso['clave'] + caso['url']).encode()).hexdigest()[:10]}.json"
    if not archivo.exists() and (len(list(destino.glob(f"{nombre(caso['sitio'])}-{clase}-*.json"))) >= por_sitio or len(list(destino.glob("*.json"))) >= por_pais):
        return
    temporal = archivo.with_suffix(f".{id(caso)}.tmp")
    temporal.write_text(json.dumps({**caso, "html": caso["html"][:400_000]}, ensure_ascii=False), encoding="utf-8")
    temporal.replace(archivo)


def casos(*carpetas: Path, sitio: str = "") -> list[dict[str, Any]]:
    salida = []
    for carpeta in carpetas:
        for x in sorted(Path(carpeta).rglob(f"{nombre(sitio)}-*.json" if sitio else "*.json")):
            salida.append({**json.loads(x.read_text(encoding="utf-8")), "archivo": str(x)})
    return salida


def repasar(guardados: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The kept pages that no longer read the same: an approved value that changed, or one where the page says none."""
    from rumbo_scraper.agentes.lectura import valores

    rotos = []
    for x in guardados:
        hoy = valores(x["html"], x["programa"], x["nivel"], x["sitio"])
        mal = {c: hoy.get(c) for c, v in x["esperado"].items() if hoy.get(c) != v} | {c: hoy[c] for c in x.get("callados", []) if hoy.get(c) is not None}
        if mal:
            rotos.append({"clave": x["clave"], "pais": x["clave"].split(":")[0], "url": x["url"], "esperado": x["esperado"], "ahora": mal})
    return rotos


def destrabados(guardados: list[dict[str, Any]]) -> int:
    """How many fields the pages say and nobody read are read now, and confirmed by the second reading."""
    from rumbo_scraper.agentes import segunda
    from rumbo_scraper.agentes.lectura import valores

    n = 0
    for x in guardados:
        hoy = valores(x["html"], x["programa"], x["nivel"], x["sitio"]) if x.get("pendiente") else {}
        n += sum(hoy.get(c) is not None and segunda.confirma(x["html"], c, hoy[c]) for c in x.get("pendiente", []))
    return n


def main(argv: list[str]) -> int:
    """``python -m rumbo_scraper.agentes.lectores SITE READER CASES...``: the trial's last step, in a process of its own."""
    import tempfile

    sitio, lector, *carpetas = argv
    guardados = casos(*map(Path, carpetas))
    antes = {x["clave"] for x in repasar(guardados)}
    previos = destrabados([x for x in guardados if x["sitio"] == sitio])
    with tempfile.TemporaryDirectory() as tmp:
        usar(Path(tmp))
        instalado(sitio).parent.mkdir()
        instalado(sitio).write_text(Path(lector).read_text(encoding="utf-8"), encoding="utf-8")
        rotos = [x for x in repasar(guardados) if x["clave"] not in antes]
        nuevos = destrabados([x for x in guardados if x["sitio"] == sitio]) - previos
    print(json.dumps({"rotos": rotos[:5], "destrabados": nuevos, "casos": len(guardados)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import sys

    from rumbo_scraper.agentes import lectores as este   # (run as a script it would be a second copy, and ``lectura`` looks at the first)

    raise SystemExit(este.main(sys.argv[1:]))
