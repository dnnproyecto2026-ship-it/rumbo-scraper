"""Fill the scraper's base with the work still to do, from production (read-only).

    python -m rumbo_scraper.database.sembrar_desde_produccion [--terciarios | --posgrados] [SIGLA ...]

The scraper's base is where plans are read and verified before they go to production. A new, empty one does not
need the whole catalogue scraped again: production already has it. What is left to do is the offers of grado and
pregrado that have no plan yet, so this copies the universities, campuses, careers and offers of exactly those, with
the page of each offer. Run through ``en_la_nueva.py`` (or with SUPABASE_* pointing at the base to fill). A second run
adds nothing that is already there.
"""

from __future__ import annotations

import sys
from typing import Any

SIN_PLAN = """
select o.id, o.universidad_id, o.carrera_id, o.sede_id, o.modalidad, o.titulo_otorgado, o.duracion_anios, o.url_oficial
from ofertas_publicadas op join ofertas o on o.id = op.oferta_id
join carreras c on c.id = o.carrera_id join universidades u on u.id = o.universidad_id
where c.nivel in ('grado', 'pregrado') and u.tipo_institucion = any(%s)
  and not exists (select 1 from planes_estudio pe join planes_materias pm on pm.plan_id = pe.id
                  where pe.oferta_id = o.id and pe.vigente)
"""


def por_lotes(filas: list[dict[str, Any]], tamano: int = 400) -> list[list[dict[str, Any]]]:
    return [filas[i:i + tamano] for i in range(0, len(filas), tamano)]


def sin_repetir(filas: list[dict[str, Any]], *claves: str) -> list[dict[str, Any]]:
    """The rows with their key columns seen once (an upsert refuses a batch that names a row twice)."""
    vistas: set[tuple] = set()
    resultado = []
    for fila in filas:
        clave = tuple(fila[c] for c in claves)
        if clave not in vistas:
            vistas.add(clave)
            resultado.append(fila)
    return resultado


POSGRADOS_PENDIENTES = """
select distinct on (o.universidad_id, c.nombre) o.universidad_id, c.nombre, o.titulo_otorgado, o.duracion_anios, o.modalidad, o.url_oficial
from ofertas_publicadas op join ofertas o on o.id = op.oferta_id join carreras c on c.id = o.carrera_id
where c.nivel = 'posgrado' and (coalesce(o.duracion_anios, 0) = 0 or coalesce(o.titulo_otorgado, '') = ''
  or not exists (select 1 from planes_estudio pe join planes_materias pm on pm.plan_id = pe.id where pe.oferta_id = o.id and pe.vigente))
order by o.universidad_id, c.nombre, o.url_oficial nulls last
"""


def tipo_de_posgrado(nombre: str) -> str | None:
    """The kind a programme's name says."""
    bajo = nombre.lower()
    # (Written as the readers look for them: ``planes_posgrados`` takes only these three.)
    for palabra, tipo in (("doctorado", "Doctorado"), ("maestr", "Maestría"), ("magister", "Maestría"), ("especializaci", "Especialización"),
                          ("diplomatura", "Diplomatura")):
        if palabra in bajo:
            return tipo
    return None


def sembrar_posgrados(conexion, siglas: set[str]) -> None:
    """The postgraduates still missing a duration, a degree or a plan, with what production knows of them: the readers
    fill only what is empty."""
    from rumbo_scraper.database.supabase import get_supabase_client, select_all

    filas = conexion.execute(POSGRADOS_PENDIENTES).fetchall()
    universidades = conexion.execute(
        "select id, nombre_oficial, nombre_corto, tipo_gestion, tipo_institucion, anio_fundacion, sitio_web from universidades "
        "where id = any(%s)", (list({f["universidad_id"] for f in filas}),)).fetchall()
    if siglas:
        universidades = [u for u in universidades if u["nombre_corto"] in siglas]
    base = get_supabase_client()
    for lote in por_lotes(sin_repetir([{k: u[k] for k in ("nombre_oficial", "nombre_corto", "tipo_gestion", "tipo_institucion",
                                                          "anio_fundacion", "sitio_web")} for u in universidades], "nombre_oficial")):
        base.table("universidades").upsert(lote, on_conflict="nombre_oficial").execute()
    nuevas = {u["nombre_oficial"]: u["id"] for u in select_all(base.table("universidades").select("id,nombre_oficial"))}
    de = {u["id"]: nuevas[u["nombre_oficial"]] for u in universidades}
    programas = sin_repetir([{"universidad_id": de[f["universidad_id"]], "nombre_programa": f["nombre"], "tipo_posgrado": tipo_de_posgrado(f["nombre"]),
                              "titulo_otorgado": f["titulo_otorgado"] or None, "modalidad": f["modalidad"], "url_oficial": f["url_oficial"],
                              "duracion_meses": round(float(f["duracion_anios"]) * 12) if f["duracion_anios"] else None}
                             for f in filas if f["universidad_id"] in de], "universidad_id", "nombre_programa")
    for lote in por_lotes(programas):
        base.table("posgrados").upsert(lote, on_conflict="universidad_id,nombre_programa").execute()
    print(f"sembrados: {len(universidades)} universidades, {len(programas)} posgrados pendientes")


