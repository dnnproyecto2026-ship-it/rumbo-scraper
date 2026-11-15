"""The numbers of the progress board, from production (read-only).

    python -m rumbo_scraper.database.tablero

Every catalogue Rumbo publishes, each with what its offers have (a plan, a degree, a duration) and why a plan is
missing where the survey knows: universities and university institutes by institution, tertiary institutes by
province (1,600 institutes are too many rows to read), postgraduates by university. Courses are listed with no rows:
production has no such level yet. The result goes to ``data/tablero.json`` as the documents the board reads
(``catalogos/<catalogo>``, each with its rows), ready for one batch write.
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

SALIDA = Path("data/tablero.json")
SONDEO = Path("entregables/avance/sondeo_universidades.csv")

POR_OFERTA = """
select case when c.nivel = 'posgrado' then 'posgrados' when u.tipo_institucion = 'instituto_terciario' then 'terciarios'
            when u.tipo_institucion = 'instituto_universitario' then 'institutos_universitarios' else 'universidades' end catalogo,
       case when u.tipo_institucion = 'instituto_terciario' and c.nivel <> 'posgrado' then coalesce(p.nombre, 'Sin provincia')
            else u.nombre_corto end clave,
       case when u.tipo_institucion = 'instituto_terciario' and c.nivel <> 'posgrado' then '' else u.nombre_oficial end nombre,
       u.id universidad_id, coalesce(o.url_oficial, '') url,
       exists (select 1 from planes_estudio pe join planes_materias pm on pm.plan_id = pe.id where pe.oferta_id = o.id and pe.vigente) con_plan,
       coalesce(o.titulo_otorgado, '') <> '' con_titulo, coalesce(o.duracion_anios, 0) > 0 con_duracion
from ofertas_publicadas op join ofertas o on o.id = op.oferta_id join carreras c on c.id = o.carrera_id
join universidades u on u.id = o.universidad_id
left join sedes s on s.id = o.sede_id left join localidades l on l.id = s.localidad_id left join provincias p on p.id = l.provincia_id
"""

CATALOGOS = {
    "universidades": ("Universidades", "Grado y pregrado de las universidades", "universidad"),
    "institutos_universitarios": ("Institutos universitarios", "Grado y pregrado de los institutos universitarios", "instituto"),
    "terciarios": ("Terciarios", "Institutos superiores no universitarios, por provincia", "provincia"),
    "posgrados": ("Posgrados", "Especializaciones, maestrías, doctorados y diplomaturas", "universidad"),
    "academias": ("Academias de arte", "Escuelas privadas de actuación, música, cine y danza fuera del padrón oficial: relevadas, todavía no en producción", "academia"),
    "cursos": ("Cursos", "Plataformas de formación (Coderhouse, Digital House, EducaciónIT, Henry): relevados, todavía no en producción", "proveedor"),
}


def motivos_por_pagina() -> dict[str, str]:
    """The survey's reason a page has no plan, by page."""
    if not SONDEO.exists():
        return {}
    with SONDEO.open(encoding="utf-8-sig") as archivo:
        return {f["url"]: f["motivo"] for f in csv.DictReader(archivo, delimiter=";")}


def documentos(filas: list[dict], motivos: dict[str, str]) -> list[dict]:
    """The writes for the board: a document per catalogue and per row."""
    grupos: dict[tuple[str, str], dict] = {}
    instituciones: dict[tuple[str, str], set] = defaultdict(set)
    for f in filas:
        clave = (f["catalogo"], f["clave"])
        g = grupos.setdefault(clave, {"catalogo": f["catalogo"], "clave": f["clave"], "nombre": f["nombre"], "ofertas": 0,
                                       "con_plan": 0, "con_titulo": 0, "con_duracion": 0, "motivos": Counter()})
        g["ofertas"] += 1
        g["con_plan"] += f["con_plan"]
        g["con_titulo"] += f["con_titulo"]
        g["con_duracion"] += f["con_duracion"]
        instituciones[clave].add(f["universidad_id"])
        if not f["con_plan"]:
            g["motivos"][motivos.get(f["url"], "sin_sondear" if f["url"] else "sin_pagina")] += 1
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    salida = []
    totales: dict[str, Counter] = defaultdict(Counter)
    filas_de: dict[str, list[dict]] = defaultdict(list)
    for (catalogo, clave), g in sorted(grupos.items()):
        g["instituciones"] = len(instituciones[(catalogo, clave)])
        g["motivos"] = dict(g["motivos"])
        for campo in ("ofertas", "con_plan", "con_titulo", "con_duracion", "instituciones"):
            totales[catalogo][campo] += g[campo]
        totales[catalogo].update({f"motivo:{k}": n for k, n in g["motivos"].items()})
        filas_de[catalogo].append({k: v for k, v in g.items() if k != "catalogo"})
    for catalogo, (titulo, descripcion, unidad) in CATALOGOS.items():
        t = totales.get(catalogo, Counter())
        salida.append({"op": "set", "path": f"catalogos/{catalogo}", "data": {
            "catalogo": catalogo, "titulo": titulo, "descripcion": descripcion, "unidad": unidad,
            "orden": list(CATALOGOS).index(catalogo), "actualizado": ahora,
            **{c: t[c] for c in ("ofertas", "con_plan", "con_titulo", "con_duracion", "instituciones")},
            "motivos": {k.split(":", 1)[1]: n for k, n in t.items() if k.startswith("motivo:")}, "filas": filas_de.get(catalogo, [])}})
    return salida


