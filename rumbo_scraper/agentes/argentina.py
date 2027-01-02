"""Argentina in the queue: its register, and who else is working on it.

The other countries have their register in the repository. Argentina's is the scraper's own base, so it is copied from there, only
reading, to ``maquina_fija/agentes/padron/argentina.csv``: the same columns, one row per career or programme. What it leaves out is
what the exporter leaves out (cycles for those who already have a degree, the Ministry's guide as a page).

Nobody's work is done twice:

- plans of study are not asked here. The machine's lines and the Mac's two tasks (``rumbo-posgrado-universidades``,
  ``rumbo-terciarios-diario``) load those; this reads degree, duration and modality, which they do not;
- a postgraduate with a page of its own is the line ``pos_datos``'s while that line is running: it asks the same page the same
  three things. The queue takes those with no page, and all of them if the line has been still for two days.
"""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

from rumbo_scraper.agentes.cola import CARPETA

COLUMNAS = ["pais", "codigo_universidad", "universidad", "sigla", "tipo_institucion", "programa", "nivel", "titulo", "duracion_anios", "modalidad", "fuente_url", "sitio_web"]
RAIZ = Path(__file__).resolve().parents[2]


def ruta(carpeta: Path | None = None) -> Path:
    return Path(carpeta or CARPETA) / "padron" / "argentina.csv"


def nivel_de(nombre: str, nivel: str | None) -> str:
    """A master's a university listed among its degrees is a postgraduate programme all the same (the exporter's rule)."""
    posgrado = re.match(r"(?i)(maestr[íi]a|mag[íi]ster|doctorado|especializaci[óo]n|especialidad)\b", nombre)
    if posgrado:
        return {"m": "maestria", "d": "doctorado", "e": "especializacion"}[posgrado[1][0].lower()]
    return (nivel or "").strip().lower()


def filas(instituciones: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The register's rows, from the catalogue as the exporter writes it: one entry per institution, its sections under ``datos``."""
    from rumbo_scraper.database.exportar_catalogo import _ES_LA_GUIA, es_un_ciclo, no_es_una_carrera

    salida = []
    for entrada in instituciones:
        datos = entrada["datos"]
        u = datos["universidades"][0]
        fija = {"pais": "ARG", "codigo_universidad": u["nombre_oficial"], "universidad": u["nombre_oficial"], "sigla": u.get("nombre_corto") or "",
                "tipo_institucion": (u.get("tipo_institucion") or "universidad").replace("_", " "), "sitio_web": u.get("sitio_web") or ""}
        paginas, modalidades = defaultdict(list), defaultdict(set)
        for o in datos.get("ofertas") or []:
            if o.get("url_oficial") and not _ES_LA_GUIA.search(o["url_oficial"]) and o["url_oficial"] not in paginas[o["carrera_nombre"]]:
                paginas[o["carrera_nombre"]].append(o["url_oficial"])
            modalidades[o["carrera_nombre"]].add(o.get("modalidad") or "")
        for x in datos.get("carreras") or []:
            nombre = x["nombre_carrera"]
            if no_es_una_carrera(nombre) or es_un_ciclo(nombre, x.get("descripcion_breve")):
                continue
            # (One offer with its modality says nothing of the one without.)
            suyas = modalidades.get(nombre) or {""}
            salida.append({**fija, "programa": nombre, "nivel": nivel_de(nombre, x.get("nivel")), "titulo": x.get("titulo_otorgado") or "",
                           "duracion_anios": str(x.get("duracion_anios") or ""), "modalidad": "" if "" in suyas else " / ".join(sorted(suyas)),
                           # Two pages for one career are two campuses or two versions: which one is asked is not for a program to choose.
                           "fuente_url": paginas[nombre][0] if len(paginas.get(nombre) or []) == 1 else ""})
        for x in datos.get("posgrados") or []:
            nombre, meses = x["nombre_programa"], x.get("duracion_meses")
            url = x.get("url_oficial") or ""
            salida.append({**fija, "programa": nombre, "nivel": nivel_de(nombre, nivel_de(x.get("tipo_posgrado") or "", "")), "titulo": x.get("titulo_otorgado") or "",
                           "duracion_anios": f"{meses / 12:g}" if meses else "", "modalidad": x.get("modalidad") or "", "fuente_url": "" if _ES_LA_GUIA.search(url) else url})
    return salida


def de_la_base(todo: Callable[[str, str], list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """The scraper's base in the exporter's shape, reading four tables and none of the 400,000 subjects."""
    from rumbo_scraper.database.exportar_catalogo import tipo_de_institucion

    carreras = todo("carreras", "id,universidad_id,nombre_carrera,nivel,titulo_otorgado,duracion_anios,descripcion_breve")
    nombre, de = {c["id"]: c["nombre_carrera"] for c in carreras}, {c["id"]: c["universidad_id"] for c in carreras}
    por: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for c in carreras:
        por[c["universidad_id"]]["carreras"].append(c)
    for o in todo("ofertas_academicas", "id,carrera_id,url_oficial,modalidad"):
        if o["carrera_id"] in nombre:
            por[de[o["carrera_id"]]]["ofertas"].append({**o, "carrera_nombre": nombre[o["carrera_id"]]})
    for p in todo("posgrados", "id,universidad_id,nombre_programa,tipo_posgrado,titulo_otorgado,duracion_meses,modalidad,url_oficial"):
        por[p["universidad_id"]]["posgrados"].append(p)
    return [{"datos": {"universidades": [{**u, "tipo_institucion": tipo_de_institucion(u["nombre_oficial"])}], **por[u["id"]]}}
            for u in todo("universidades", "id,nombre_oficial,nombre_corto,sitio_web")]


def escribir(instituciones: list[dict[str, Any]], destino: Path) -> int:
    """Whole or not at all: a reader never sees half a register."""
    suyas = filas(instituciones)
    if not suyas:
        raise RuntimeError("el padrón de Argentina vino vacío: queda el que había")
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".tmp")
    with temporal.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, COLUMNAS)
        escritor.writeheader()
        escritor.writerows(suyas)
    temporal.replace(destino)
    return len(suyas)


def actualizar(operador: Path, carpeta: Path | None = None) -> str:
    """Copy the register again, with the operator's own ``.env`` and only in this child process. What it says goes to the log."""
    from dotenv import dotenv_values

    from rumbo_scraper.agentes.ia import entorno

    claves = {k: v for k, v in dotenv_values(operador / ".env").items() if k.startswith("SUPABASE") and v} if (operador / ".env").exists() else {}
    r = subprocess.run([sys.executable, "-m", "rumbo_scraper.agentes.argentina", str(ruta(carpeta)), str(operador)], cwd=RAIZ,
                       env={**entorno(), "PYTHONPATH": ".", **claves}, capture_output=True, text=True, timeout=1800)
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or ["sin mensaje"])[-1][:300])
    return r.stdout.strip()


