#!/usr/bin/env python3
"""Lleva a la app los planes de estudio de Chile, Perú, Bolivia y Uruguay.

Lee por stdin el CSV que sale de `paises_materias` (base del scraper) y emite por
stdout un SQL idempotente: agrega planes a ofertas que ya existen y no tienen uno
vigente; nunca borra ni pisa un plan que ya está. Va después de
`importar_paises.py`, que es el que crea universidades, carreras y ofertas.

    python3 importar_planes_paises.py < planes.csv > planes.sql
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f planes.sql

Columnas del CSV, con encabezado: pais (CL/PE/BO/UY), universidad, programa, nivel
(el del scraper), anio, periodo, materia, fuente_url y, si el plan no es el de toda
la carrera, modalidad (presencial/distancia/semipresencial) y sede (la localidad).

* La universidad y la carrera se buscan como las nombra `importar_paises.py`
  (misma escritura, misma clave): lo que no se encuentra se informa por stderr y
  no se carga.
* Dos programas del scraper que en la app son la misma carrera (USACH tiene la de
  5,5 años y la de 6): va el plan del que tiene más materias, no la mezcla.
* Un plan con modalidad o sede va sólo a las ofertas de esa modalidad o localidad, y
  ahí le gana al general. Dos alcances que empatan en una oferta: no va ninguno.
* Un plan con menos de MINIMO materias, o al que le falta un año en el medio, está a
  medio leer: no se carga.
* Una materia que se repite en dos semestres (o que el plan nombra igual dos
  veces) cuenta una vez, en el primer año en que aparece.
"""

from __future__ import annotations

import csv
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from importar_paises import MISMA_CARRERA, NIVEL, Escritura, sin_tildes, sql  # noqa: E402
from nombre_carrera import clave  # noqa: E402

ANIO_PLAN = 2026
NOMBRE_PLAN = "Plan relevado del sitio oficial"
MINIMO = 5
PAIS_NOMBRE = {"CL": "Chile", "PE": "Perú", "BO": "Bolivia", "UY": "Uruguay"}


def psql(consulta: str) -> list[list[str]]:
    """Con PGHOST puesto (el servidor de carga) la dirección no viaja en la lista de procesos."""
    destino = [] if os.environ.get("PGHOST") else [os.environ["DATABASE_URL"]]
    salida = subprocess.run(["psql", *destino, "-X", "-q", "-A", "-t", "-F", "\t", "-c", consulta],
                            check=True, capture_output=True, text=True).stdout
    return [linea.split("\t") for linea in salida.splitlines() if linea]


def incompleto(plan: dict[str, tuple[int | None, str]]) -> bool:
    anios = {a for a, _ in plan.values() if a is not None}
    return len(plan) < MINIMO or bool(anios and anios != set(range(1, max(anios) + 1)))


def elegir(filas: list[dict], esc, unis: dict, carreras: dict) -> tuple[dict, dict[str, int]]:
    """({(slug, carrera, modalidad, sede): {materia: (año, fuente)}}, {motivo: programas que quedan afuera})."""
    programas: dict[tuple, dict[str, tuple[int | None, str]]] = {}
    afuera: dict[str, set] = {}
    for f in filas:
        pais, nivel = f["pais"], NIVEL.get(f["nivel"])
        programa = MISMA_CARRERA.get(sin_tildes(f["programa"].lower().strip()), f["programa"])
        origen = (pais, f["universidad"], f["programa"], f["nivel"])
        nombre_u = esc.nombre(f["universidad"])
        slug_u = unis.get((pais, nombre_u)) or unis.get((pais, f"{nombre_u} ({PAIS_NOMBRE[pais]})"))
        carrera = carreras.get(clave(esc.nombre(programa)))
        if not slug_u:
            afuera.setdefault("la universidad no está en la app", set()).add(origen)
            continue
        if not carrera:
            afuera.setdefault("la carrera no está en la app", set()).add(origen)
            continue
        if carrera[1] != nivel:
            afuera.setdefault("la carrera está con otro nivel", set()).add(origen)
            continue
        materia = " ".join(f["materia"].split())
        letras = [c for c in materia if c.isalpha()]
        if letras and all(c.isupper() for c in letras):
            materia = esc.nombre(materia)
        materia = materia[:1].upper() + materia[1:]
        anio = int(f["anio"]) if re.fullmatch(r"[1-9]|10", f["anio"] or "") else None
        alcance = ((f.get("modalidad") or "").strip(), (f.get("sede") or "").strip())
        plan = programas.setdefault((slug_u, carrera[0], *alcance, (*origen, *alcance)), {})
        repetida = next((m for m in plan if sin_tildes(m.lower()) == sin_tildes(materia.lower())), None)
        if repetida is None:
            plan[materia] = (anio, f["fuente_url"])
        elif anio is not None and (plan[repetida][0] is None or anio < plan[repetida][0]):
            plan[repetida] = (anio, f["fuente_url"])
    elegidos: dict[tuple, dict] = {}
    for (*destino, origen), plan in programas.items():
        if incompleto(plan):
            afuera.setdefault("el plan parece a medio leer", set()).add(origen)
        elif len(plan) > len(elegidos.get(tuple(destino), {})):
            elegidos[tuple(destino)] = plan
    return elegidos, {motivo: len(p) for motivo, p in afuera.items()}