def documento_de_cursos(carpeta: Path = Path("data/cursos")) -> dict:
    """The courses catalogue, from each provider's file: production has no such level yet. Its measures are its own
    (a course has no plan of years): with a syllabus (none taken: each provider gives it behind a form), with a level,
    with a duration."""
    filas, tot = [], Counter()
    for archivo in sorted(carpeta.glob("*.json")):
        datos = json.loads(archivo.read_text())
        cursos = datos.get("cursos") or []
        fila = {"clave": datos["proveedor"], "nombre": datos.get("fuente") or "", "ofertas": len(cursos), "con_plan": 0,
                "con_titulo": sum(1 for c in cursos if c.get("nivel")), "con_duracion": sum(1 for c in cursos if c.get("duracion_semanas")),
                "instituciones": 1, "motivos": {"temario_tras_formulario": len(cursos)} if cursos else {}}
        filas.append(fila)
        tot.update({k: fila[k] for k in ("ofertas", "con_plan", "con_titulo", "con_duracion", "instituciones")})
    titulo, descripcion, unidad = CATALOGOS["cursos"]
    return {"catalogo": "cursos", "titulo": titulo, "descripcion": descripcion, "unidad": unidad, "orden": list(CATALOGOS).index("cursos"),
            "actualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **tot,
            "motivos": {"temario_tras_formulario": tot["ofertas"]} if tot["ofertas"] else {}, "filas": filas,
            "etiquetas": {"plan": "Con temario", "titulo": "Con nivel", "duracion": "Con duración"}}


def documento_de_academias(carpeta: Path = Path("data/academias")) -> dict:
    """The arts academies catalogue, from each academy's file: a row per academy, its programs and the durations known."""
    filas, tot = [], Counter()
    for archivo in sorted(carpeta.glob("*.json")):
        datos = json.loads(archivo.read_text())
        programas = datos.get("programas") or []
        fila = {"clave": archivo.stem, "nombre": datos["nombre"], "ofertas": len(programas), "con_plan": 0,
                "con_titulo": sum(1 for p in programas if p.get("titulo") or p.get("tipo")),
                "con_duracion": sum(1 for p in programas if p.get("duracion_anios")), "instituciones": 1,
                "motivos": {"sin_plan_publicado": len(programas)} if programas else {}}
        filas.append(fila)
        tot.update({k: fila[k] for k in ("ofertas", "con_plan", "con_titulo", "con_duracion", "instituciones")})
    titulo, descripcion, unidad = CATALOGOS["academias"]
    return {"catalogo": "academias", "titulo": titulo, "descripcion": descripcion, "unidad": unidad, "orden": list(CATALOGOS).index("academias"),
            "actualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **tot,
            "motivos": {"sin_plan_publicado": tot["ofertas"]} if tot["ofertas"] else {}, "filas": filas,
            "etiquetas": {"plan": "Con plan", "titulo": "Con tipo", "duracion": "Con duración"}}


def main() -> None:
    import psycopg
    from psycopg.rows import dict_row

    from rumbo_scraper.database.avance_produccion import url_de_la_base

    with psycopg.connect(url_de_la_base(), autocommit=True, row_factory=dict_row) as conexion:
        conexion.execute("set statement_timeout = 180000")
        filas = conexion.execute(POR_OFERTA).fetchall()
    for f in filas:
        f["universidad_id"] = str(f["universidad_id"])
    salida = [d for d in documentos(filas, motivos_por_pagina()) if d["path"] not in ("catalogos/cursos", "catalogos/academias")]
    salida.append({"op": "set", "path": "catalogos/cursos", "data": documento_de_cursos()})
    salida.append({"op": "set", "path": "catalogos/academias", "data": documento_de_academias()})
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False))
    print(f"{len(salida)} documentos -> {SALIDA}")


if __name__ == "__main__":
    main()