def vencido(cfg: dict[str, Any], carpeta: Path, ahora: float | None = None) -> bool:
    archivo = ruta(carpeta)
    return bool(cfg["argentina"]["operador"]) and (not archivo.exists() or (ahora or time.time()) - archivo.stat().st_mtime > cfg["argentina"]["padron_horas"] * 3600)


def linea_activa(cfg: dict[str, Any], linea: str, ahora: float | None = None) -> bool:
    """Whether the operator's line ran these days. Not knowing where the operator lives counts as running: the work is left to it."""
    if not cfg["argentina"]["operador"]:
        return True
    carpeta = Path(cfg["argentina"]["operador"]).expanduser() / "maquina_fija"
    senales = [x.stat().st_mtime for x in (carpeta / f"turno_{linea}", carpeta / f"linea_{linea}.log") if x.exists()]
    return bool(senales) and (ahora or time.time()) - max(senales) < cfg["argentina"]["linea_quieta_horas"] * 3600


def main() -> int:
    destino, operador = Path(sys.argv[1]), Path(sys.argv[2])
    catalogo, motivo = operador / "data" / "catalogo_depurado.json", "no hay claves de la base del scraper"
    if os.environ.get("SUPABASE_URL"):
        from rumbo_scraper.database.supabase import get_supabase_client, select_all

        try:
            cliente = get_supabase_client()
            print(f"{escribir(de_la_base(lambda tabla, columnas: select_all(cliente.table(tabla).select(columnas))), destino)} programas, de la base del scraper")
            return 0
        except Exception as error:   # (its text may carry the base's address: only its kind is told)
            motivo = f"la base del scraper no contestó ({type(error).__name__})"
    if catalogo.exists():
        dia = time.strftime("%d/%m/%Y", time.localtime(catalogo.stat().st_mtime))
        print(f"{escribir(json.loads(catalogo.read_text(encoding='utf-8'))['universidades'], destino)} programas, del catálogo exportado el {dia}: {motivo}")
        return 0
    print(f"{motivo} y no está data/catalogo_depurado.json", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