def main() -> None:
    import psycopg
    from psycopg.rows import dict_row

    from rumbo_scraper.database.avance_produccion import url_de_la_base
    from rumbo_scraper.database.supabase import get_supabase_client, select_all

    siglas = set(a for a in sys.argv[1:] if not a.startswith("--"))
    with psycopg.connect(url_de_la_base(), autocommit=True, row_factory=dict_row) as conexion:
        conexion.execute("set statement_timeout = 180000")
        tipos = ["instituto_terciario"] if "--terciarios" in sys.argv else ["universidad", "instituto_universitario"]
        if "--posgrados" in sys.argv:
            return sembrar_posgrados(conexion, siglas)
        ofertas = conexion.execute(SIN_PLAN, (tipos,)).fetchall()
        ids_u = list({o["universidad_id"] for o in ofertas})
        universidades = conexion.execute(
            "select id, nombre_oficial, nombre_corto, tipo_gestion, tipo_institucion, anio_fundacion, sitio_web "
            "from universidades where id = any(%s)", (ids_u,)).fetchall()
        if siglas:
            universidades = [u for u in universidades if u["nombre_corto"] in siglas]
            validas = {u["id"] for u in universidades}
            ofertas = [o for o in ofertas if o["universidad_id"] in validas]
        sedes = conexion.execute(
            "select s.id, s.universidad_id, s.nombre, s.calle, s.numero, s.tipo, l.nombre as localidad, p.nombre as provincia "
            "from sedes s left join localidades l on l.id = s.localidad_id left join provincias p on p.id = l.provincia_id "
            "where s.id = any(%s)", (list({o["sede_id"] for o in ofertas if o["sede_id"]}),)).fetchall()
        carreras = conexion.execute(
            "select id, nombre, nivel from carreras where id = any(%s)", (list({o["carrera_id"] for o in ofertas}),)).fetchall()
    print(f"producción: {len(universidades)} universidades, {len(sedes)} sedes, {len(carreras)} carreras, {len(ofertas)} ofertas", flush=True)

    base = get_supabase_client()

    def subir(tabla: str, filas: list[dict[str, Any]], conflicto: str) -> None:
        for lote in por_lotes(filas):
            base.table(tabla).upsert(lote, on_conflict=conflicto).execute()

    localidades = sin_repetir([{"nombre_localidad": s["localidad"], "provincia": s["provincia"]}
                               for s in sedes if s["localidad"] and s["provincia"]], "nombre_localidad", "provincia")
    subir("localidades", localidades, "nombre_localidad,provincia")
    loc_id = {(l["nombre_localidad"], l["provincia"]): l["id"] for l in select_all(base.table("localidades").select("*"))}

    subir("universidades", sin_repetir([{k: u[k] for k in ("nombre_oficial", "nombre_corto", "tipo_gestion", "tipo_institucion",
                                                        "anio_fundacion", "sitio_web")} for u in universidades], "nombre_oficial"),
          "nombre_oficial")
    uni_nueva = {u["nombre_oficial"]: u["id"] for u in select_all(base.table("universidades").select("id,nombre_oficial"))}
    uni_de = {u["id"]: uni_nueva[u["nombre_oficial"]] for u in universidades}

    filas_sedes = sin_repetir([{"universidad_id": uni_de[s["universidad_id"]], "nombre_sede": s["nombre"], "calle": s["calle"],
                                "numero": s["numero"], "tipo_sede": s["tipo"],
                                "localidad_id": loc_id.get((s["localidad"], s["provincia"]))}
                               for s in sedes if s["universidad_id"] in uni_de], "universidad_id", "nombre_sede")
    subir("sedes", filas_sedes, "universidad_id,nombre_sede")
    sede_nueva = {(s["universidad_id"], s["nombre_sede"]): s["id"] for s in select_all(base.table("sedes").select("id,universidad_id,nombre_sede"))}
    sede_de = {s["id"]: sede_nueva[(uni_de[s["universidad_id"]], s["nombre"])] for s in sedes if s["universidad_id"] in uni_de}

    nombre_carrera = {c["id"]: c for c in carreras}
    propias: dict[tuple, dict[str, Any]] = {}
    for o in ofertas:
        c = nombre_carrera[o["carrera_id"]]
        clave = (uni_de[o["universidad_id"]], c["nombre"])
        propias.setdefault(clave, {"universidad_id": clave[0], "nombre_carrera": c["nombre"], "nivel": c["nivel"],
                                   "titulo_otorgado": o["titulo_otorgado"],
                                   "duracion_anios": float(o["duracion_anios"]) if o["duracion_anios"] is not None else None})
    subir("carreras", list(propias.values()), "universidad_id,nombre_carrera")
    car_nueva = {(c["universidad_id"], c["nombre_carrera"]): c["id"] for c in select_all(base.table("carreras").select("id,universidad_id,nombre_carrera"))}

    existentes = {(o["carrera_id"], o["sede_id"], o["url_oficial"]) for o in select_all(base.table("ofertas_academicas").select("carrera_id,sede_id,url_oficial"))}
    nuevas = []
    for o in ofertas:
        if not o["sede_id"] or o["sede_id"] not in sede_de:
            continue
        carrera_id = car_nueva[(uni_de[o["universidad_id"]], nombre_carrera[o["carrera_id"]]["nombre"])]
        clave = (carrera_id, sede_de[o["sede_id"]], o["url_oficial"])
        if clave in existentes:
            continue
        existentes.add(clave)
        nuevas.append({"carrera_id": carrera_id, "sede_id": sede_de[o["sede_id"]], "modalidad": o["modalidad"],
                       "url_oficial": o["url_oficial"], "activa": True})
    for lote in por_lotes(nuevas):
        base.table("ofertas_academicas").insert(lote).execute()
    print(f"sembradas: {len(universidades)} universidades, {len(filas_sedes)} sedes, {len(propias)} carreras, {len(nuevas)} ofertas")


if __name__ == "__main__":
    main()