def generar(planes: dict) -> str:
    filas = [f"({sql(s)}, {sql(c)}, {sql(mo) if mo else "''"}, {sql(se) if se else "''"}, {sql(m)}, {sql(a)}, {sql(u)})"
             for (s, c, mo, se), plan in planes.items() for m, (a, u) in plan.items()]
    w = ["begin;",
         "create temp table t_plan (uni text, carrera text, modalidad text not null, sede text not null, materia text, anio smallint, fuente text) on commit drop;"]
    for i in range(0, len(filas), 2000):
        w.append("insert into t_plan values " + ",\n".join(filas[i:i + 2000]) + ";")
    w.append("analyze t_plan;")
    # Sólo ofertas sin plan vigente: al plan que cargó la universidad, o a uno ya importado, no se le agrega nada.
    w.append("""create temp table t_oferta on commit drop as
with x as (select o.id as oferta_id, u.id as universidad_id, t.uni, t.carrera, t.modalidad, t.sede,
  rank() over (partition by o.id order by (t.modalidad <> '')::int + (t.sede <> '')::int desc) as orden
from (select distinct uni, carrera, modalidad, sede from t_plan) t
join universidades u on u.slug = t.uni and u.pais <> 'AR'
join carreras c on c.nombre = t.carrera
join ofertas o on o.carrera_id = c.id and o.universidad_id = u.id
left join sedes s on s.id = o.sede_id
left join localidades l on l.id = s.localidad_id
where not exists (select 1 from planes_estudio p where p.oferta_id = o.id and p.vigente)
  and (t.modalidad = '' or t.modalidad = o.modalidad)
  and (t.sede = '' or nombre_comparable(t.sede) = nombre_comparable(l.nombre)))
select oferta_id, universidad_id, uni, carrera, modalidad, sede from x where orden = 1
  and not exists (select 1 from x y where y.oferta_id = x.oferta_id and y.orden = 1
                  and (y.modalidad, y.sede) <> (x.modalidad, x.sede));""")
    w.append("""insert into materias (universidad_id, nombre)
select distinct on (u.id, nombre_comparable(t.materia)) u.id, t.materia
from t_plan t join universidades u on u.slug = t.uni
where exists (select 1 from t_oferta x where (x.uni, x.carrera, x.modalidad, x.sede) = (t.uni, t.carrera, t.modalidad, t.sede))
  and not exists (select 1 from materias m where m.universidad_id = u.id
                  and nombre_comparable(m.nombre) = nombre_comparable(t.materia))
order by u.id, nombre_comparable(t.materia), t.materia;""")
    w.append(f"""create temp table t_nuevo on commit drop as
with n as (insert into planes_estudio (oferta_id, anio_vigencia, nombre, vigente)
  select oferta_id, {ANIO_PLAN}, {sql(NOMBRE_PLAN)}, true from t_oferta
  on conflict (oferta_id, anio_vigencia) do nothing returning id, oferta_id)
select n.id as plan_id, x.* from n join t_oferta x on x.oferta_id = n.oferta_id;""")
    w.append("""insert into planes_materias (plan_id, materia_id, anio, verificacion, verificacion_fuente, verificada_el)
select distinct on (n.plan_id, m.id) n.plan_id, m.id, t.anio, 'verificado', t.fuente, current_date
from t_nuevo n join t_plan t on (t.uni, t.carrera, t.modalidad, t.sede) = (n.uni, n.carrera, n.modalidad, n.sede)
join materias m on m.universidad_id = n.universidad_id and nombre_comparable(m.nombre) = nombre_comparable(t.materia)
order by n.plan_id, m.id, t.anio nulls last;""")
    w.append("select 'planes nuevos: ' || count(distinct plan_id) || '; materias: ' || count(*) "
             "from planes_materias where plan_id in (select plan_id from t_nuevo);")
    w.append("commit;")
    return "\n".join(w) + "\n"


def main() -> None:
    filas = list(csv.DictReader(sys.stdin))
    esc = Escritura([n for (n,) in psql(
        "select nombre from carreras union all select nombre_oficial from universidades "
        "union all select nombre from localidades union all select nombre from provincias")])
    unis = {(p, n): s for n, s, p in psql("select nombre_oficial, slug, pais from universidades where pais <> 'AR'")}
    carreras = {clave(n): (n, nv) for n, nv in psql("select nombre, nivel from carreras")}
    planes, afuera = elegir(filas, esc, unis, carreras)
    print(f"-- carreras con plan: {len(planes)}; materias: {sum(map(len, planes.values()))}", file=sys.stderr)
    for motivo, n in afuera.items():
        print(f"-- afuera, {motivo}: {n} programas", file=sys.stderr)
    sys.stdout.write(generar(planes))


if __name__ == "__main__":
    main()
