"""Writes the SQL that loads the normalized country files into `paises_instituciones` and `paises_programas` of the scraper
database. Idempotent: running it again updates what changed and adds what is new; it never deletes."""
import csv
from pathlib import Path

FUENTES = {
    "PER": ("data/paises/peru/programas.csv",
            "https://www.datosabiertos.gob.pe/dataset/sunedu-programas-acad%C3%A9micos-noviembre-2026"),
    "CHL": ("data/paises/chile/programas.csv", "https://www.mifuturo.cl/bases-de-datos-de-oferta-academica/"),
    "BOL": ("data/paises/bolivia/programas.csv", "https://www.minedu.gob.bo/files/publicaciones/vesfp/dgesu/GUIA-UNIVERSIDADES-2016.pdf"),
    "URY": ("data/paises/uruguay/programas.csv", "https://www.gub.uy/ministerio-educacion-cultura/politicas-y-gestion/programas/educacion-superior"),
    "PRY": ("data/paises/paraguay/programas.csv", "https://cones.gov.py/registro-nacional-de-ofertas-academicas/"),
}
# More files for a country; a row's own fuente_url (and fuente_institucion), when it has one, wins over the file's.
OTRAS_FUENTES = {
    "URY": [("data/paises/uruguay/programas_publicas.csv", "https://udelar.edu.uy/carreras")],
}
COLUMNAS_PROGRAMA = ("pais", "codigo_institucion", "programa", "nivel", "titulo", "grado_academico", "duracion_anios",
                     "modalidad", "area", "acreditada", "sedes", "fuente_url")


def _csv(filas: list[list]) -> str:
    import io
    salida = io.StringIO()
    csv.writer(salida, lineterminator="\n").writerows(filas)
    return salida.getvalue()


def sql(raiz: str = ".", solo: str | None = None) -> str:
    """solo: one country, to load it without rewriting the others."""
    instituciones: dict[tuple, list] = {}
    programas: dict[tuple, list] = {}
    pares = [(pais, ruta, url) for pais, (ruta, url) in FUENTES.items() if solo in (None, pais)]
    pares += [(pais, ruta, url) for pais, lista in OTRAS_FUENTES.items() if solo in (None, pais) for ruta, url in lista]
    for pais, ruta, url_archivo in pares:
        with open(Path(raiz) / ruta, encoding="utf-8") as fh:
            for f in csv.DictReader(fh):
                url = f.get("fuente_url") or url_archivo
                codigo = f["codigo_universidad"]
                instituciones.setdefault((pais, codigo), [pais, codigo, f["universidad"], f.get("tipo_institucion", ""),
                                                          f.get("gestion", ""), f.get("fuente_institucion") or url_archivo])
                clave = (pais, codigo, f["programa"], f["nivel"], f.get("titulo", ""))
                programas[clave] = [pais, codigo, f["programa"], f["nivel"], f.get("titulo", ""),
                                    f.get("grado_academico", ""), f.get("duracion_anios", ""), f.get("modalidad", ""),
                                    f.get("area", ""), f.get("acreditada", ""), f.get("sedes", ""), f.get("observaciones", ""), url]
    partes = ["begin;",
              "create temp table i_stg (pais text, codigo text, nombre text, tipo_institucion text, gestion text, fuente_url text) on commit drop;",
              "create temp table p_stg (pais text, codigo_institucion text, programa text, nivel text, titulo text, "
              "grado_academico text, duracion_anios text, modalidad text, area text, acreditada text, sedes text, observaciones text, fuente_url text) on commit drop;",
              "copy i_stg from stdin with (format csv);", _csv(list(instituciones.values())) + "\\.",
              "copy p_stg from stdin with (format csv);", _csv(list(programas.values())) + "\\.",
              "insert into paises_instituciones (pais, codigo, nombre, tipo_institucion, gestion, fuente_url) "
              "select pais, codigo, nombre, nullif(tipo_institucion, ''), nullif(gestion, ''), fuente_url from i_stg "
              "on conflict (pais, codigo) do update set nombre = excluded.nombre, tipo_institucion = excluded.tipo_institucion, "
              "gestion = excluded.gestion, fuente_url = excluded.fuente_url;",
              "insert into paises_programas (pais, codigo_institucion, programa, nivel, titulo, grado_academico, duracion_anios, "
              "modalidad, area, acreditada, sedes, observaciones, fuente_url) "
              "select pais, codigo_institucion, programa, nivel, coalesce(titulo, ''), nullif(grado_academico, ''), nullif(duracion_anios, '')::numeric, "
              "nullif(modalidad, ''), nullif(area, ''), nullif(acreditada, ''), nullif(sedes, ''), nullif(observaciones, ''), fuente_url from p_stg "
              "on conflict (pais, codigo_institucion, programa, nivel, titulo) do update set "
              "grado_academico = excluded.grado_academico, duracion_anios = excluded.duracion_anios, modalidad = excluded.modalidad, "
              "area = excluded.area, acreditada = excluded.acreditada, sedes = excluded.sedes, observaciones = excluded.observaciones, fuente_url = excluded.fuente_url, "
              "updated_at = now();",
              "commit;"]
    return "\n".join(partes) + "\n"
