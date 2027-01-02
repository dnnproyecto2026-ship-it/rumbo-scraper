"""The plans of the tertiary institutes, from their province's curricular
designs.

An institute of teacher training does not publish its plan: the province
does. Its curricular design for a career (the Province of Buenos Aires'
"Diseño Curricular Profesorado de Educación Secundaria en Matemática") is
the plan every institute of the province that gives the career follows, by
resolution. So one design is the plan of each of them: the career of that
name at every institute of the province's registry
(``relevamiento/terciarios.json``) that has no plan yet and whose site is on
the design's domain (abc.gob.ar; infd.edu.ar, where the INFoD hosts the
institutes' sites and they publish their province's designs).

A design is read by its own reader (``planes_sitios.plan_diseno_pba``: the
"Estructura curricular" table, a row per unit and year) and taken only when
it reads as the whole plan. The design's address is kept as each plan's
source (``data/<institute>_planes.json``), where the verifier checks each
unit against it.

    python -m rumbo_scraper.database.planes_disenos [--apply]
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import re
import subprocess
import time
from collections import Counter
from typing import Any

from rumbo_scraper.database.planes_documentos import (CACHE, _FUERA_DEL_PLAN, _parece_el_plan_entero,
                                                      guardar_las_fuentes)
from rumbo_scraper.database.terciarios import REGISTRO
from rumbo_scraper.parsers import disenos_caba_artes, disenos_chaco, disenos_la_rioja, disenos_ronda5, disenos_santa_fe, disenos_sur, disenos_caba_cba, disenos_centro, disenos_litoral, disenos_noa, disenos_pba, planes_sitios
from rumbo_scraper.verificacion import es_oficial


def con_titulo(lector: Any, titulo: str | None = None, anios: int | None = None) -> Any:
    """The same reader for one registration whose design is titled otherwise than the career is named in the data (or
    that runs a different number of years): the title and the years of the design, not a name shared with other careers."""
    def envuelto(*argumentos: Any) -> Any:
        return lector(*argumentos)

    for atributo in ("ruta", "lento", "cajas"):
        if hasattr(lector, atributo):
            setattr(envuelto, atributo, getattr(lector, atributo))
    envuelto.__name__ = getattr(lector, "__name__", "lector")
    envuelto.titulo, envuelto.anios = titulo, anios
    return envuelto


_PBA = "https://abc.gob.ar/secretarias/sites/default/files/"
_SECUNDARIA = "Profesorado de Educación Secundaria en "
# The tecnicaturas whose design runs four years (the rest of them, three at most).
_ANIOS_DE_TECNICATURA = {"Tecnicatura Superior en Psicopedagogía": 4, "Tecnicatura Superior en Trabajo Social": 4}
_INICIAL_Y_PRIMARIA = _PBA + ("2021-05/Dise%C3%B1o%20Curricular%20Profesorado%20de%20Educaci%C3%B3n%20Inicial"
                              "%20y%20primaria.pdf")
_FISICA = _PBA + "2021-05/Dise%C3%B1o%20Curricular%20Profesorado%20de%20Educaci%C3%B3n%20F%C3%ADsica.pdf"
_ESPECIAL = _PBA + "2021-05/Dise%C3%B1o%20Curricular%20Profesorado%20de%20Educaci%C3%B3n%20Especial.pdf"
_INGLES = _PBA + ("2021-05/Dise%C3%B1o%20Curricular%20Profesorado%20de%20Educaci%C3%B3n%20Secundaria%20en"
                  "%20Ingl%C3%A9s.pdf")
_TECNICA = "Profesorado de Educación Secundaria Técnico Profesional en "
_TECNICA_MIN = "Profesorado de Educación Secundaria técnico profesional en "
_DC_TECNICA = "2023-02/Dise%C3%B1o%20Curricular%20"
_SALTA = "https://dges-sal.infd.edu.ar/sitio/wp-content/uploads/2018/07/"
_CBA = "https://dges-cba.infd.edu.ar/sitio/curriculares/upload/"
_CBA_WP = "https://dges-cba.infd.edu.ar/sitio/wp-content/uploads/"
# Especial: the first two years are common, then each orientation's own.
_ESPECIAL_COMUN = r"^CONTENIDOS DEL DISEÑO CURRICULAR DEL PROFESORADO DE EDUCACIÓN$"


def _especial(orientacion: str) -> Any:
    return functools.partial(planes_sitios.plan_marco_orientador, (_ESPECIAL_COMUN, r"^CONTENIDOS " + orientacion))

# The designs in force (the Dirección de Formación Docente Inicial's page
# "Diseño y desarrollo curricular"), by the career's name as the province's
# school map gives it.
DISENOS: dict[str, dict[str, tuple[str, Any]]] = {
    "Buenos Aires": {
        "Tecnicatura Superior en Higiene, Seguridad y Ambiente Laboral": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Higiene%20Segur%20y%20Ambiente%20Laboral%20-%20Res.%206183_25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Mecatrónica": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Mecatr%C3%B3nica%20-%20Res.%202728-22%20Res.%206334-25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Diseño y Producción de Indumentaria": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Dise%C3%B1o%20y%20Produccion%20Indumentaria%20-%20Res.%206191_25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Alimentos": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Alimentos%20-%20Res.%205563-23%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Marketing": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Marketing%20-%20Res.%206184_25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Industria Textil e Indumentaria": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Industria%20Textil%20e%20Indumentaria%20-%20Res.%206190_25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Régimen Aduanero y Negocios Internacionales": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Regimen%20Aduanero%20y%20Neg.%20Internac.%20-%20Res.%205309-24%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Diseño y Desarrollo de Productos Mecánicos": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Dise%C3%B1o%20y%20Desarrollo%20de%20Prod.%20Mecanicos%20-%20Res.%202727-22%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Redes Informáticas": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Redes%20Informaticas%20-%20Res.%204223_23%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tabla_numerada),
        "Tecnicatura Superior en Acompañamiento Terapéutico": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Acompa%C3%B1amiento%20Terap%C3%A9utico%20-%20Res.%201221_15%20y%20Anexos.pdf",
            planes_sitios.plan_modulos_ocr),
        "Profesorado de Educación Secundaria en Inglés": (
            "https://isfd18-bue.infd.edu.ar/sitio/wp-content/uploads/2020/03/Dise\u00f1o-Curricular-Prof-de-Ingles.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Tecnicatura Superior en Servicios Gastronómicos": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Servicios%20Gastron%C3%B3micos%20-%20Res.%206176-25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_numerado),
        "Tecnicatura Superior en Gestión de Energías Renovables": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Gesti%C3%B3n%20de%20energias%20Renovables%20Res.%202729_22%20y%206185_25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_numerado),
        "Tecnicatura Superior en Gastronomía": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Gastronomia%20-%20Res.%206193_25%20y%20Anexos.pdf",
            planes_sitios.plan_pba_numerado),
        "Tecnicatura Superior en Minería": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Mineria%20-%20Res.%203834-22%20y%20Anexos.pdf",
            planes_sitios.plan_pba_numerado),
        "Tecnicatura Superior en Administración Agropecuaria": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Administracion%20Agropecuaria%20-%20Res.%205032-19%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Hotelería": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Hoteler%C3%ADa%20Res%202685-20%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Administración con Orientación en Marketing": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Adm.%20con%20Orientacion%20en%20Marketing%20-%20Res.%205834_03%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Administración Pública": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Administracion%20Publica%20-%20Res.%20457-23%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Comunicación Multimedial": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Comunicaci%C3%B3n%20Multimedial%20-%20Res.%206179_03%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Producción Agrícola Ganadera": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Producci%C3%B3n%20Agr%C3%ADcola%20Ganadera%20-%20Res.%204343-19%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Bibliotecología": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Bibliotecologia%20-%20Res.%205497-23%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Emergencias de Salud": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Emergencias%20de%20Salud%20-%20Res.%2042-17%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Hemoterapia": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Hemoterapia%20-%20Res.%201789_09%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Publicidad": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Publicidad%20-%20Res%203805_06%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Gestoría": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Gestor%C3%ADa%20-%20Res.%204103_03%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Gestión Cultural": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Gesti%C3%B3n%20Cultural%20-%20Res.%20686_07%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Salud con Especialidad en Cardiología": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Salud%20con%20Especialidad%20en%20Cardiolog%C3%ADa%20-%20Res.%201687-06%20Res%204274-08%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Esterilización": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Esterilizaci%C3%B3n%20-%20Res.%20530_09%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Farmacia Hospitalaria": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Farmacia%20Hospitalaria%20-%20Res.%205621-19%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Construcciones Navales": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Construcciones%20Navales%20-%20Res.%20678_07%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Comercio Internacional": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Comercio%20Internacional.%20Res.%205310-24%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Industrias Agroalimentarias": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Industrias%20Agroalimentarias%20-%20Res.%203373_06%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Paisajismo": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Paisajismo%20-%20Res.%203808_06%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Administración con Orientación en Cooperativas y Mutuales": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Adm.%20%20con%20Orient.%20Cooperativas%20y%20mutuales%20-%20Res.%204033_05%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Bibliotecología en Instituciones Educativas": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Bibliotecolog%C3%ADa%20de%20Instituciones%20Educativas%20-%20Res.%205498-23%20y%20Res.%204021-24%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Locución": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Locuci%C3%B3n%20-%20Res.%202368_07%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Administración con Orientación en Comercio Exterior": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Adm.%20con%20Orientacion%20en%20Comercio%20Exterior%20-%20Res.%205836_03%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Promoción y Desarrollo de Emprendimientos Agropecuarios": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Promoci%C3%B3n%20y%20Desarrollo%20de%20Emprendimientos%20Agropecuarios-%20Res.%203365_06%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Análisis, Desarrollo y Programación de Aplicaciones": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20An%C3%A1lisis%2C%20Desarrollo%20y%20Programaci%C3%B3n%20de%20Aplicaciones%20-%20Res.%206175-03%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Recursos Humanos": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Recursos%20Humanos%20-%20Res.%205311-24%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        "Tecnicatura Superior en Paleontología": (
            "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Paleontolog%C3%ADa%20-%20Res.%202785-20%20y%20Anexos.pdf",
            planes_sitios.plan_pba_tecnicatura),
        _SECUNDARIA + "Matemática": (_PBA + "2026-08/Matem%C3%A1tica.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Lengua y Literatura": (_PBA + "2026-08/Lengua%20y%20literatura.pdf",
                                              planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Biología": (_PBA + "2024-03/Biolog%C3%ADa.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Economía": (_PBA + "2024-03/Economia.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Geografía": (_PBA + "2024-03/Geograf%C3%ADa.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Química": (_PBA + "2024-03/Qu%C3%ADmica_0.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Física": (_PBA + "2024-03/F%C3%ADsica.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Filosofía": (_PBA + "2024-03/FILOSOF%C3%8DA.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Ciencia Política": (_PBA + "2024-03/C.%20Politica.pdf", planes_sitios.plan_diseno_pba),
        _SECUNDARIA + "Historia": (_PBA + "2024-03/Historia_0.pdf", planes_sitios.plan_diseno_pba),
        "Tecnicatura Superior en Enfermería": (
            "https://isfdyt89-bue.infd.edu.ar/sitio/carreras-2018/upload/546-16_Enfermeria.pdf",
            planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Higiene y Seguridad en el Trabajo": (
            _PBA + "2021-06/TS%20en%20Higiene%20y%20Seguridad%20en%20el%20trabajo%20-%20Res.%20320_13.pdf",
            planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Administración de Pymes": (
            _PBA + "2026-06/DC%20Tecnicatura%20Superior%20en%20Administracion%20de%20Pymes%20-%20Res.%20458-23%20y%20Res.%204020-24%20y%20Anexos.pdf",
            planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Administración de Recursos Humanos": (
            _PBA + "2025-04/TS%20Recursos%20Humanos%205311-24.pdf", planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Radiología": (
            _PBA + "2026-06/DC%20Tecnicatura%20Superior%20en%20Radiologia%20-%20Res.%205308-24%20y%20Res.%201369-25%20y%20Anexos.pdf",
            functools.partial(planes_sitios.plan_carga_horaria, solo_numeradas=True)),
        "Tecnicatura Superior en Turismo": (
            _PBA + "2023-08/TS%20en%20Turismo%20Res.%202686-20%20y%20Anexo.pdf", planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Guía de Turismo": (
            _PBA + "2026-06/DC%20Tecnicatura%20Superior%20en%20Gu%C3%ADa%20de%20Turismo%20-%20Res%202684-20%20y%20Anexos.pdf",
            planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Biotecnología": (
            _PBA + "2026-06/DC%20Tecnicatura%20Superior%20en%20Biotecnologia%20-%20Res.%204284-23%20y%20Res.%203538-25%20y%20Anexos.pdf",
            functools.partial(planes_sitios.plan_carga_horaria, solo_numeradas=True)),
        "Tecnicatura Superior en Logística": (
            _PBA + "2026-06/DC%20Tecnicatura%20Superior%20en%20Log%C3%ADstica%20-%20Res.%205312-24%20y%20Anexos.pdf",
            functools.partial(planes_sitios.plan_carga_horaria, solo_numeradas=True)),
        "Tecnicatura Superior en Laboratorio de Análisis Clínicos": (
            "https://isfdyt43-bue.infd.edu.ar/sitio/wp-content/uploads/2019/12/Analisis-cl%C3%ADnicos-205-18-Anexo.pdf",
            planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Tiempo Libre y Recreación": (
            "https://isfd72-bue.infd.edu.ar/sitio/wp-content/uploads/2025/04/Tecnicatura-en-Tiempo-Libre-y-Recreacion.pdf",
            planes_sitios.plan_carga_horaria),
        "Tecnicatura Superior en Psicopedagogía": (
            _PBA + "2026-06/DC%20Tecnicatura%20Superior%20en%20Psicopedagog%C3%ADa%20-%20Res.%202460_11%20y%20Anexos.pdf",
            planes_sitios.plan_carga_horaria_con_tildes),
        "Tecnicatura Superior en Trabajo Social": (
            _PBA + "2026-06/DC%20Tecnicatura%20Superior%20en%20Trabajo%20Social%20-%20Res.%201666_06%20y%20Anexos.pdf",
            planes_sitios.plan_carga_horaria_con_tildes),
        "Profesorado de Educación Inicial": (_INICIAL_Y_PRIMARIA,
                                             functools.partial(planes_sitios.plan_indice_pba, "Educación Inicial")),
        "Profesorado de Educación Primaria": (_INICIAL_Y_PRIMARIA,
                                              functools.partial(planes_sitios.plan_indice_pba, "Educación Primaria")),
        "Profesorado de Educación Física": (_FISICA, functools.partial(
            planes_sitios.plan_marco_orientador, (r"^3/ CONTENIDOS DEL PROFESORADO DE EDUCACIÓN FÍSICA",))),
        "Profesorado de Inglés": (_INGLES, planes_sitios.plan_formato_ubicacion),
        _TECNICA + "Electromecánica": (_PBA + "2026-07/Prof.%20Sec%20Tec.%20Prof.%20Electromecanica.pdf",
                                       planes_sitios.plan_formato_ubicacion),
        _TECNICA + "Construcciones": (_PBA + "2026-07/Prof.%20Sec%20Tec.%20Prof.%20Construcciones.pdf",
                                      planes_sitios.plan_formato_ubicacion),
        _TECNICA + "Electrónica": (_PBA + "2026-07/Prof.%20Sec%20Tec.%20Prof.%20Electronica.pdf",
                                   planes_sitios.plan_formato_ubicacion),
        _TECNICA_MIN + "Industrias de Procesos y Alimentos": (
            _PBA + _DC_TECNICA + "PROFESORADO%20DE%20EDUCACI%C3%93N%20SECUNDARIA%20T%C3%89CNICO%20PROFESIONAL"
                                 "%20EN%20INDUSTRIAS%20DE%20PROCESOS%20Y%20DE%20ALIMENTOS.pdf",
            planes_sitios.plan_formato_ubicacion),
        _TECNICA_MIN + "Producción Agropecuaria": (
            _PBA + _DC_TECNICA + "PROFESORADO%20DE%20EDUCACI%C3%93N%20SECUNDARIA%20T%C3%89CNICO%20PROFESIONAL"
                                 "%20EN%20PRODUCCI%C3%93N%20AGROPECUARIA.pdf",
            planes_sitios.plan_formato_ubicacion),
        _TECNICA_MIN + "Automotores": (
            _PBA + _DC_TECNICA + "Profesorado%20de%20Educaci%C3%B3n%20Secundaria%20T%C3%A9cnico%20Profesional"
                                 "%20en%20Automotores.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Especial Orientación en Discapacidad Intelectual": (
            _ESPECIAL, _especial("DISCAPACIDAD INTELECTUAL")),
        "Profesorado de Educación Especial Orientación en Discapacidad Neuromotora": (
            _ESPECIAL, _especial("DISCAPACIDAD NEUROMOTORA")),
        "Profesorado de Educación Especial Orientación en Ciegos y Disminuidos Visuales": (
            _ESPECIAL, _especial("CIEGOS Y DISMINUIDOS VISUALES")),
        "Profesorado de Educación Especial Orientación en Sordos e Hipoacúsicos": (
            _ESPECIAL, _especial("SORDOS E HIPOACÚSICOS")),
    },
    # Santa Fe's designs (Res. 528/09 and 529/09), as its Escuela Normal
    # Superior N° 35 publishes them on its INFoD site.
    "Santa Fe": {
        "Profesorado de Artes Visuales": (
            "https://isfda-sfe.infd.edu.ar/sitio/profesorado-de-artes-visuales/",
            disenos_santa_fe.plan_sfe_artes_visuales),
        "Profesorado de Lengua y Literatura": (
            "https://isp15-sfe.infd.edu.ar/sitio/wp-content/uploads/2024/09/Profesorado-en-Lengua-y-Literatura.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Inglés": (
            "https://isp4-sfe.infd.edu.ar/sitio/wp-content/uploads/2022/02/DISENO-CURRICULAR-INGLES_ANEXO-XIV-DECRETO-N\u00b0-696-01.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Educación Tecnológica": (
            "https://ens46-sfe.infd.edu.ar/sitio/wp-content/uploads/2018/10/Res_2719-14_Anexo_DISE\u00d1O_CURRICULAR_PROFESORADO_DE__EDUCACI\u00d3N_TECNOL\u00d3GICA.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Matemática": (
            "https://isp22-sfe.infd.edu.ar/sitio/wp-content/uploads/2020/03/Dise\u00f1o-Matematica-2016_RM_2090-_15_ANEXO_VII_Matematica-1-1.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Biología": (
            "https://isp4lt-sfe.infd.edu.ar/sitio/wp-content/uploads/2022/03/Estructura-curricular-2090-Biologia.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Historia": (
            "https://isp22-sfe.infd.edu.ar/sitio/wp-content/uploads/2020/03/Dise\u00f1o-Historia-Disen_o_Curricular_Profesorado_de_Historia.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Ciencias de la Administración": (
            "https://isp6-sfe.infd.edu.ar/sitio/wp-content/uploads/2020/12/ANEXO-III-Ciencias-de-la-Administraci\u00f3n.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Economía": (
            "https://isp6-sfe.infd.edu.ar/sitio/wp-content/uploads/sitio/RM_2090-_15_ANEXO_IV_Economia_RECIBIDO_30_DE_nOVIEM_2015.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Geografía": (
            "https://isp2-sfe.infd.edu.ar/sitio/wp-content/uploads/sitio/2016_RM_2090-15_ANEXO_VI_Geografia.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Física": (
            "https://isp2-sfe.infd.edu.ar/sitio/wp-content/uploads/2025/04/DISENO-CURRICULAR-FISICA-2015.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Educación Primaria": (
            "https://ens35-sfe.infd.edu.ar/sitio/wp-content/uploads/2026/03/Diseno-curricular-Prof.-Ed.-Primaria-528-09.pdf",
            planes_sitios.plan_listas_sfe),
        "Profesorado de Educación Inicial": (
            "https://ens35-sfe.infd.edu.ar/sitio/wp-content/uploads/2026/03/Diseno-curricular-Prof.-Ed.-Inicial-529-09.pdf",
            planes_sitios.plan_listas_sfe),
    },
    # Salta's (Res. 537 and 538 of 2009), as its Dirección General de
    # Educación Superior publishes them on its INFoD site.
    "Salta": {
        "Profesorado de Educación Secundaria en Lengua y Literatura": (
            "https://ies6043-sal.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._3126_Prof_de_Educ_Secundaria_en_Lengua_y_Literatura_2014_Anexo.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Inicial": (
            _SALTA + "Disenio_Curricular_Educacion_Inicial__Resolucion_537.pdf", planes_sitios.plan_codigos_salta),
        "Profesorado de Educación Primaria": (
            _SALTA + "Disenio_Curricular_Educacion_Primaria__Resolucion_538.pdf", planes_sitios.plan_codigos_salta),
        "Profesorado de Educación Especial con Orientación en Discapacidad Intelectual": (
            _SALTA + "Disenio_Curricular_Educacion_Especial_con_Disc_Intelectual__Resolucion_539.pdf",
            planes_sitios.plan_codigos_salta),
        "Profesorado de Educación Especial con Orientación en Sordos e Hipoacúsicos": (
            _SALTA + "Disenio_Curricular_Educacion_Especial_con_Or_Sordos_e_Hipoac__Resolucion_540.pdf",
            planes_sitios.plan_codigos_salta),
        "Profesorado de Educación Especial con Orientación en Ciegos y Disminuidos Visuales": (
            _SALTA + "Disenio_Curricular_Educacion_Especial_con_Or_Ciegos_y_Dism_Visual__Resolucion_536.pdf",
            planes_sitios.plan_codigos_salta),
    },
    # Chaco's and Chubut's, as their institutes publish them on their INFoD
    # sites (Chaco: ISP "Juan Mantovani"; Chubut: IES 813 and ISFD 804).
    "Chaco": {
        "Profesorado de Geografía": (
            "https://inspampadelinfierno-cha.infd.edu.ar/sitio/wp-content/uploads/2026/05/Diseno-Curricular-Geografia.pdf",
            planes_sitios.plan_indice_por_anio),
        "Profesorado de Historia": (
            "https://ispcelli-cha.infd.edu.ar/sitio/wp-content/uploads/2020/03/DISE\u00d1O-HISTORIA.pdf",
            planes_sitios.plan_indice_por_anio),
        "Profesorado de Matemática": (
            "https://insmachagai-cha.infd.edu.ar/sitio/wp-content/uploads/2020/09/DC-MATEMaTICA.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Inicial": ("https://ispmantovani-cha.infd.edu.ar/sitio/wp-content/uploads/sitio/DISENO_PROF._EDUC_INICIAL..pdf", planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Primaria": ("https://ispmantovani-cha.infd.edu.ar/sitio/wp-content/uploads/sitio/DISEN_O_PRIMARIA2.pdf", planes_sitios.plan_formato_ubicacion),
        # Its Lengua y Literatura (Res. 6565/14), as the IES de Machagai publishes it.
        "Profesorado de Lengua y Literatura": (
            "https://insmachagai-cha.infd.edu.ar/sitio/wp-content/uploads/2020/09/RESOLUCION-06565-14Dis%C3%B1o-Lengua-y-Lit.pdf",
            planes_sitios.plan_indice_por_anio),
    },
    "Chubut": {
        "Profesorado de Química": (
            "https://isfd803-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Profesorado_de_Quimica.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Física": (
            "https://isfd803-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Profesorado_de_Fisica.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Lengua y Literatura": (
            "https://ies813pabloluppi-chu.infd.edu.ar/sitio/wp-content/uploads/2018/11/Expte-6609.13-Dise\u00f1o-Curricular-Profesorado-de-Ed.-Secundaria-en-Lengua-y-Literatura.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Biología": (
            "https://isfd804-chu.infd.edu.ar/sitio/wp-content/uploads/2019/03/Dise\u00f1o_Curricular_Profesorado_de_Ed._Secundaria_en_Biologia.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Música": (
            "https://ies818artistica-chu.infd.edu.ar/sitio/wp-content/uploads/2019/07/Anexo-I-DC-Profesorado-de-M\u00fasica.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Especial": (
            "https://ies813pabloluppi-chu.infd.edu.ar/sitio/wp-content/uploads/2023/04/Diseno-Curricular_Profesorado-Educacion-Especial_DI_Res-315_2014.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Artes Visuales": (
            "https://ies818artistica-chu.infd.edu.ar/sitio/wp-content/uploads/2019/07/Anexo-I-DC-Profesorado-de-Artes-Visuales.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Teatro": (
            "https://isfd805-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Anexo_I_DC_Profesorado_de_Teatro.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Primaria": ("https://ies813pabloluppi-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_de_Educacion_Primaria.pdf", planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Inicial": ("https://isfd804-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Diseno_Curricular_Nivel_Inicial_1.pdf", planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Especial con orientación en Discapacidad Intelectual": ("https://isfd804-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._ME_315.14_Anexo_I_Disen_o_Curricular_Prof.Ed.Especial_Or._Disc.Int..pdf", planes_sitios.plan_formato_ubicacion),
    },
    # Tucumán's, La Rioja's and Neuquén's, as their institutes publish them.
    "Tucumán": {
        "Profesorado de Música": (
            "https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._307_-_Profesorado_de_Musica_con_Orientacion_en_Educacio.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Educación Primaria": ("https://iesfa-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Disenio_Curricular_Prof.Primaria.pdf", planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Inicial": ("https://iesmarchetti-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Educ._Inicial.pdf", planes_sitios.plan_formato_ubicacion),
    },
    "La Rioja": {
        "Profesorado de Biología": (
            "https://ifmoreno-lrj.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_BIOLOGIA_2014_version_definitiva.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Primaria": ("https://ifdcjvgonzalez-lrj.infd.edu.ar/sitio/wp-content/uploads/2019/03/Diseño-Curricular-Educación-Primaria.pdf", planes_sitios.plan_formato_ubicacion),
    },
    # Jujuy's, as the IFDC N° 3 publishes it (its "Estructura curricular").
    "Jujuy": {
        "Profesorado de Educación Primaria": (
            "https://ifdc3-juj.infd.edu.ar/sitio/wp-content/uploads/sitio/Disenio_curricular_E_primaria.pdf",
            planes_sitios.plan_estructura_jujuy),
    },
    # Santiago del Estero's (2015), as its institutes publish them: the
    # ISJEM its Primaria's structure, the ENS Belgrano its Inicial's design.
    "Santiago del Estero": {
        "Profesorado de Biología": (
            "https://ifd9-sgo.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_BIOLOGIA_2017.pdf",
            planes_sitios.plan_tablas_pdf_por_anio),
        "Profesorado de Matemática": (
            "https://ies8-sgo.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_Matematica_2017.pdf",
            planes_sitios.plan_tablas_pdf_por_anio),
        "Profesorado de Física": (
            "https://ies8-sgo.infd.edu.ar/sitio/wp-content/uploads/2020/04/Dise\u00f1o-Fisica-2017-actualizado.pdf",
            planes_sitios.plan_tablas_pdf_por_anio),
        "Profesorado de Educación Primaria": (
            "https://isjem-sgo.infd.edu.ar/sitio/wp-content/uploads/2020/04/"
            "ESTRUCTURA-CURRICULAR-PARA-EL-PROFESORADO-DE-EDUCACI%C3%93N-PRIMARIA.pdf",
            planes_sitios.plan_tablas_pdf_por_anio),
        "Profesorado de Educación Inicial": (
            "https://ensbelgrano-sgo.infd.edu.ar/sitio/wp-content/uploads/sitio/2015-DISEN_O_Educacion_Inicial_v1.pdf",
            planes_sitios.plan_tablas_pdf_por_anio),
    },
    # Corrientes' Primaria, its structure as the ISFD "Ernesto Sábato" publishes it.
    "Corrientes": {
        "Profesorado de Educación Primaria": (
            "https://isfdsabato-crr.infd.edu.ar/sitio/wp-content/uploads/2020/03/"
            "Dise%C3%B1o-Curricular-Jurisdiccional-%E2%80%93-Profesorado-de-primaria.pdf",
            planes_sitios.plan_estructura_con_regimen),
        # Its Inicial (Res. 1487/14), as the ISFD de Curuzú Cuatiá publishes it.
        "Profesorado de Educación Inicial": (
            "https://iscuruzucuatia-crr.infd.edu.ar/sitio/wp-content/uploads/2021/07/Profesorado-de-Educacion-Inicial.pdf",
            planes_sitios.plan_estructura_con_regimen),
    },
    # Mendoza's Primaria (its 2023 update), as the Instituto del Bicentenario
    # publishes it on its INFoD site (mendoza.edu.ar).
    "Mendoza": {
        "Profesorado de Inglés": (
            "https://ens9002-infd.mendoza.edu.ar/sitio/wp-content/uploads/2024/10/ANEXO-Profesorado-de-Ingles-2-1.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
        "Profesorado de Educación Primaria": (
            "https://institutodelbicentenario-infd.mendoza.edu.ar/sitio/wp-content/uploads/2024/09/"
            "Diseno-Curicular-Profesorado-de-Educacion-Primaria-2023.pdf",
            planes_sitios.plan_formato_ubicacion),
        "Profesorado de Educación Inicial": (
            "https://institutodelbicentenario-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/07/"
            "RESOL-2023-6867-GDEMZA-DGE-Profesorado-de-Educacion-Inicial.pdf",
            planes_sitios.plan_mapa_curricular_numerado),
        # Res. DGE 57/26 (Boletín Oficial de Mendoza, 19/01/2026), its Anexo.
        "Tecnicatura Superior en Administración de Empresas": (
            "https://boe.mendoza.gov.ar/default/public/publico/verpdf/7e81ae38cdf0ca340f5cbd1a0c6b3450da221ab459/anexo",
            planes_sitios.plan_campos_y_descriptores),
        # Res. DGE 6286/25, its Anexo, as the IES 9-029 publishes it.
        "Tecnicatura Superior en Enología e Industrias Frutihortícolas": (
            "https://www.ies9029.edu.ar/wp-content/uploads/"
            "2025-RES-06286-Tecnicatura-Superior-en-Enologia-e-Industrias-Frutihorticolas.pdf",
            planes_sitios.plan_descriptores_en_mayusculas),
        # The 2025 update (Res. DGE 2025), as the ENS 9001 publishes it.
        _SECUNDARIA + "Historia": (
            "https://ens9001-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/03/"
            "Profesorado-de-Educacion-Secundaria-en-HISTORIA-PLAN-2025.pdf",
            planes_sitios.plan_denominacion_ubicacion),
        _SECUNDARIA + "Geografía": (
            "https://ens9001-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/03/"
            "Profesorado-de-Educacion-Secundaria-en-GEOGRAFIA-PLAN-2025.pdf",
            planes_sitios.plan_denominacion_ubicacion),
    },
    # Córdoba's (the ones in force), as its Dirección General de Educación
    # Superior publishes them on its INFoD site, linked from its own.
    "Córdoba": {
        "Profesorado de Educación Especial con Orientación en Discapacidad Intelectual": (
            "https://dges-cba.infd.edu.ar/sitio/curriculares/upload/Profesorado_de_Educacion_Especial._2018.pdf",
            disenos_caba_cba.plan_cba_especial_intelectual),
        "Profesorado de Música": (
            "https://dges-cba.infd.edu.ar/sitio/wp-content/uploads/2026/06/Plan_Prof_Musica_134-14.pdf",
            disenos_caba_cba.plan_cba_musica),
        "Profesorado de Artes Visuales": (
            "https://dges-cba.infd.edu.ar/sitio/wp-content/uploads/2026/06/Plan_Prof_de_ArtesVisuales_134-14.pdf",
            disenos_caba_cba.plan_cba_visuales),
        "Tecnicatura Superior en Artes Visuales": (
            "https://dges-cba.infd.edu.ar/sitio/wp-content/uploads/2023/11/RM_645-2023_TecSupArtesVisuales.pdf",
            disenos_caba_cba.plan_cba_artes_visuales_tec),
        "Profesorado de Educación Secundaria en Economía": (
            "https://dges-cba.infd.edu.ar/sitio/wp-content/uploads/2019/03/15-de-diciembre-ECONOM%C3%8DA-1.pdf",
            disenos_caba_cba.plan_cba_economia),
        "Profesorado de Ciencias Sagradas": (
            "https://dges-cba.infd.edu.ar/sitio/wp-content/uploads/2019/03/15-de-diciembre-CIENCIAS-SAGRADAS-1.pdf",
            disenos_caba_cba.plan_cba_sagradas),
        "Profesorado de Educación Especial con Orientación en Sordos e Hipoacúsicos": (
            "https://dges-cba.infd.edu.ar/sitio/wp-content/uploads/2026/06/Plan_Prof_Ed_Especial_orientacion_Sordos_e_Hipoacusicos_274-19.pdf",
            disenos_caba_cba.plan_cba_especial_sordos),
        "Profesorado de Educación Inicial": (_CBA + "Disenio_Curr_Primaria_Inicial_2015.pdf",
                                             functools.partial(planes_sitios.plan_cordoba, "EDUCACIÓN INICIAL")),
        "Profesorado de Educación Primaria": (_CBA + "Disenio_Curr_Primaria_Inicial_2015.pdf",
                                              functools.partial(planes_sitios.plan_cordoba, "EDUCACIÓN PRIMARIA")),
        _SECUNDARIA + "Matemática": (_CBA + "DCurricular_Matem-_2015.pdf",
                                     functools.partial(planes_sitios.plan_cordoba, "MATEMÁTICA")),
        _SECUNDARIA + "Lengua y Literatura": (
            _CBA_WP + "2019/05/24_de_Abril_2019_LENGUA_Y_LITERATURA.pdf",
            functools.partial(planes_sitios.plan_cordoba, "LENGUA Y LITERATURA")),
        _SECUNDARIA + "Biología": (_CBA + "DCurricular_Biol_Fis_Quim_2015.pdf",
                                   functools.partial(planes_sitios.plan_cordoba, "BIOLOGÍA")),
        _SECUNDARIA + "Química": (_CBA + "DCurricular_Biol_Fis_Quim_2015.pdf",
                                  functools.partial(planes_sitios.plan_cordoba, "QUÍMICA")),
        _SECUNDARIA + "Física": (_CBA + "DCurricular_Biol_Fis_Quim_2015.pdf",
                                 functools.partial(planes_sitios.plan_cordoba, "FÍSICA")),
        _SECUNDARIA + "Historia": (_CBA + "2018-PROFESORADO_DE_EDUCACION_SECUNDARIA_EN__HISTORIA.pdf",
                                   functools.partial(planes_sitios.plan_cordoba, "HISTORIA")),
        _SECUNDARIA + "Geografía": (_CBA + "2018-PROFESORADO_DE_EDUCACION_SECUNDARIA_EN_GEOGRAFIA.pdf",
                                    functools.partial(planes_sitios.plan_cordoba, "GEOGRAF")),
        "Profesorado de Inglés": (_CBA + "DISE%D1O_CURRICULAR_PROF_INGLES_2013.pdf",
                                  functools.partial(planes_sitios.plan_cordoba, "INGLÉS")),
        "Profesorado de Educación Tecnológica": (_CBA_WP + "2019/05/24_de_ABRIL_2019_ED_TECNOLOGICA.pdf",
                                                 functools.partial(planes_sitios.plan_cordoba, "TECNOLÓGICA")),
        "Profesorado de Educación Física": (_CBA + "D_CURRICULAR_FINAL_DE_ED_FISICA_2013.pdf",
                                            functools.partial(planes_sitios.plan_cordoba, "EDUCACIÓN FÍSICA")),
    },
    "Río Negro": {
        "Profesorado de Matemática": (
            "https://ifdroca-rng.infd.edu.ar/sitio/wp-content/uploads/sitio/Matematica-ANEXO_I.pdf",
            planes_sitios.plan_indice_numerado),
        "Profesorado de Educación Primaria": (
            "https://ifdvregina-rng.infd.edu.ar/sitio/wp-content/uploads/2020/08/primaria_18-11-15.pdf",
            planes_sitios.plan_indice_numerado),
    },
    "Formosa": {
        "Profesorado de Economía": (
            "https://des-for.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_ECONOMIA.pdf",
            planes_sitios.plan_tablas_pdf_con_titulo),
    },
    "Catamarca": {
        "Profesorado de Educación Primaria": (
            "https://iescubas-cat.infd.edu.ar/sitio/wp-content/uploads/2021/05/"
            "DCJ-Profesorado-de-Educacion-Primaria-2018.pdf", planes_sitios.plan_tablas_pdf_por_anio),
        "Profesorado de Educación Inicial": (
            "https://iescubas-cat.infd.edu.ar/sitio/wp-content/uploads/2021/05/"
            "DCJ-Profesorado-de-Educacion-Inicial-2018-2.pdf", planes_sitios.plan_tablas_pdf_por_anio),
        # The Lineamientos (2016) of the IES Belén's site; the Diseño Curricular 2018 on the same site is a
        # scan with the same units and the same 2928 hours.
        "Tecnicatura Superior en Enfermería": (
            "https://iesbelen-cat.infd.edu.ar/sitio/wp-content/uploads/2023/04/Disen_oEnfermeria-final2015.pdf",
            planes_sitios.plan_estructura_numerada),
    },
    "Entre Ríos": {
        "Profesorado de Educación Primaria": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Primaria_Solene_Borja_141015_final_v3.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Educación Inicial": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Inicial_Solene_Borja131015_final_v2.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Matemática": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/matematica_Solene_Borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Lengua y Literatura": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Lengua_y_L_solene_borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Historia": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Historia_Solene_Borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Biología": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Biologi769a_Solene_Borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Inglés": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Ingles_Solene_Borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Geografía": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Geografia_Solene_Borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Física": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/fisica_Solene_Borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
        "Profesorado de Química": (
            "https://des-ers.infd.edu.ar/sitio/formacion-docente/upload/Quimica_solene_borja_131015_final.pdf",
            planes_sitios.plan_formato_de_unidad),
    },
    "Neuquén": {
        "Profesorado de Educación Primaria": ("https://ifd6-nqn.infd.edu.ar/sitio/wp-content/uploads/2021/05/Disen_o_Curricular_Profesorado_de_Educacion_Primaria.pdf", planes_sitios.plan_formato_ubicacion),
    },
}
PAUSA = 2.0


# A design or a plan that only some institutes follow: (province, career, source, reader, the institutes' names).
DE_ALGUNOS_INSTITUTOS: list[tuple[str, str, str, Any, str]] = [
    ("Ciudad Autónoma de Buenos Aires", "Tecnicatura Superior en Enfermería",
     "https://documentosboletinoficial.buenosaires.gob.ar/publico/PE-RES-MEDGC-MEDGC-872-25-ANX.pdf",
     disenos_caba_cba.plan_caba_secuencia_cuatrimestres, r"(?i)\bA-(691|732|752|809|825|839|895|896|914|1047|1243|1385|1392|1428|1450|1462|1486|1493|1519|1537|1538)\b|Tezza|Cruz Roja Argentina.{0,6}Filial|Sirio Liban|Universitas|Escuela Central de Especialidades Param|Enfermería Israelita|Larroque de Roffo|Amado Olmos|Metropolitana de Altos Estudios|Superior Mitre\b|Superior de Ciencias de la Salud$|Superior Octubre|Técnico Superior de Sanidad|Auxiliares de la Medicina|UOCRA|Madre Deus|Nuestra Señora de Fátima|\bFacultar\b|Art[ée]mides Zatti|Don Orione|Educación en Áreas de la Salud"),
    ("Ciudad Autónoma de Buenos Aires", "Tecnicatura Superior en Enfermería",
     "https://documentosboletinoficial.buenosaires.gob.ar/publico/PE-RES-MEDGC-MEDGC-88-26-ANX.pdf",
     disenos_caba_cba.plan_caba_enfermeria_grierson, r"Cecilia Grierson"),
    ("Ciudad Autónoma de Buenos Aires", "Tecnicatura Superior en Instrumentación Quirúrgica",
     "https://documentosboletinoficial.buenosaires.gob.ar/publico/PE-RES-MEDGC-MEDGC-869-25-ANX.pdf",
     disenos_caba_cba.plan_caba_secuencia_cuatrimestres, r"(?i)\bA-(691|702|732|809|825|914|1239|1243|1392|1462)\b|Tezza|Hospital Italiano|Cruz Roja Argentina.{0,6}Filial|Universitas|Escuela Central de Especialidades Param|Metropolitana de Altos Estudios|Fundación Docencia e Investigación para la Salud|Superior de Ciencias de la Salud$|Técnico Superior de Sanidad|Madre Deus"),
    ("Ciudad Autónoma de Buenos Aires", "Tecnicatura Superior en Radiología",
     "https://documentosboletinoficial.buenosaires.gob.ar/publico/PE-RES-MEDGC-MEDGC-876-25-ANX.pdf",
     disenos_caba_cba.plan_caba_secuencia_cuatrimestres, r"(?i)\bA-(732|809|825|1047|1239|1243|1392|1428|1462|1493|1540)\b|Cruz Roja Argentina.{0,6}Filial|Universitas|Escuela Central de Especialidades Param|Superior Mitre\b|Fundación Docencia e Investigación para la Salud|Superior de Ciencias de la Salud$|Técnico Superior de Sanidad|Auxiliares de la Medicina|Madre Deus|\bFacultar\b|Santa María del Buen Ayre"),
    ("Ciudad Autónoma de Buenos Aires", "Tecnicatura Superior en Laboratorio de Análisis Clínicos",
     "https://documentosboletinoficial.buenosaires.gob.ar/publico/PE-RES-MEDGC-MEDGC-884-25-ANX.pdf",
     disenos_caba_cba.plan_caba_secuencia_cuatrimestres, r"(?i)\bA-(691|825|1239|1243|1462|1493)\b|Tezza|Escuela Central de Especialidades Param|Fundación Docencia e Investigación para la Salud|Superior de Ciencias de la Salud$|Madre Deus|\bFacultar\b"),
    ("Ciudad Autónoma de Buenos Aires", "Profesorado de Educación Inicial",
     "https://ens5-caba.infd.edu.ar/sitio/wp-content/uploads/2025/10/Plan-de-Estudios-Aprobado-PEI-%E2%80%93-RES-N%C2%B0893-25-%E2%80%93-MEDGC-2026.pdf",
     disenos_caba_cba.plan_caba_secuencia, r"\bA-(29|58|74|238|338|399|492|587|672|730|792|817|1282|1283|1486|1532)\b|Escuela Normal Superior N° ?0?(1|3|4|5|6|7|8|9|10|11)\b|Juan B\.\s?Justo|Eccleston|Instituto San Ambrosio|Sh\. I\. Agnon|Instituto Nuestra Señora de las Nieves|Conservaci[oó]n de la Fe N° ?5|Buen Perpetuo Socorro|Nuestra Señora de Fátima|Instituto Saint Jean"),
    ("Ciudad Autónoma de Buenos Aires", "Profesorado de Educación Primaria",
     "https://ens5-caba.infd.edu.ar/sitio/wp-content/uploads/2025/10/Plan-de-Estudios-Aprobado-PEP-%E2%80%93-RES-N%C2%B0-890-25-%E2%80%93-MEDGC-2026.pdf",
     # Four private institutes of the Res. 890/25 Annex II carry no A-number in the catalogue's names (A-0238, A-0338,
     # A-0492, A-0587): matched by name. San Cayetano A-101 and Santa Ana y San Joaquín A-252 are not in the annex.
     disenos_caba_cba.plan_caba_secuencia, r"\bA-(29|58|74|86|238|338|492|587|672|730|792|817|1282|1283|1390|1486|1496|1522|1532)\b|Escuela Normal Superior N° ?0?(1|2|3|4|5|7|8|9|10|11)\b|Juan B\.\s?Justo|Instituto Nuestra Señora de las Nieves|Conservaci[oó]n de la Fe N° ?5|Buen Perpetuo Socorro|Instituto Saint Jean"),
    ("Ciudad Autónoma de Buenos Aires", "Profesorado de Danza con Orientación en Danza Clásica",
     "https://ramicone-caba.infd.edu.ar/sitio/wp-content/uploads/2021/03/PLAN-DE-ESTUDIO-PROF.-DANZA-CLASICA.pdf",
     disenos_caba_cba.plan_caba_danza_ramicone, r"^Instituto Superior de Formación Artística Nelly Ramicone$"),
    ("Ciudad Autónoma de Buenos Aires", "Profesorado de Danza con Orientación en Danza Contemporánea",
     "https://ramicone-caba.infd.edu.ar/sitio/wp-content/uploads/2021/03/PLAN-DE-ESTUDIO-PROF.-DANZA-CONTEMPOR%C3%81NEA.pdf",
     disenos_caba_cba.plan_caba_danza_ramicone, r"^Instituto Superior de Formación Artística Nelly Ramicone$"),
    ("Córdoba", "Tecnicatura Superior en Enfermería",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/carreras-que-dicta/tecnicatura-superior-en-enfermeria/",
     disenos_caba_cba.plan_cba_pagina_enfermeria, r"^Escuela Dr\. Dalmacio Vélez Sársfield$"),
    ("Córdoba", "Tecnicatura Superior en Enfermería",
     "https://ijmesuperior-cba.infd.edu.ar/sitio/catalogo/plan-de-estudio/",
     disenos_caba_cba.plan_cba_pagina_enfermeria, r"^Instituto José Manuel Estrada$"),
    # The province's design (Res. 1076 of its Ministerio de Educación: the same 16 spaces in three years) is the plan of
    # every Córdoba institute that gives the career; the page of an INFoD site that publishes it is the source the
    # verifier reads (2026-12-20: found equal to the Boletín Oficial's annex, which refuses the project's reader).
    ("Córdoba", "Tecnicatura Superior en Enfermería",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/carreras-que-dicta/tecnicatura-superior-en-enfermeria/",
     disenos_caba_cba.plan_cba_pagina_enfermeria, ""),
    ("Córdoba", "Tecnicatura Superior en Administración",
     "https://enscdbustos-cba.infd.edu.ar/sitio/plan-de-estudios/",
     disenos_caba_cba.plan_cba_pagina_administracion, r"^Escuela Normal Superior Maestros Argentinos$"),
    ("Córdoba", "Tecnicatura Superior en Administración",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/tecnico-superior-en-gestion-y-administracion-de-las-organizaciones/",
     disenos_caba_cba.plan_cba_pagina_administracion, r"^Escuela Dr\. Dalmacio Vélez Sársfield$"),
    ("Córdoba", "Tecnicatura Superior en Desarrollo de Software",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/tecnicatura-superior-en-desarrollo-de-software/",
     disenos_caba_cba.plan_cba_pagina_software, r"^Escuela Dr\. Dalmacio Vélez Sársfield$"),
    # Both careers are of the province's 2023 designs (Res. 1499/23 Administración, Res. 166/23 Software: two and a
    # half years, the length the DGES gives every institute of each): 2026-12-23, the same units on the pages of the
    # ENS Maestros Argentinos and the ENS Dalmacio Vélez Sársfield (Administración) and of six institutes (Software:
    # ITSC, ISPC, Las Varillas, Leibnitz, IRESM, Cura Brochero). The page that reads whole is every institute's source.
    ("Córdoba", "Tecnicatura Superior en Administración",
     "https://enscdbustos-cba.infd.edu.ar/sitio/plan-de-estudios/",
     disenos_caba_cba.plan_cba_pagina_administracion, ""),
    ("Córdoba", "Tecnicatura Superior en Desarrollo de Software",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/tecnicatura-superior-en-desarrollo-de-software/",
     disenos_caba_cba.plan_cba_pagina_software, ""),
    ("Córdoba", "Tecnicatura Superior en Marketing Digital",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/tecnico-superior-en-marketing-digital/",
     disenos_caba_cba.plan_cba_pagina_marketing_digital, r"^Escuela Dr\. Dalmacio Vélez Sársfield$"),
    ("Córdoba", "Tecnicatura Superior en Maquinarias y Equipos Agropecuarios",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/tecnicatura-superior-en-maquinarias-y-equipos-agropecuarios/",
     disenos_caba_cba.plan_cba_pagina_maquinarias, r"^Escuela Dr\. Dalmacio Vélez Sársfield$"),
    ("Córdoba", "Tecnicatura Superior en Diseño de Espacios",
     "https://esbavillafane-cba.infd.edu.ar/sitio/tecnicatura-superior-en-diseno-de-espacios/",
     disenos_caba_cba.plan_cba_pagina_diseno_espacios, r"^Escuela Superior de Bellas Artes Dr\. Raul Guillermo Villafañe$"),
    ("Córdoba", "Tecnicatura Superior en Diseño Gráfico",
     "https://esbagomezclara-cba.infd.edu.ar/sitio/plan-de-estudios-3/",
     disenos_caba_cba.plan_cba_pagina_diseno_grafico, r"^Escuela Superior de Bellas Artes Emiliano Gómez Clara$"),
    # One plan for the province's own institutes: Res. 1580/18 (Marketing Digital) and 1000/13 (Maquinarias), as the
    # ministry's "Oferta académica superior 2025" gives them. Named here, the ones the 2026 registry has as Estatal.
    ("Córdoba", "Tecnicatura Superior en Marketing Digital",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/tecnico-superior-en-marketing-digital/",
     disenos_caba_cba.plan_cba_pagina_marketing_digital,
     r"^(?:Instituto Superior Villa del Rosario|Instituto Tecnológico Foro de los Ríos"
     r"|Escuela Superior de Comercio y Bachillerato|Instituto Superior Zarela Moyano de Toledo)$"),
    ("Córdoba", "Tecnicatura Superior en Maquinarias y Equipos Agropecuarios",
     "https://ensvslasvarillas-cba.infd.edu.ar/sitio/tecnicatura-superior-en-maquinarias-y-equipos-agropecuarios/",
     disenos_caba_cba.plan_cba_pagina_maquinarias, r"^Instituto Superior Zarela Moyano de Toledo$"),
]


# Designs found by province, 2026-12-02.
# Designs and institutes' own plans of Corrientes, Misiones, Mendoza, Formosa, Jujuy and Entre Ríos.
DE_ALGUNOS_INSTITUTOS += [
    ('Corrientes', 'Tecnicatura Superior en Enfermería',
     'https://iscuruzucuatia-crr.infd.edu.ar/sitio/wp-content/uploads/2021/07/Tecnicatura-Enfermeria.pdf',
     disenos_centro.plan_curuzu_enfermeria, '^(?:Instituto\\ Superior\\ Curuzu\\ Cuatia)$'),
    ('Corrientes', 'Tecnicatura Superior en Gestión de la Producción Agropecuaria',
     'https://ifdgomez-crr.infd.edu.ar/sitio/wp-content/uploads/2023/05/DISENO-GESTION-AGROPECUARIA.pdf',
     disenos_centro.plan_jurisdiccional_agropecuaria_corrientes, ''),
    ('Corrientes', 'Tecnicatura Superior en Higiene y Seguridad en el Trabajo',
     'https://ifdferreyra-crr.infd.edu.ar/sitio/wp-content/uploads/2026/11/DC-Tec-HigieneSeguridad.pdf',
     disenos_centro.plan_jurisdiccional_higiene_corrientes, '^(?:Instituto\\ Superior\\ Curuzu\\ Cuatia|Instituto\\ Superior\\ de\\ Formación\\ Docente\\ Dr\\.\\ José\\ Alfredo\\ Ferreira|Instituto\\ Superior\\ de\\ Formación\\ Docente\\ Maria\\ Luisa\\ Roman\\ de\\ Frechou|Instituto\\ Superior\\ de\\ Formación\\ Docente\\ de\\ Santa\\ Lucia\\ \\(Dpto\\.\\ de\\ Lavalle\\)|Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ UOCRA\\ \\-\\ I\\.\\ S\\.\\ F\\.\\ T\\.\\ Islas\\ Malvinas|Instituto\\ de\\ Formación\\ Docente\\ Mercedes)$'),
    ('Corrientes', 'Profesorado de Agronomía',
     'https://isgoya-crr.infd.edu.ar/sitio/plan-de-estudios-10/',
     disenos_centro.plan_goya_agronomia, '^(?:Instituto\\ Superior\\ Goya)$'),
    ('Corrientes', 'Profesorado de Educación Tecnológica',
     'https://isgoya-crr.infd.edu.ar/sitio/plan-de-estudio-6/',
     disenos_centro.plan_goya_tecnologica, '^(?:Instituto\\ Superior\\ Goya)$'),
    ('Corrientes', 'Profesorado de Física',
     'https://ifdvirasoro-crr.infd.edu.ar/sitio/plan-de-estudios-2/',
     disenos_centro.plan_virasoro_fisica, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ Gobernador\\ Virasoro)$'),
    ('Corrientes', 'Profesorado de Geografía',
     'https://isalberti-crr.infd.edu.ar/sitio/catalogo/profesorado-de-educacion-secundaria-en-geografia/',
     disenos_centro.plan_alberti_geografia, '^(?:Instituto\\ Privado\\ Superior\\ Pbro\\.\\ Manuel\\ Alberti)$'),
    ('Corrientes', 'Profesorado de Historia',
     'https://isgoya-crr.infd.edu.ar/sitio/plan-de-estudio-3/',
     disenos_centro.plan_goya_historia, '^(?:Instituto\\ Superior\\ Goya)$'),
    ('Corrientes', 'Tecnicatura Superior Agente Sanitario y Promotor de Salud',
     'https://institutollano.edu.ar/tecnicatura-superior-en-agente-sanitario-y-promotor-de-salud/',
     disenos_centro.plan_llano_agente, '^(?:Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Carmen\\ Molina\\ de\\ Llano)$'),
    ('Corrientes', 'Tecnicatura Superior en Bibliotecología',
     'https://institutollano.edu.ar/tecnicatura-superior-en-bibliotecologia/',
     disenos_centro.plan_llano_bibliotecologia, '^(?:Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Carmen\\ Molina\\ de\\ Llano)$'),
    ('Corrientes', 'Tecnicatura Superior en Bromatología',
     'https://isgoya-crr.infd.edu.ar/sitio/plan-de-estudio-7/',
     disenos_centro.plan_goya_bromatologia, '^(?:Instituto\\ Superior\\ Goya)$'),
    ('Corrientes', 'Tecnicatura Superior en Bromatología',
     'https://institutollano.edu.ar/tecnicatura-superior-en-bromatologia/',
     disenos_centro.plan_llano_bromatologia, '^(?:Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Carmen\\ Molina\\ de\\ Llano)$'),
    ('Corrientes', 'Tecnicatura Superior en Enfermería',
     'https://isfdituzaingo-crr.infd.edu.ar/sitio/tecnicatura-superior-en-enfermeria/',
     disenos_centro.plan_ituzaingo_enfermeria, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ de\\ Ituzaingo)$'),
    ('Corrientes', 'Tecnicatura Superior en Enfermería',
     'https://ifdjcossio-crr.infd.edu.ar/sitio/carreras-tecnicas/tecnicatura-superior-en-enfermeria/',
     disenos_centro.plan_cossio_enfermeria, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ Juan\\ García\\ de\\ Cossio)$'),
    ('Corrientes', 'Tecnicatura Superior en Gastronomía',
     'https://isfdituzaingo-crr.infd.edu.ar/sitio/tecnicatura-superior-en-gastronomia/',
     disenos_centro.plan_ituzaingo_gastronomia, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ de\\ Ituzaingo)$'),
    ('Corrientes', 'Tecnicatura Superior en Gastronomía',
     'https://institutollano.edu.ar/tecnicatura-superior-en-gastronomia/',
     disenos_centro.plan_llano_gastronomia, '^(?:Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Carmen\\ Molina\\ de\\ Llano)$'),
    ('Corrientes', 'Tecnicatura Superior en Higiene y Seguridad en el Trabajo',
     'https://isfdituzaingo-crr.infd.edu.ar/sitio/tecnicatura-superior-en-higiene-y-seguridad-en-el-trabajo/',
     disenos_centro.plan_ituzaingo_higiene, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ de\\ Ituzaingo)$'),
    ('Corrientes', 'Tecnicatura Superior en Hotelería',
     'https://isgoya-crr.infd.edu.ar/sitio/plan-de-estudios-hoteleria/',
     disenos_centro.plan_goya_hoteleria, '^(?:Instituto\\ Superior\\ Goya)$'),
    ('Corrientes', 'Tecnicatura Superior en Hotelería',
     'https://institutollano.edu.ar/tecnicatura-superior-en-hoteleria/',
     disenos_centro.plan_llano_hoteleria, '^(?:Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Carmen\\ Molina\\ de\\ Llano)$'),
    ('Corrientes', 'Tecnicatura Superior en Hotelería',
     'https://ifdcortazar-crr.infd.edu.ar/sitio/programa-de-estudio/',
     disenos_centro.plan_cortazar_hoteleria, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ Julio\\ Cortazar)$'),
    ('Corrientes', 'Tecnicatura Superior en Infraestructura Informática',
     'https://isgoya-crr.infd.edu.ar/sitio/plan-de-estudio-8/',
     disenos_centro.plan_goya_infraestructura, '^(?:Instituto\\ Superior\\ Goya)$'),
    ('Corrientes', 'Tecnicatura Superior en Seguridad Vial',
     'https://isgoya-crr.infd.edu.ar/sitio/plan-de-estudios-tecnicatura-superior-en-educacion-y-seguridad-vial/',
     disenos_centro.plan_goya_vial, '^(?:Instituto\\ Superior\\ Goya)$'),
    ('Entre Ríos', 'Profesorado de Economía',
     'https://isfdhasenkamp-ers.infd.edu.ar/sitio/profesorado-de-economia/',
     disenos_centro.plan_hasenkamp_economia, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Pbro\\ Orlando\\ Bottegal)$'),
    ('Entre Ríos', 'Profesorado de Educación Tecnológica',
     'https://isptconcordia-ers.infd.edu.ar/sitio/plan-de-estudios/',
     disenos_centro.plan_concordia_tecnologica, '^(?:Instituto\\ Superior\\ de\\ Disciplinas\\ Industriales\\ y\\ Ciencias\\ Agropecuarias)$'),
    ('Entre Ríos', 'Tecnicatura Superior en Administración de Recursos Humanos',
     'https://www.isce.edu.ar/tec-superior-administracion-rrhh/',
     disenos_centro.plan_isce_rrhh, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Instituto\\ Superior\\ de\\ Capacitación\\ Empresaria)$'),
    ('Entre Ríos', 'Tecnicatura Superior en Diseño Gráfico y Comunicación Visual',
     'https://ist232-ers.infd.edu.ar/sitio/catalogo/tecnicatura-en-diseno-grafico-y-comunicacion-visual/',
     disenos_centro.plan_ist232_diseno, '^(?:Instituto\\ Superior\\ Santa\\ Teresita\\ D\\-232)$'),
    ('Formosa', 'Profesorado de Educación Primaria',
     'https://des-for.infd.edu.ar/sitio/wp-content/uploads/sitio/PROFESORADO_DE_EDUCACION_PRIMARIA.pdf',
     disenos_centro.plan_primaria_formosa, ''),
    ('Formosa', 'Profesorado de Lengua y Literatura',
     'https://des-for.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_LENGUA.pdf',
     disenos_centro.plan_lengua_formosa, ''),
    ('Formosa', 'Profesorado de Educación Inicial',
     'https://isvillafane-for.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_EDUCACION_INICIAL-ISFDyT-ALMENARA-VILLAFAN_E-_FORMOSA_2016.pdf',
     disenos_centro.plan_inicial_formosa, ''),
    ('Formosa', 'Profesorado de Física',
     'https://des-for.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_FISICA.pdf',
     disenos_centro.plan_fisica_formosa, ''),
    ('Jujuy', 'Profesorado de Ciencia Política',
     'https://ies7-juj.infd.edu.ar/sitio/profesorado-de-educacion-secundaria-en-ciencia-politica/',
     disenos_centro.plan_ies7_politica, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 7\\ Populorum\\ Progressio\\ \\-\\ In\\.Te\\.La\\.)$'),
    ('Jujuy', 'Profesorado de Ciencias Sagradas',
     'https://ies7-juj.infd.edu.ar/sitio/profesorado-en-ciencias-sagradas/',
     disenos_centro.plan_ies7_sagradas, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 7\\ Populorum\\ Progressio\\ \\-\\ In\\.Te\\.La\\.)$'),
    ('Jujuy', 'Profesorado de Educación Especial con Orientación en Discapacidad Intelectual',
     'https://ies7-juj.infd.edu.ar/sitio/profesorado-de-educacion-especial-con-orientacion-en-discapacidad-intelectual/',
     disenos_centro.plan_ies7_especial_intelectual, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 7\\ Populorum\\ Progressio\\ \\-\\ In\\.Te\\.La\\.)$'),
    ('Jujuy', 'Profesorado de Historia',
     'https://ies7-juj.infd.edu.ar/sitio/profesorado-de-educacion-secundaria-en-historia/',
     disenos_centro.plan_ies7_historia, '^(?:Ies\\ N°\\ 7\\ Populorum\\ Progressio\\ Intela)$'),
    # Jujuy's jurisdictional design (Res. 13959/19-DES, the "DC 2020"), for every institute of the province: the IES 5
    # Tello's equivalence table to the DC 2020 names the same units (Literatura del NOA, Literatura Juvenil, ...).
    ('Jujuy', 'Profesorado de Lengua y Literatura',
     'https://ies7-juj.infd.edu.ar/sitio/profesorado-de-educacion-secundaria-en-lengua-y-literatura/',
     disenos_centro.plan_ies7_lengua, ''),
    ('Jujuy', 'Profesorado de Psicología',
     'https://ies7-juj.infd.edu.ar/sitio/profesorado-de-educacion-secundaria-en-psicologia/',
     disenos_centro.plan_ies7_psicologia, '^(?:Ies\\ N°\\ 7\\ Populorum\\ Progressio\\ Intela)$'),
    ('Jujuy', 'Tecnicatura Superior en Administración / Gestión de Pymes',
     'https://ies7-juj.infd.edu.ar/sitio/tecnicatura-superior-en-administracion-de-empresas-con-orientacion-en-pyme/',
     disenos_centro.plan_ies7_pyme, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 7\\ Populorum\\ Progressio\\ Perico)$'),
    ('Jujuy', 'Tecnicatura Superior en Administración / Gestión de Pymes',
     'https://ifdc6m-juj.infd.edu.ar/sitio/wp-content/uploads/2020/04/ESTRUCTURA-CURRICULAR-TS-PYME.pdf',
     disenos_centro.plan_jujuy_pyme_ies6, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 6\\ Sede\\ Monterrico)$'),
    ('Jujuy', 'Tecnicatura Superior en Desarrollo de Software',
     'https://ies7-juj.infd.edu.ar/sitio/tecnicatura-superior-en-desarrollo-de-software/',
     disenos_centro.plan_ies7_software, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 7\\ Populorum\\ Progressio\\ Perico)$'),
    ('Jujuy', 'Tecnicatura Superior en Desarrollo de Software',
     'https://www.isju.com.ar?id=carrerads',
     disenos_centro.plan_isju_software, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Instituto\\ Superior\\ JUJUY)$'),
    # Jujuy's design, for every institute of the province: the public IES 7 and the private ISJU publish the same 27
    # units in three years (2026-12-23), two and a half years in every institute the registry lists.
    ('Jujuy', 'Tecnicatura Superior en Desarrollo de Software',
     'https://ies7-juj.infd.edu.ar/sitio/tecnicatura-superior-en-desarrollo-de-software/',
     disenos_centro.plan_ies7_software, ''),
    ('Jujuy', 'Tecnicatura Superior en Diseño Gráfico',
     'https://www.isju.com.ar?id=carreradg',
     disenos_centro.plan_isju_diseno, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Instituto\\ Superior\\ JUJUY)$'),
    ('Jujuy', 'Tecnicatura Superior en Diseño y Producción de Indumentaria',
     'https://ifdc10-juj.infd.edu.ar/sitio/wp-content/uploads/2019/08/3.-IES-10.-TS-Diseño-de-Indumentaria.-2019.pdf',
     disenos_centro.plan_jujuy_indumentaria_ies10, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Anexo\\ Fraile\\ Pintado)$'),
    ('Jujuy', 'Tecnicatura Superior en Higiene y Seguridad en el Trabajo',
     'https://ifdc6m-juj.infd.edu.ar/sitio/wp-content/uploads/2020/04/DISEÑO-TECNICATURA-SUPERIOR-EN-SEGURIDAD-E-HIGIENE-LABORAL.pdf',
     disenos_centro.plan_jujuy_higiene_ies6, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 6\\ Sede\\ Monterrico)$'),
    ('Jujuy', 'Tecnicatura Superior en Higiene y Seguridad en el Trabajo',
     'https://www.institutodelta.ar/2026/11/tecnicatura-superior-en-higiene-y.html',
     disenos_centro.plan_delta_higiene, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Instituto\\ Superior\\ DELTA)$'),
    ('Jujuy', 'Tecnicatura Superior en Soporte de Infraestructura de Técnología de la Información',
     'https://ifdc6m-juj.infd.edu.ar/sitio/wp-content/uploads/2020/04/Soporte-de-Infraestructura-de-Tecnología-de-la-Informacion.pdf',
     disenos_centro.plan_jujuy_soporte, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 6\\ Sede\\ Monterrico)$'),
    ('Mendoza', 'Tecnicatura Superior en Administración de Empresas',
     'https://ies9024-infd.mendoza.edu.ar/sitio/wp-content/uploads/2026/02/AE-Resol-57-DGE-26-y-ANEXO-TS-EN-ADMIN.-DE-EMPRESAS.pdf',
     planes_sitios.plan_campos_y_descriptores, '^(?:9\\-006\\ Escuela\\ Normal\\ Superior\\ Profesor\\ Francisco\\ Humberto\\ Tolosa|9\\-009\\ Instituto\\ de\\ Educación\\ Superior\\ Tupungato|9\\-018\\ Instituto\\ de\\ Educación\\ Superior\\ Gdor\\.\\ Celso\\ Alejandro\\ Jaque|IES\\ 9\\-026\\ de\\ la\\ Patria\\ Grande|Instituto\\ Privado\\ de\\ Docencia,\\ Investigación\\ y\\ Capacitacion\\ Lab\\.De\\ la\\ Sanidad|Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Fundación\\ Universitas|Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ SAN\\ RAFAEL\\ en\\ Informática|Instituto\\ de\\ Educación\\ Superior\\ N°\\ 9\\-015\\ Valle\\ de\\ Uco|Instituto\\ de\\ Educación\\ Superior\\ N°\\ 9\\-024\\ Lavalle)$'),
    ('Mendoza', 'Tecnicatura Superior en Enología e Industrias Frutihortícolas',
     'https://ies9024-infd.mendoza.edu.ar/sitio/wp-content/uploads/2026/02/RS-2025-6286-GDEMZA-DGE-Aprobacion-Plan-de-Estudio-Tecnicatura-Superior-en-Enologia-e-Industrias-Frutihorticolasanexo.pdf',
     planes_sitios.plan_descriptores_en_mayusculas, '^(?:9\\-007\\ I\\.E\\.S\\.\\ Dr\\.\\ Salvador\\ Calafat|9\\-009\\ Instituto\\ de\\ Educación\\ Superior\\ Tupungato|9\\-029\\ Instituto\\ de\\ Educación\\ Superior|Escuela\\ Vitivinícola\\ Don\\ Bosco|IES\\ N°\\ 9\\-001\\ Gral\\.\\ José\\ de\\ San\\ Martín\\ \\-\\ San\\ Martín\\ \\-\\ Mendoza|Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Prof\\.\\ Estela\\ Susana\\ Quiroga|Instituto\\ de\\ Educación\\ Superior\\ N°\\ 9\\-015\\ Valle\\ de\\ Uco|Instituto\\ de\\ Educación\\ Superior\\ N°\\ 9\\-023|Instituto\\ de\\ Educación\\ Superior\\ N°\\ 9\\-024\\ Lavalle)$'),
    ('Mendoza', 'Tecnicatura Superior en Logística',
     'https://institutodelbicentenario-infd.mendoza.edu.ar/sitio/wp-content/uploads/2026/03/Res-508-DGE-19-TS-en-Logistica.pdf',
     disenos_centro.plan_mendoza_logistica, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ y\\ Técnica\\ T\\-030\\ del\\ Bicentenario|Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Fundación\\ Universitas)$'),
    ('Mendoza', 'Profesorado de Artes Plásticas / Visuales',
     'https://profesoradodearte.edu.ar/artes-visuales/',
     disenos_centro.plan_arte9014_visuales, '^(?:9\\-014\\ Instituto\\ de\\ Profesorado\\ de\\ Arte)$'),
    ('Mendoza', 'Profesorado de Danza',
     'https://profesoradodearte.edu.ar/danzas/',
     disenos_centro.plan_arte9014_danza, '^(?:9\\-014\\ Instituto\\ de\\ Profesorado\\ de\\ Arte)$'),
    ('Mendoza', 'Profesorado de Geografía',
     'https://ies9011-infd.mendoza.edu.ar/sitio/geografia-4/',
     disenos_centro.plan_ies9011_geografia, '^(?:9\\-011\\ Instituto\\ de\\ Enseñanza\\ Superior\\ del\\ Atuel)$'),
    ('Mendoza', 'Profesorado de Música',
     'https://profesoradodearte.edu.ar/musica/',
     disenos_centro.plan_arte9014_musica, '^(?:9\\-014\\ Instituto\\ de\\ Profesorado\\ de\\ Arte)$'),
    ('Mendoza', 'Profesorado de Teatro',
     'https://profesoradodearte.edu.ar/teatro/',
     disenos_centro.plan_arte9014_teatro, '^(?:9\\-014\\ Instituto\\ de\\ Profesorado\\ de\\ Arte)$'),
    ('Mendoza', 'Tecnicatura Superior en Administración de Empresas',
     'https://isteec.edu.ar/administracion-de-empresas/',
     disenos_centro.plan_isteec_administracion, '^(?:9\\-013\\ Isteec)$'),
    ('Mendoza', 'Tecnicatura Superior en Logística',
     'https://isteec.edu.ar/logistica/',
     disenos_centro.plan_isteec_logistica, '^(?:9\\-013\\ Isteec)$'),
    ('Mendoza', 'Tecnicatura Superior en Mecatrónica',
     'https://ies9023-infd.mendoza.edu.ar/sitio/oferta-academica-2/tecnicatura-superior-en-mecatronica-2/',
     disenos_centro.plan_ies9023_mecatronica, '^(?:Instituto\\ de\\ Educación\\ Superior\\ N°\\ 9\\-023)$'),
    ('Mendoza', 'Tecnicatura Superior en Minería',
     'https://www.insutec.edu.ar/mineria/plan-de-estudio/',
     disenos_centro.plan_insutec_mineria, '^(?:Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Instituto\\ Superior\\ Tecnológico\\ en\\ Minería)$'),
    ('Mendoza', 'Tecnicatura Superior en Petróleo',
     'https://www.insutec.edu.ar/petroleo/plan-de-estudios/',
     disenos_centro.plan_insutec_petroleo, '^(?:Instituto\\ de\\ Educación\\ Superior\\ \\(I\\.E\\.S\\.\\)\\ Instituto\\ Superior\\ Tecnológico\\ en\\ Minería)$'),
    ('Misiones', 'Profesorado de Inglés',
     'https://www.isparm.edu.ar/oferta/profesorados/ingles',
     disenos_centro.plan_isparm_ingles, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405|Eldorado)$'),
    ('Misiones', 'Profesorado de Lengua y Literatura',
     'https://www.isparm.edu.ar/oferta/profesorados/lengua',
     disenos_centro.plan_isparm_lengua, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405|Eldorado)$'),
    ('Misiones', 'Profesorado de Matemática',
     'https://www.isparm.edu.ar/oferta/profesorados/matematica',
     disenos_centro.plan_isparm_matematica, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405|Eldorado)$'),
    ('Misiones', 'Profesorado de Agronomía',
     'https://ariasdesaavedra.edu.ar/carreras/profesorados/agronomia/',
     disenos_centro.plan_saavedra_agronomia, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
    ('Misiones', 'Profesorado de Artes Visuales',
     'https://www.isparm.edu.ar/oferta/profesorados/artes-visuales',
     disenos_centro.plan_isparm_visuales, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Biología',
     'https://www.isparm.edu.ar/oferta/profesorados/biologia',
     disenos_centro.plan_isparm_biologia, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Biología',
     'https://ariasdesaavedra.edu.ar/carreras/profesorados/biologia/',
     disenos_centro.plan_saavedra_biologia, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
    ('Misiones', 'Profesorado de Ciencia Política',
     'https://www.isparm.edu.ar/oferta/profesorados/ciencia-politica',
     disenos_centro.plan_isparm_politica, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Ciencia Política',
     'https://ariasdesaavedra.edu.ar/carreras/profesorados/ciencia-politica/',
     disenos_centro.plan_saavedra_politica, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
    ('Misiones', 'Profesorado de Ciencias Sagradas',
     'https://www.isparm.edu.ar/oferta/profesorados/ciencias-sagradas',
     disenos_centro.plan_isparm_sagradas, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Economía',
     'https://ariasdesaavedra.edu.ar/carreras/profesorados/economia/',
     disenos_centro.plan_saavedra_economia, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
    ('Misiones', 'Profesorado de Educación Física',
     'https://www.isparm.edu.ar/oferta/profesorados/educacion-fisica',
     disenos_centro.plan_isparm_fisica, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Educación Inicial',
     'https://www.isparm.edu.ar/oferta/profesorados/educacion-inicial',
     disenos_centro.plan_isparm_inicial, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Filosofía',
     'https://www.isparm.edu.ar/oferta/profesorados/filosofia',
     disenos_centro.plan_isparm_filosofia, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Geografía',
     'https://www.isparm.edu.ar/oferta/profesorados/geografia',
     disenos_centro.plan_isparm_geografia, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Historia',
     'https://www.isparm.edu.ar/oferta/profesorados/historia',
     disenos_centro.plan_isparm_historia, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Matemática',
     'https://ariasdesaavedra.edu.ar/carreras/profesorados/matematica/',
     disenos_centro.plan_saavedra_matematica, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
    ('Misiones', 'Profesorado de Psicología',
     'https://www.isparm.edu.ar/oferta/profesorados/psicologia',
     disenos_centro.plan_isparm_psicologia, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Profesorado de Química',
     'https://www.isparm.edu.ar/oferta/profesorados/quimica',
     disenos_centro.plan_isparm_quimica, '^(?:Instituto\\ Superior\\ Antonio\\ Ruiz\\ de\\ Montoya\\ I\\.\\ S\\.\\ 405)$'),
    ('Misiones', 'Tecnicatura Superior en Administración de Empresas',
     'https://iaes.edu.ar/administracion-de-empresas/',
     disenos_centro.plan_iaes_administracion, '^(?:Instituto\\ Privado\\ de\\ Educación\\ Superior\\ IAES\\ Fundacion\\ Lapacho)$'),
    ('Misiones', 'Tecnicatura Superior en Administración de Recursos Humanos',
     'https://ariasdesaavedra.edu.ar/carreras/tecnicaturas/ciencias-empresariales/administracion-recursos-humanos/',
     disenos_centro.plan_saavedra_rrhh, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
    ('Misiones', 'Tecnicatura Superior en Análisis de Sistemas',
     'https://ariasdesaavedra.edu.ar/carreras/tecnicaturas/ciencias-empresariales/tecnicatura-superior-en-analisis-de-sistemas-de-informacion/',
     disenos_centro.plan_saavedra_sistemas, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
    ('Misiones', 'Tecnicatura Superior en Gastronomía',
     'https://itesposadas.edu.ar/tecnico-superior-en-gastronomia/',
     disenos_centro.plan_itesposadas_gastronomia, '^(?:Instituto\\ Superior\\ Instituto\\ Superior\\ Espíritu\\ Santo)$'),
    ('Misiones', 'Tecnicatura Superior en Gestión Ambiental',
     'https://ariasdesaavedra.edu.ar/carreras/tecnicaturas/produccion-sustentable/gestion-ambiental/',
     disenos_centro.plan_saavedra_ambiental, '^(?:Instituto\\ de\\ Estudios\\ Superiores\\ Hernando\\ Arias\\ de\\ Saavedra)$'),
]


# Designs of Patagonia, Cuyo, La Pampa, La Rioja, Chaco, Santiago del Estero and Salta.
DE_ALGUNOS_INSTITUTOS += [
    ('Chubut', 'Profesorado de Inglés',
     'https://isfd803-chu.infd.edu.ar/sitio/wp-content/uploads/2022/03/DC-PI2022.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Matemática',
     'https://ies813pabloluppi-chu.infd.edu.ar/sitio/wp-content/uploads/2020/05/DC_PES-MAT-Res-543-19.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Educación Tecnológica',
     'https://isfd803-chu.infd.edu.ar/sitio/wp-content/uploads/2022/03/ESTRUCTURA-CURRICULAR-PLAN-DE-ESTUDIOS-PET-2022.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Educación Secundaria en Historia',
     'https://isfd803-chu.infd.edu.ar/sitio/wp-content/uploads/2023/11/Estructura-curricular-Prof.-de-Ed.-Sec.-en-Historia.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Historia',
     'https://isfd803-chu.infd.edu.ar/sitio/wp-content/uploads/2023/11/Estructura-curricular-Prof.-de-Ed.-Sec.-en-Historia.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Educación Secundaria en Biología',
     'https://isfd803-chu.infd.edu.ar/sitio/wp-content/uploads/2024/10/BIOLOGIA-518-19.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Educación Física',
     'https://isfd810-chu.infd.edu.ar/sitio/wp-content/uploads/2022/03/DISEN_O_CURRICULAR_PEF2022-_Version_definitiva.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Artes Plásticas / Visuales',
     'https://isfd805-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Anexo_I_DC_Profesorado_de_Artes_Visuales.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Danza con Orientación en Danzas Folklóricas',
     'https://isfd805-chu.infd.edu.ar/sitio/wp-content/uploads/2024/03/Anexo_I_DC_Profesorado_de_Danza_Or_-D_Folk.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('Chubut', 'Profesorado de Educación Especial con Orientación en Sordos e Hipoacúsicos',
     'https://ies813pabloluppi-chu.infd.edu.ar/sitio/wp-content/uploads/sitio/Res__ME_XX_15_Anexo_I__DC_ProfEdEspecial_con_or___Sordos.pdf',
     disenos_sur.plan_caja_chubut, ''),
    ('La Pampa', 'Profesorado de Educación Primaria',
     'https://isfdsrosa-lpa.infd.edu.ar/sitio/wp-content/uploads/2018/09/mce_profesorado_ed_primaria_2015.pdf',
     disenos_sur.plan_fichas_pampa, ''),
    ('La Pampa', 'Profesorado de Educación Inicial',
     'https://isfdsrosa-lpa.infd.edu.ar/sitio/wp-content/uploads/2018/09/mce_educacion_inicial_2015-1.pdf',
     disenos_sur.plan_fichas_pampa, ''),
    ('La Pampa', 'Profesorado de Artes Visuales',
     'https://isfdbagralpico-lpa.infd.edu.ar/sitio/wp-content/uploads/2019/04/mc_profesoradoartesvisuales_2016.pdf',
     disenos_sur.plan_fichas_pampa, ''),
    ('La Pampa', 'Profesorado de Artes Plásticas / Visuales',
     'https://isfdbagralpico-lpa.infd.edu.ar/sitio/wp-content/uploads/2019/04/mc_profesoradoartesvisuales_2016.pdf',
     disenos_sur.plan_fichas_pampa, ''),
    ('La Pampa', 'Profesorado de Música',
     'https://isfdbagralpico-lpa.infd.edu.ar/sitio/wp-content/uploads/2019/04/mce_profesoradomusica.pdf',
     disenos_sur.plan_fichas_pampa, ''),
    ('La Rioja', 'Profesorado de Educación Inicial',
     'https://isfdcastrob-lrj.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_EDUCACION_INICIAL_-_2014.pdf',
     disenos_sur.plan_fichas_rioja, ''),
    ('La Rioja', 'Profesorado de Matemática',
     'https://ifdcjvgonzalez-lrj.infd.edu.ar/sitio/wp-content/uploads/2019/03/Diseño-Curricular-Matemática.pdf',
     disenos_sur.plan_campos_rioja, ''),
    # Its Lengua y Literatura design (Res. 1064/14), as the INFoD's CEDOC keeps it. The design says it is "vigente para
    # las cohortes 2014-2018", but Res. MECyT 1549/19 (published by the ISFD Cavero) gives it a new regime of
    # correlatives "para la cohorte 2019 y subsiguientes" and names the four state institutes that teach it: only them
    # (the private Torres Molina adds Teología to the plan).
    ('La Rioja', 'Profesorado de Lengua y Literatura',
     'https://cedoc.infd.edu.ar/wp-content/uploads/2020/01/La_Rioja_LyL_1_2.pdf',
     disenos_la_rioja.plan_la_rioja_unidades,
     r"Albino Sánchez Barros|Lengua y Literatura, Historia y Matemática|Gregorio Cavero|Eusebio N\.? ?Pa[eé]z"),
    ('La Rioja', 'Tecnicatura Superior en Actividades de Montaña - Guía de Trekking en Cordilleraontaña',
     'https://ifdcpaez-lrj.infd.edu.ar/sitio/wp-content/uploads/2021/10/Plan-de-Estudios-Tec-Montana.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    ('San Luis', 'Profesorado de Educación Primaria',
     'https://ifdcvm-slu.infd.edu.ar/sitio/wp-content/uploads/2024/05/Profesorado-de-Educacion-Primaria.pdf',
     disenos_sur.plan_grilla_villa_mercedes, '^(?:Instituto\\ de\\ Formación\\ Docente\\ Continua\\ de\\ Villa\\ Mercedes)$'),
    ('San Luis', 'Profesorado de Artes Visuales',
     'https://ifdcvm-slu.infd.edu.ar/sitio/wp-content/uploads/2024/05/Profesorado-de-Artes-Visuales.pdf',
     disenos_sur.plan_grilla_villa_mercedes, '^(?:Instituto\\ de\\ Formación\\ Docente\\ Continua\\ de\\ Villa\\ Mercedes)$'),
    ('San Luis', 'Profesorado de Artes Plásticas / Visuales',
     'https://ifdcvm-slu.infd.edu.ar/sitio/wp-content/uploads/2024/05/Profesorado-de-Artes-Visuales.pdf',
     disenos_sur.plan_grilla_villa_mercedes, '^(?:Instituto\\ de\\ Formación\\ Docente\\ Continua\\ de\\ Villa\\ Mercedes)$'),
    ('San Luis', 'Profesorado de Lengua y Literatura',
     'https://ifdcvm-slu.infd.edu.ar/sitio/wp-content/uploads/2024/05/Profesorado-Lengua-y-Literatura.pdf',
     disenos_sur.plan_grilla_villa_mercedes, '^(?:Instituto\\ de\\ Formación\\ Docente\\ Continua\\ de\\ Villa\\ Mercedes)$'),
    ('San Luis', 'Profesorado de Educación Tecnológica',
     'https://ifdcvm-slu.infd.edu.ar/sitio/wp-content/uploads/2024/05/Profesorado-de-Educacion-Tecnologica.pdf',
     disenos_sur.plan_grilla_villa_mercedes, '^(?:Instituto\\ de\\ Formación\\ Docente\\ Continua\\ de\\ Villa\\ Mercedes)$'),
    ('San Luis', 'Profesorado de Matemática',
     'https://ifdcvm-slu.infd.edu.ar/sitio/wp-content/uploads/2024/05/Profesorado-de-Matematica.pdf',
     disenos_sur.plan_grilla_villa_mercedes, '^(?:Instituto\\ de\\ Formación\\ Docente\\ Continua\\ de\\ Villa\\ Mercedes)$'),
    ('San Luis', 'Profesorado de Música',
     'https://ifdcvm-slu.infd.edu.ar/sitio/wp-content/uploads/2024/05/Profesorado-de-Musica.pdf',
     disenos_sur.plan_grilla_villa_mercedes, '^(?:Instituto\\ de\\ Formación\\ Docente\\ Continua\\ de\\ Villa\\ Mercedes)$'),
    ('San Juan', 'Profesorado de Educación Inicial',
     'https://enssanmartin-sjn.infd.edu.ar/sitio/wp-content/uploads/2019/05/Plan-de-estudio-PEI.pdf',
     disenos_sur.plan_lista_san_juan, ''),
    ('San Juan', 'Profesorado de Educación Primaria',
     'https://enssanmartin-sjn.infd.edu.ar/sitio/wp-content/uploads/2019/05/Plan-de-estudio-PEP.pdf',
     disenos_sur.plan_lista_san_juan, ''),
    ('San Juan', 'Profesorado de Educación Física',
     'https://isef-sjn.infd.edu.ar/sitio/wp-content/uploads/2021/09/Diseno-curricular-vigencia-2021.2024.pdf',
     disenos_sur.plan_fichas_san_juan, ''),
    ('Río Negro', 'Profesorado de Historia',
     'https://ifdbeltran-rng.infd.edu.ar/sitio/wp-content/uploads/2019/02/DC-Historia-Plan-2015-Res-1356.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Geografía',
     'https://ifdbeltran-rng.infd.edu.ar/sitio/wp-content/uploads/2019/02/DC-Geografia-Plan-2016-Res-3906.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Biología',
     'https://ifdsao-rng.infd.edu.ar/sitio/wp-content/uploads/sitio/DC_PROFESORADO_BIOLOGIA__3-12-15.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Educación Inicial',
     'https://ifdsao-rng.infd.edu.ar/sitio/wp-content/uploads/sitio/PROFESORADO_DE_NIVEL_INICIAL__2.12.2015.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Lengua y Literatura',
     'https://ifdvregina-rng.infd.edu.ar/sitio/wp-content/uploads/2021/06/Diseño-de-Lengua-y-Literatura-20-10-15.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Educación Especial con Orientación en Discapacidad Intelectual',
     'https://ifdvregina-rng.infd.edu.ar/sitio/wp-content/uploads/sitio/PRFESORADO_ED_ESPECIAL_Res.N4247-15.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Artes Visuales',
     'https://ifdbolson-rng.infd.edu.ar/sitio/wp-content/uploads/2021/10/PROFESORADO-ARTES-VISUALES-28-11-15-plan-nuevo-Res.-4244-15.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Artes Plásticas / Visuales',
     'https://ifdbolson-rng.infd.edu.ar/sitio/wp-content/uploads/2021/10/PROFESORADO-ARTES-VISUALES-28-11-15-plan-nuevo-Res.-4244-15.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Río Negro', 'Profesorado de Física',
     'https://ifdroca-rng.infd.edu.ar/sitio/wp-content/uploads/2020/11/Plan_de_estudios_Prof_de_Educacion_Secundaria_en_Fisica.pdf',
     disenos_sur.plan_hoja_rio_negro, ''),
    ('Río Negro', 'Profesorado de Química',
     'https://ifdroca-rng.infd.edu.ar/sitio/wp-content/uploads/2020/11/Plan_de_estudios_Prof_de_Educacion_Secundaria_en_Quimica.pdf',
     disenos_sur.plan_hoja_rio_negro, ''),
    ('Río Negro', 'Tecnicatura Superior en Higiene y Seguridad en el Trabajo',
     'https://ifdsao-rng.infd.edu.ar/sitio/wp-content/uploads/2024/12/Res-1121-17_-Aprueba-y-DC-Seguridad-e-Higiene-en-el-Trabajo.pdf',
     disenos_sur.plan_indice_rio_negro, ''),
    ('Neuquén', 'Profesorado de Educación Inicial',
     'https://ifd13-nqn.infd.edu.ar/sitio/wp-content/uploads/2025/02/Prof.-Educacion-Plan-640-INICIAL.pdf',
     disenos_sur.plan_horas_neuquen, ''),
    ('Neuquén', 'Profesorado de Educación Especial',
     'https://ifd13-nqn.infd.edu.ar/sitio/wp-content/uploads/2024/11/Prof.-Educacion-ESPECIAL-Plan-728.pdf',
     disenos_sur.plan_horas_neuquen, ''),
    ('Neuquén', 'Profesorado de Matemática',
     'https://isfd14-nqn.infd.edu.ar/sitio/wp-content/uploads/2025/03/PlanEstudiomatematica.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    ('Neuquén', 'Profesorado de Geografía',
     'https://isfd14-nqn.infd.edu.ar/sitio/wp-content/uploads/2025/03/PlannEstudioGeografia.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    ('Neuquén', 'Profesorado de Lengua y Literatura',
     'https://isfd14-nqn.infd.edu.ar/sitio/wp-content/uploads/2025/03/PLANLENGUAYLITERATURA.pdf',
     disenos_sur.plan_numeradas_neuquen, ''),
    ('Neuquén', 'Profesorado de Química',
     'https://isfd14-nqn.infd.edu.ar/sitio/wp-content/uploads/2026/09/PlanEstudioQuimica.docx.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    ('Neuquén', 'Profesorado de Biología',
     'https://isfd14-nqn.infd.edu.ar/sitio/wp-content/uploads/2025/03/PlanEstudioBiologia.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    ('Neuquén', 'Profesorado de Educación Secundaria en Biología',
     'https://isfd14-nqn.infd.edu.ar/sitio/wp-content/uploads/2025/03/PlanEstudioBiologia.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    # The province's Plan N° 662, which its five music schools give, as the Zapala school's page lists it.
    ('Neuquén', 'Profesorado de Música',
     'https://esmz-nqn.infd.edu.ar/sitio/pre-grado/plan-de-estudios/',
     disenos_santa_fe.plan_neuquen_musica_662, ''),
    # The province's Plan N° 688 of Educación Física, as the private IFES lists it on its own page (its Neuquén and
    # Zapala offers); IFD N° 2's is only on neuquen.edu.ar and Séneca's page gives the older Plan 525 with names joined.
    ('Neuquén', 'Profesorado de Educación Física',
     'https://ifes.edu.ar/carreras/educacion-fisica',
     disenos_sur.plan_ifes_educacion_fisica, '^Instituto de Formación y (?:Educación|Enseñanza) Superior$'),
    ('Chaco', 'Profesorado de Química',
     'https://isfdsarmiento-cha.infd.edu.ar/sitio/wp-content/uploads/2022/03/Disenio_de_quimica.pdf',
     disenos_sur.plan_quimica_chaco, ''),
    ('Chaco', 'Profesorado de Educación Especial con Orientación en Sordos e Hipoacúsicos',
     'https://ispestrada-cha.infd.edu.ar/sitio/wp-content/uploads/2021/06/PLAN-DE-ESTUDIOS-DE-EDUCACION-ESPECIAL.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    ('Chaco', 'Profesorado de Portugués',
     'https://ispsfrey-cha.infd.edu.ar/sitio/wp-content/uploads/sitio/Plan_de_Estudios_PROF._Portugues.pdf',
     disenos_sur.plan_tablas_por_anio, ''),
    ('Santa Cruz', 'Profesorado de Educación Inicial',
     'https://ipesrg-scr.infd.edu.ar/sitio/wp-content/uploads/2022/04/Plan_del_Profesorado__Educ_INICIAL_2015.pdf',
     disenos_sur.plan_academico_santa_cruz, '^(?:Instituto\\ Provincial\\ de\\ Educación\\ Superior)$'),
    ('Santa Cruz', 'Profesorado de Educación Primaria',
     'https://ipesrg-scr.infd.edu.ar/sitio/wp-content/uploads/sitio/Plan_del_Prof.__Educ_PRIMARIA_2015.pdf',
     disenos_sur.plan_academico_santa_cruz, '^(?:Instituto\\ Provincial\\ de\\ Educación\\ Superior)$'),
    ('Santiago del Estero', 'Profesorado de Educación Física',
     'https://isfdc1-sgo.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_Fisica_2017.pdf',
     disenos_sur.plan_fichas_santiago, ''),
    ('Santiago del Estero', 'Profesorado de Educación Tecnológica',
     'https://des-sgo.infd.edu.ar/sitio/wp-content/uploads/sitio/2014_DCJ_EDUCACION_TECNOLOGICA.pdf',
     disenos_sur.plan_fichas_santiago, ''),
    ('Santiago del Estero', 'Profesorado de Química',
     'https://des-sgo.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_QUIMICA.pdf',
     disenos_sur.plan_fichas_santiago, ''),
    ('Salta', 'Tecnicatura Superior en Ciencia de Datos e Inteligencia Artificial',
     'https://dges-sal.infd.edu.ar/sitio/wp-content/uploads/2024/11/Res.-068-24-TS-en-Ciencia-de-Datos-e-Inteligencia-Artificial.pdf',
     disenos_sur.plan_codigos_salta, ''),
    ('Salta', 'Tecnicatura Superior en Mantenimiento de Tecnologías Biomédicas',
     'https://dges-sal.infd.edu.ar/sitio/wp-content/uploads/2024/09/Res.-Conjunta-1390-24-y-1451-24-TS-en-Mantenimiento-de-Tecnologias-Biomedicas.pdf',
     disenos_sur.plan_codigos_salta, ''),
]


# Santa Fe, Buenos Aires and the City: designs and institutes' own plans.
DE_ALGUNOS_INSTITUTOS += [
    ('Santa Fe', 'Profesorado de Ciencias de la Educación',
     'https://isp2-sfe.infd.edu.ar/sitio/wp-content/uploads/2023/05/Diseno-curricular-Ciencias-de-la-Educacion-Educacion-Superior.pdf',
     disenos_santa_fe.plan_ciencias_de_la_educacion_sfe, ''),
    ('Santa Fe', 'Profesorado de Teatro',
     'https://isfda-sfe.infd.edu.ar/sitio/profesorado-de-teatro/',
     disenos_santa_fe.plan_tablas_html_por_anio, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ en\\ Artes\\ N°\\ 5074\\ Gral\\.\\ Manuel\\ Belgrano)$'),
    ('Santa Fe', 'Profesorado de Danza con Orientación en Danza Contemporánea',
     'https://isfda-sfe.infd.edu.ar/sitio/profesorado-de-danzas-contemporaneas/',
     disenos_santa_fe.plan_tablas_html_por_anio, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ en\\ Artes\\ N°\\ 5074\\ Gral\\.\\ Manuel\\ Belgrano)$'),
    ('Santa Fe', 'Profesorado de Música',
     'https://isfda-sfe.infd.edu.ar/sitio/profesorado-de-musica/',
     disenos_santa_fe.plan_tablas_html_por_anio, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ en\\ Artes\\ N°\\ 5074\\ Gral\\.\\ Manuel\\ Belgrano)$'),
    ('Santa Fe', 'Profesorado de Artes Visuales',
     'https://isfda-sfe.infd.edu.ar/sitio/profesorado-de-artes-visuales/',
     disenos_santa_fe.plan_tablas_html_por_anio, '^(?:Instituto\\ Superior\\ de\\ Formación\\ Docente\\ en\\ Artes\\ N°\\ 5074\\ Gral\\.\\ Manuel\\ Belgrano)$'),
    ('Santa Fe', 'Tecnicatura Superior en Soporte de Infraestructura de Técnología de la Información',
     'https://www.comercio.edu.ar/wp-content/uploads/2018/08/Tecnico-Superior-Soporte-de-infraestructura-de-tecnología-de-la-informacion-version-8-FINAL-2016-1.pdf',
     disenos_santa_fe.plan_tabla_anio_regimen_sfe, ''),
    ('Santa Fe', 'Tecnicatura Superior en Mecatrónica',
     'http://www.ips.edu.ar/wp-content/uploads/2018/05/TUM.pdf',
     disenos_santa_fe.plan_ips_codificado, '^(?:Instituto\\ Politécnico\\ Instituto\\ Politécnico\\ Superior\\ General\\ San\\ Martín)$'),
    ('Santa Fe', 'Tecnicatura Superior en Óptica y Contactología',
     'http://www.ips.edu.ar/wp-content/uploads/2018/07/TUOC.pdf',
     disenos_santa_fe.plan_ips_codificado, '^(?:Instituto\\ Politécnico\\ Instituto\\ Politécnico\\ Superior\\ General\\ San\\ Martín)$'),
    ('Santa Fe', 'Tecnicatura Superior en Comercialización',
     'https://www.issp.edu.ar/PlanTSC.pdf',
     disenos_santa_fe.plan_issp, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Particular\\ Incorporada\\ \\(I\\.S\\.P\\.I\\.\\)\\ San\\ Pablo)$'),
    ('Santa Fe', 'Tecnicatura Superior en Robótica',
     'https://www.issp.edu.ar/PlanTSR.pdf',
     disenos_santa_fe.plan_issp, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Particular\\ Incorporada\\ \\(I\\.S\\.P\\.I\\.\\)\\ San\\ Pablo)$'),
    ('Ciudad Autónoma de Buenos Aires', 'Tecnicatura Superior en Higiene y Seguridad en el Trabajo',
     'https://www.ias.org.ar/wp-content/uploads/2024/05/TSH-Presencial-724x1024.png',
     disenos_santa_fe.plan_ias_higiene_y_seguridad, '^(?:Instituto\\ Privado\\ Escuela\\ Superior\\ de\\ Seguridad\\ e\\ Higiene\\ Industrial)$'),
    ('Ciudad Autónoma de Buenos Aires', 'Tecnicatura Superior en Administración de Recursos Humanos',
     'https://www.ias.org.ar/wp-content/uploads/2022/08/RRHH-Presencial-724x1024.png',
     disenos_santa_fe.plan_ias_recursos_humanos, '^(?:Instituto\\ Privado\\ Escuela\\ Superior\\ de\\ Seguridad\\ e\\ Higiene\\ Industrial)$'),
    ('Ciudad Autónoma de Buenos Aires', 'Tecnicatura Superior en Gestión Ambiental',
     'https://www.ias.org.ar/wp-content/uploads/2022/09/GA-2021-Presencial-724x1024.png',
     disenos_santa_fe.plan_ias_gestion_ambiental, '^(?:Instituto\\ Privado\\ Escuela\\ Superior\\ de\\ Seguridad\\ e\\ Higiene\\ Industrial)$'),
    # The same institutes list the career twice, with and without the orientation; their only Educación Especial
    # orientation is Discapacidad Intelectual (the other orientations are ISP 8's and ISP 16's), so the plain row is that plan.
    ('Santa Fe', 'Profesorado de Educación Especial',
     'https://isp2-sfe.infd.edu.ar/sitio/wp-content/uploads/sitio/PLAN_DE_ESTUDIOSDISCAPACITADOS_INTELECTUALES.pdf',
     disenos_noa.plan_santa_fe_horas,
     '^(?:Instituto\\ Superior\\ de\\ Profesorado\\ N°\\ 2\\ Dr\\.\\ Joaquin\\ V\\.\\ Gonzalez|Instituto\\ Superior\\ de\\ Profesorado\\ N°\\ 5\\ Perito\\ Francisco\\ Moreno|Instituto\\ de\\ Educación\\ Superior\\ N°\\ 7\\ Brigadier\\ Estanislao\\ Lopez)$'),
    ('Santa Fe', 'Profesorado de Educación Especial con orientación en Sordos e Hipoacúsicos',
     'https://isp16-sfe.infd.edu.ar/sitio/plan-de-estudios-3/',
     disenos_santa_fe.plan_isp16_sordos, '^(?:Instituto\\ Superior\\ de\\ Profesorado\\ N°\\ 16\\ Dr\\.\\ Bernardo\\ A\\.\\ Houssay)$'),
    ('Santa Fe', 'Profesorado de Educación Especial Orientación en Ciegos y Disminuidos Visuales',
     'https://isp16-sfe.infd.edu.ar/sitio/plan-de-estudios-7/',
     disenos_santa_fe.plan_isp16_ciegos, '^(?:Instituto\\ Superior\\ de\\ Profesorado\\ N°\\ 16\\ Dr\\.\\ Bernardo\\ A\\.\\ Houssay)$'),
    ('Santa Fe', 'Profesorado de Educación Especial Orientación en Ciegos y Disminuidos Visuales',
     'https://www.ispbrown.edu.ar/portal/index.php/profesorado-de-educacion-especial-con-orientacion-en-ciegos-y-disminuidos-visuales',
     disenos_santa_fe.plan_ispbrown_numerado, '^(?:Instituto\\ Superior\\ de\\ Profesorado\\ N°\\ 8\\ Alte\\.\\ Guillermo\\ Brown)$'),
    ('Santa Fe', 'Tecnicatura Superior en Higiene y Seguridad en el Trabajo',
     'https://isp19-sfe.infd.edu.ar/sitio/tec-higiene/',
     disenos_santa_fe.plan_isp19_columnas, '^(?:Instituto\\ Superior\\ de\\ Profesorado\\ N°\\ 19\\ Raquel\\ Cane)$'),
    ('Ciudad Autónoma de Buenos Aires', 'Tecnicatura Superior en Hotelería',
     'https://institutoiea.edu.ar/carreras/hoteleria',
     disenos_santa_fe.plan_iea_ciudad, '^(?:Instituto\\ Privado\\ Educativo\\ Argentino)$'),
    ('Buenos Aires', 'Tecnicatura Superior en Mecánica Liviana',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Mec%C3%A1nica%20Liviana%20-%20Res.%206248_03%20y%20Anexos.pdf',
     disenos_santa_fe.plan_pba_mecanica_liviana, ''),
    ('Santa Fe', 'Tecnicatura Superior en Gestión Industrial',
     'https://itec-elmolino.edu.ar/wp-content/uploads/2017/12/plan_de_estudio-tec_sup_gestion_industrial.pdf',
     disenos_santa_fe.plan_molino_gestion_industrial, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Particular\\ Incorporada\\ \\(I\\.S\\.P\\.I\\.\\)\\ el\\ Molino)$'),
    ('Santa Fe', 'Tecnicatura Superior en Mantenimiento Industrial',
     'https://itec-elmolino.edu.ar/wp-content/uploads/2017/12/plan_de_estudio-tec_sup_mantenimiento_industrial.pdf',
     disenos_santa_fe.plan_molino_mantenimiento_industrial, '^(?:Instituto\\ de\\ Educación\\ Superior\\ Particular\\ Incorporada\\ \\(I\\.S\\.P\\.I\\.\\)\\ el\\ Molino)$'),
    ('Santa Fe', 'Tecnicatura Superior en Construcciones',
     'http://www.ips.edu.ar/wp-content/uploads/2020/07/Plan-de-estudio-Técnico-Universitario-en-Construcciones.pdf',
     disenos_santa_fe.plan_ips_construcciones, '^(?:Instituto\\ Politécnico\\ Instituto\\ Politécnico\\ Superior\\ General\\ San\\ Martín)$'),
    ('Santa Fe', 'Profesorado de Francés',
     'https://www.ispbrown.edu.ar/portal/images/documentos/ProfesoradoFrances/PlandeEstudiosFrancesISP8.pdf',
     disenos_santa_fe.plan_ispbrown_frances, '^(?:Instituto\\ Superior\\ de\\ Profesorado\\ N°\\ 8\\ Alte\\.\\ Guillermo\\ Brown)$'),
    ('Buenos Aires', 'Tecnicatura Superior en Material Rodante Ferroviario',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Material%20Rodante%20Ferroviario%20-%20Res.%20224_16%20y%20Anexos.pdf',
     disenos_santa_fe.plan_pba_material_rodante, ''),
    ('Buenos Aires', 'Tecnicatura Superior en Fonoaudiología',
     'https://isfd18-bue.infd.edu.ar/sitio/wp-content/uploads/2021/03/3119-15-Fonoaudiolog%C3%ADa.pdf',
     disenos_santa_fe.plan_pba_fonoaudiologia, ''),
    ('Buenos Aires', 'Tecnicatura Superior en Gestión Ambiental y Salud',
     'https://abc.gob.ar/secretarias/sites/default/files/2021-06/TS%20en%20Gesti%C3%B3n%20Ambiental%20y%20Salud%20-%20Res.%20442_08_0.pdf',
     disenos_santa_fe.plan_pba_gestion_ambiental_y_salud, ''),
]


# Round 5: Buenos Aires technical and art designs, Santa Fe and the City.
DE_ALGUNOS_INSTITUTOS += [
    ('Buenos Aires', 'Tecnicatura Superior en Energía Eléctica con Orientación en Transporte y Distribucción de Electricidad',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Energia%20Electrica%20con%20Orientacion%20en%20Transporte%20y%20Distr%20de%20Elect%20-%20Res.%204973-19%20y%20Anexos.pdf',
     con_titulo(disenos_ronda5.plan_pba_tecnicatura_limpia, 'Tecnicatura Superior en Energía Eléctrica con Orientación en Transporte y Distribución de Electricidad', None), ''),
    ('Buenos Aires', 'Tecnicatura Superior en Energía con Orientación en Digitalización',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Energia%20Electrica%20con%20Orientacion%20en%20Digitalizacion%20-%20Res%206759-19%20y%20Anexos.pdf',
     con_titulo(disenos_ronda5.plan_pba_tecnicatura_limpia, 'Tecnicatura Superior en Energía Eléctrica con Orientación en Digitalización', None), ''),
    ('Buenos Aires', 'Tecnicatura Superior en Estadística en Salud',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Estad%C3%ADsticas%20en%20Salud%20-%20Res.%201559-08%20y%20Anexos.pdf',
     con_titulo(disenos_ronda5.plan_pba_tecnicatura_limpia, 'Tecnicatura Superior en Estadísticas en Salud', None), ''),
    ('Buenos Aires', 'Tecnicatura Superior en Instalación y Mantenimiento de Sistemas de Cómputos',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Instalac.%20y%20Matenim.%20de%20Sist.%20C%C3%B3mputos%20-%20Res%20780-04%20y%20Anexos.pdf',
     disenos_ronda5.plan_pba_tecnicatura_limpia, ''),
    ('Buenos Aires', 'Técnico/a en Salud Comunitaria',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Salud%20Comunitaria%20-%20Res.%203784-22%20y%20Anexos.pdf',
     con_titulo(disenos_ronda5.plan_pba_tecnicatura_limpia, 'Tecnicatura Superior en Salud Comunitaria', None), ''),
    ('Buenos Aires', 'Tecnicatura Superior en Operación Técnica de Estudios de Radio y Tv (con Orientación Estudio de Radio)',
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Op.%20T%C3%A9c.%20de%20Estudio%20de%20Radio%20y%20Televisi%C3%B3n%20con%20Orient.%20en%20Estudio%20de%20Radio-%20Res.%202576_07%20y%20Anexos.pdf',
     con_titulo(disenos_ronda5.plan_pba_tecnicatura_limpia, 'Tecnicatura Superior en Operación Técnica de Estudio de Radio y Televisión con Orientación en Estudio de Radio', None), ''),
    ('Buenos Aires', 'Profesorado de Teatro',
     'https://abc.gob.ar/secretarias/sites/default/files/2025-12/Resoluci%C3%B3n%20175_11%20PROFESORADO%20DE%20TEATRO_0.pdf',
     con_titulo(disenos_ronda5.plan_pba_artistica, 'Profesorado de Teatro', None), ''),
    ('Buenos Aires', 'Profesorado de Música con Orientación en Educación Musical',
     'https://abc.gob.ar/secretarias/sites/default/files/2025-12/Resoluci%C3%B3n%20DGCYE%20855_%2011.pdf',
     con_titulo(disenos_ronda5.plan_pba_musica_educacion_musical, 'Profesorado de Música con Orientación en Educación Musical', None), ''),
    ('Santa Fe', 'Tecnicatura Superior en Administración de Empresas',
     'https://isp2-sfe.infd.edu.ar/sitio/wp-content/uploads/2023/03/Tecnico-Sup-en-Adm-de-Empresas.pdf',
     con_titulo(disenos_ronda5.plan_sfe_administracion_de_empresas, 'Técnico Superior en Administración de Empresas', 4), ''),
    ('Ciudad Autónoma de Buenos Aires', 'Tecnicatura Superior en Relaciones Públicas',
     'https://documentosboletinoficial.buenosaires.gob.ar/publico/PE-RES-MEDGC-MEDGC-45-23-ANX.pdf',
     disenos_ronda5.plan_caba_secuencia_tabla, '^(?:Instituto\\ Privado\\ Fundación\\ Altos\\ Estudios\\ en\\ Ciencias\\ Comerciales)$'),
]


# Chaco: an institute's own plan.
DE_ALGUNOS_INSTITUTOS += [
    ('Chaco', 'Tecnicatura Superior en Desarrollo de Software',
     'https://inscastelli-cha.infd.edu.ar/sitio/wp-content/uploads/2019/07/DC-Tecnicatura-Superior-en-Desarrollo-de-Software.pdf',
     disenos_chaco.plan_estructura_curricular_numerada, '^(?:Ues\\ de\\ el\\ Sauzalito\\ del\\ Ies\\ René\\ Favaloro)$'),
]


# Provincial designs of the north-west and Santa Fe.
_DEL_NORTE = [
    ('Catamarca', 'Profesorado de Lengua y Literatura',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ-2015_Profesorado_de_Educ_Secundaria_en_Lengua_y_Literatura.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Historia',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_de_Historia_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Matemática',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ-2015_Profesorado_de_Educ_Secundaria_en_Matematica.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Geografía',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Geografia_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Biología',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_en_Biologia_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Física',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ-2015_Profesorado_de_Educ_Secundaria_en_Fisica.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Química',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_en_Quimica_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Artes Visuales',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Artes_Visuales_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_curso),
    ('Catamarca', 'Profesorado de Ciencia Política',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Ciencia_Politica_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Educación Tecnológica',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Educacion_Tecnologica_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_curso),
    ('Catamarca', 'Profesorado de Teatro',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Teatro_-_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Danza',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Danza_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Expresión Corporal',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Expresion_Corporal_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Catamarca', 'Profesorado de Educación Física',
     'https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_Educacion_Fisica_2014_Final.pdf',
     disenos_noa.plan_catamarca_por_campo),
    ('Tucumán', 'Profesorado de Matemática',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1422-_Profesorado_de_Educacion_Secundaria_en_Matematica.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Lengua y Literatura',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1421_-_Profesorado_de_Educacion_Secundaria_en_Lengua__y.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Historia',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1418_-_Profesorado_de_Educacion_Secundaria_en_Historia.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Biología',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1423-_Profesorado_de_Educacion_Secundaria_en_Biologia.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Economía',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1420_-_Profesorado_de_Educacion_Secundario_en_Economia.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Geografía',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1419_-_Profesorado_de_Educacion_Secundaria_en_Geografia.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Informática',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1432_-_Profesorado_de_Educacion_Secundaria_en_Informati.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Química',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1430_-_Profesorado_de_Educacion_Secundaria_en_Quimica.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Filosofía',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1431_-_Profesorado_de_Educacion_Secundaria_en_Filosofia.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Educación Tecnológica',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1429_-_Profesorado_de_Educacion_Tecnologica.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Psicología',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1427_-_Profesorado_de_Educacion_Secundaria_en_Psicologi.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Ciencias Sagradas',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1428_-_Profesorado_de_Ciencias_Sagradas.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Tucumán', 'Profesorado de Ciencia Política',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1426-_Profesorado_de_Educacion_Secundaria_en_Ciencia_Po.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
    ('Salta', 'Profesorado de Educación Secundaria en Historia',
     'https://isfd6015-sal.infd.edu.ar/sitio/wp-content/uploads/sitio/estCURRpHistoria.pdf',
     disenos_noa.plan_salta_estructura),
    ('Salta', 'Profesorado de Educación Primaria con Orientación en Educación Intercultural Bilingüe',
     'https://dges-sal.infd.edu.ar/sitio/wp-content/uploads/2018/07/Profesorado_Intercultural__Bil_de_Educ_Primaria.pdf',
     disenos_noa.plan_salta_tablas),
    ('Salta', 'Profesorado de Teatro',
     'https://dges-sal.infd.edu.ar/sitio/wp-content/uploads/2018/07/Profesorado_de_Teatro.pdf',
     disenos_noa.plan_salta_tablas),
    ('Tucumán', 'Profesorado de Inglés',
     'https://des-tuc.infd.edu.ar/sitio/wp-content/uploads/sitio/Res._1424-_Profesorado_de_Ingles.pdf',
     disenos_noa.plan_tucuman_numerado),
    ('Santa Fe', 'Profesorado de Educación Especial con Orientación en Discapacidad Intelectual',
     'https://isp2-sfe.infd.edu.ar/sitio/wp-content/uploads/sitio/PLAN_DE_ESTUDIOSDISCAPACITADOS_INTELECTUALES.pdf',
     disenos_noa.plan_santa_fe_horas),
    ('Santiago del Estero', 'Profesorado de Filosofía',
     'https://elmayor-sgo.infd.edu.ar/sitio/wp-content/uploads/sitio/Profesorado_de_Educacion_Secundaria_en_Filosofia_Res_2272-14.pdf',
     disenos_noa.plan_tablas_por_anio_y_formato),
]


def _registrar_los_hallados() -> None:
    DISENOS.setdefault("Buenos Aires", {})["Analista de Sistemas"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Analisis%20de%20Sistemas%20-%20Res.%206790-19%20y%20Anexos.pdf",
        disenos_pba.plan_pba_modulos_rotulados_ocr)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Instrumentación Quirúrgica"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Instrumentaci%C3%B3n%20Quir%C3%BArgica%20-%20Res.%205620-2019%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Ciencia de Datos e Inteligencia Artificial"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Ciencia%20de%20Datos%20e%20IA%20-%20Res%202730-22%20Res.%205748-23%20y%20Res.%206189-25%20y%20Anexos.pdf",
        planes_sitios.plan_pba_tabla_numerada)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Prácticas Deportivas"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Practicas%20Deportivas%20-%20Res.%202786_20%20Res.%206340_25%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Bibliotecaria/O de Instituciones Educativas"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Bibliotecolog%C3%ADa%20de%20Instituciones%20Educativas%20-%20Res.%205498-23%20y%20Res.%204021-24%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Automatización y Control"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Automatizaci%C3%B3n%20y%20Control%20-%20Res.%203108-15%20y%20Res.%20247-16%20y%20Anexos.pdf",
        disenos_pba.plan_pba_cuadros_ocr)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Administración Financiera"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Administracion%20Financiera%20-%20Res.%20456-23%20y%20Res%206339-25%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Protésico Dental de Laboratorio"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Protesico%20-%20Reso%204219_23%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Internet de las Cosas y Sistemas Embebidos"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Internet%20de%20las%20cosas%20y%20sist%20-%20Res.%203780-22%20y%20Anexos.pdf",
        disenos_pba.plan_pba_modulos_numerados)
    DISENOS.setdefault("Buenos Aires", {})["Analista Programador en Desarrollo de Aplicaciones"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20An%C3%A1lisis%2C%20Desarrollo%20y%20Programaci%C3%B3n%20de%20Aplicaciones%20-%20Res.%206175-03%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Interpretación y Traducción de Lengua de Señas Argentina-Español"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Lengua%20Se%C3%B1as%20-%20Res.%204218_23%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Agroecología"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Agroecolog%C3%ADa%20-%20Res.%203796-22%20y%20Res.%206177-25%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Análisis de Sistemas"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Analisis%20de%20Sistemas%20-%20Res.%206790-19%20y%20Anexos.pdf",
        disenos_pba.plan_pba_modulos_rotulados_ocr)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Tecnología en Salud con Especialidad en Hemoterapia"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Hemoterapia%20-%20Res.%201789_09%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Salud con Especialidad en Hemoterapia"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Hemoterapia%20-%20Res.%201789_09%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Tecnología en Salud con Especialidad en Esterilización"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Esterilizaci%C3%B3n%20-%20Res.%20530_09%20y%20Anexos.pdf",
        planes_sitios.plan_pba_tecnicatura)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Ceremonial y Protocolo"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Ceremonial%20y%20Protocolo%20-%20Res.%201623_04%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Diseño, Imagen y Sonido"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Dise%C3%B1o%2C%20Imagen%20y%20Sonido%20-%20Res.%20845_05%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Diseño Industrial"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Dise%C3%B1o%20Industrial%20-%20Res.%203803_06%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Construcción Sustentable"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Construccion%20Sustentable%20-%20Res.%203782-22%20y%20Res.%206187-25%20y%20Anexos.pdf",
        disenos_pba.plan_pba_modulos_numerados)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Mantemiento de Automotores Híbridos y Eléctricos"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Mantenimiento%20de%20Automotores%20Hibridos%20y%20Elect%20-%203785-22%20y%20Anexos.pdf",
        disenos_pba.plan_pba_modulos_numerados)
    DISENOS.setdefault("Buenos Aires", {})["Tecnicatura Superior en Gestión Industrial"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Gesti%C3%B3n%20Industrial%20-%20Res.%203745-22%20y%20Anexos.pdf",
        disenos_pba.plan_pba_modulos_numerados)
    DISENOS.setdefault("Buenos Aires", {})["Bibliotecario de Instituciones Educativas"] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Bibliotecolog%C3%ADa%20de%20Instituciones%20Educativas%20-%20Res.%205498-23%20y%20Res.%204021-24%20y%20Anexos.pdf",
        disenos_pba.plan_pba_celdas_sobre_horas)
    DISENOS.setdefault("Santa Fe", {})["Profesorado de Educación Física"] = (
        "https://isp4-sfe.infd.edu.ar/sitio/wp-content/uploads/2022/02/Diseno-Ed_Fisica.pdf",
        planes_sitios.plan_tablas_pdf_con_titulo)
    DISENOS.setdefault("Santa Fe", {})["Tecnicatura Superior en Desarrollo de Software"] = (
        "https://isp6-sfe.infd.edu.ar/sitio/wp-content/uploads/sitio/Anexo_I-Res_2120-16_TS_en_Desarrollo_de_Software.pdf",
        disenos_litoral.plan_software_santa_fe)
    DISENOS.setdefault("Santa Fe", {})["Tecnicatura Superior en Enfermería"] = (
        "https://isp2-sfe.infd.edu.ar/sitio/wp-content/uploads/2023/03/Diseno-curricular-TS-Enfermeria-20170093MSAL-2487ME.pdf",
        disenos_litoral.plan_enfermeria_santa_fe)
    DISENOS.setdefault("Santa Fe", {})["Tecnicatura Superior en Logística"] = (
        "https://isp22-sfe.infd.edu.ar/sitio/wp-content/uploads/2020/03/Dise\u00f1o-Logistica-2016_Res_377-16_-_Logistica.pdf",
        disenos_litoral.plan_logistica_santa_fe)
    DISENOS.setdefault("Entre Ríos", {})["Tecnicatura Superior en Enfermería"] = (
        "https://des-ers.infd.edu.ar/sitio/wp-content/uploads/2021/09/0620-15-CGE-Aprueba-Diseno-Curricular-Tecnicatura-Sup.-en-Enfermeria.pdf",
        disenos_litoral.plan_enfermeria_entre_rios)
    DISENOS.setdefault("Entre Ríos", {})["Profesorado de Educación Física"] = (
        "https://des-ers.infd.edu.ar/sitio/wp-content/uploads/sitio/0979-17_CGE_Aprueba_Disen_o_Curricular_Profesorado_de_Educacion_Fisica.pdf",
        disenos_litoral.plan_educacion_fisica_entre_rios)
    DISENOS.setdefault("Entre Ríos", {})["Profesorado de Música"] = (
        "https://des-ers.infd.edu.ar/sitio/wp-content/uploads/sitio/5786-17_CGE_Modifica_Disen_o_Curricular_de_la_Carrera_-Profesorado_de_Musica_con_Orientacion_Musical-.pdf",
        disenos_litoral.plan_musica_entre_rios)
    DISENOS.setdefault("Entre Ríos", {})["Profesorado de Artes Visuales"] = (
        "https://des-ers.infd.edu.ar/sitio/wp-content/uploads/sitio/5732-17_CGE_Modifica_Disen_o_Curricular_de_la_Carrera_-Profesorado_de_Artes_Visuales-.pdf",
        disenos_litoral.plan_artes_visuales_entre_rios)
    DISENOS.setdefault("Entre Ríos", {})["Tecnicatura Superior en Administración de Empresas"] = (
        "https://des-ers.infd.edu.ar/sitio/wp-content/uploads/2021/09/0834-15-CGE-Aprueba-Diseno-Curricular-de-Tecnicatura-Sup.-en-Administracion-de-Empresas.pdf",
        disenos_litoral.plan_administracion_entre_rios)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Lengua y Literatura"] = (
        "https://ies9023-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/12/RESOL-2023-6869-DGE-Profesorado-de-de-Educacion-Secundaria-en-Lengua-y-Literatura-.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Educación Especial con Orientación en Discapacidad Intelectual"] = (
        "https://ens9002-infd.mendoza.edu.ar/sitio/wp-content/uploads/2024/02/ANEXO-Profesorado-de-Educacion-Especial-con-Orientacion-en-Discapacidad-Intelectual.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Química"] = (
        "https://ens9002-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/03/ANEXO-DCP-Profesorado-de-Educacion-Secundaria-en-Quimica.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Biología"] = (
        "https://ens9002-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/03/ANEXO-DCP-Profesorado-de-Educacion-Secundaria-en-Biologia.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Física"] = (
        "https://ens9002-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/03/ANEXO-DCP-Prof.-de-Educacion-Secundaria-en-Fisica.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Artes Visuales"] = (
        "https://ens9002-infd.mendoza.edu.ar/sitio/wp-content/uploads/2025/04/ANEXO-Profesorado-de-Artes-visuales.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Filosofía"] = (
        "https://delrosario-infd.mendoza.edu.ar/sitio/wp-content/uploads/2026/09/Profesorado-de-Educacion-Secundaria-en-Filosofia-67-DGE-2025.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Mendoza", {})["Tecnicatura Superior en Enfermería"] = (
        "https://ies9023-infd.mendoza.edu.ar/sitio/wp-content/uploads/2026/04/ANEXO-RESOL-2024-6679-E-GDEMZA-DGE-Plan-de-estudio-para-la-carrera-de-Enfermero-a-Profesional.pdf",
        disenos_litoral.plan_enfermeria_mendoza)
    DISENOS.setdefault("Mendoza", {})["Profesorado de Matemática"] = (
        "https://ens9002-infd.mendoza.edu.ar/sitio/wp-content/uploads/2024/02/ANEXO-Profesorado-de-Educacion-Secundaria-en-Matematica.pdf",
        disenos_litoral.plan_fichas_mendoza)
    DISENOS.setdefault("Chaco", {})["Profesorado de Biología"] = (
        "https://insquitilipi-cha.infd.edu.ar/sitio/wp-content/uploads/2025/03/RESOLUCION-06570-14-DISENO-CURRICULAR-BIOLOGIA.pdf",
        disenos_litoral.plan_fichas_chaco)
    DISENOS.setdefault("Chaco", {})["Profesorado de Física"] = (
        "https://isfdsarmiento-cha.infd.edu.ar/sitio/wp-content/uploads/2022/03/Disenio_Profesorado_de_FISICA.pdf",
        disenos_litoral.plan_fichas_chaco)
    DISENOS.setdefault("Chaco", {})["Profesorado de Inglés"] = (
        "https://ispmantovani-cha.infd.edu.ar/sitio/wp-content/uploads/sitio/DISEN_O_CHACO.Profesorado_de_Ingles._4_an_os.Version__final-final.pdf",
        disenos_litoral.plan_ingles_chaco)
    DISENOS.setdefault("Corrientes", {})["Tecnicatura Superior en Desarrollo de Software"] = (
        "https://ifdferreyra-crr.infd.edu.ar/sitio/wp-content/uploads/2023/05/DISENO-T.S.-DESARROLLO-DE-SOFTWARE.pdf",
        disenos_litoral.plan_cuatrimestres_corrientes)
    DISENOS.setdefault("Corrientes", {})["Profesorado de Biología"] = (
        "https://cedoc.infd.edu.ar/wp-content/uploads/2020/01/Corrientes_Biologia_completo.pdf",
        disenos_santa_fe.plan_corrientes_biologia)
    DISENOS.setdefault("Corrientes", {})["Profesorado de Inglés"] = (
        "https://iscontte-crr.infd.edu.ar/sitio/wp-content/uploads/sitio/ProfesoradoIngles.pdf",
        disenos_litoral.plan_numeradas_corrientes)
    DISENOS.setdefault("Corrientes", {})["Profesorado de Educación Especial con Orientación en Discapacidad Intelectual"] = (
        "https://isfdsabato-crr.infd.edu.ar/sitio/wp-content/uploads/2020/03/ProfesoradoEspecialIntelectual.pdf",
        disenos_litoral.plan_tabla_especial_corrientes)
    DISENOS.setdefault("Corrientes", {})["Profesorado de Lengua y Literatura"] = (
        "https://ifdpujol-crr.infd.edu.ar/sitio/wp-content/uploads/sitio/DisCurricular-LenguaLiteratura-Res-4659-2015.pdf",
        disenos_litoral.plan_lengua_corrientes)
    DISENOS.setdefault("Corrientes", {})["Profesorado de Matemática"] = (
        "https://ifdpujol-crr.infd.edu.ar/sitio/wp-content/uploads/sitio/DisCurricular-Matematica-Res-4658-2015.pdf",
        disenos_litoral.plan_matematica_corrientes)
    DISENOS.setdefault("Corrientes", {})["Profesorado de Informática"] = (
        "https://ifdpujol-crr.infd.edu.ar/sitio/wp-content/uploads/sitio/DisCurricular-Informatica-Res-4711-2015.pdf",
        disenos_litoral.plan_informatica_corrientes)
    DISENOS.setdefault("Misiones", {})["Profesorado de Educación Primaria"] = (
        "https://ens13-mis.infd.edu.ar/sitio/wp-content/uploads/2020/03/DCJ-Primaria_2014_08_14.pdf",
        disenos_litoral.plan_fichas_misiones)
    DISENOS.setdefault("Formosa", {})["Profesorado de Biología"] = (
        "https://des-for.infd.edu.ar/sitio/wp-content/uploads/sitio/DCJ_BIOLOGIA.pdf",
        disenos_litoral.plan_formosa)
    DISENOS.setdefault("Jujuy", {})["Profesorado de Inglés"] = (
        "https://ifdc10-juj.infd.edu.ar/sitio/wp-content/uploads/2018/07/DC-INGLES-uvf-2015.pdf",
        disenos_litoral.plan_anio_academico_jujuy)
    DISENOS.setdefault("Jujuy", {})["Profesorado de Educación Inicial"] = (
        "https://des-juj.infd.edu.ar/sitio/wp-content/uploads/sitio/ANEXO_DC_EDUC_INICIAL.pdf",
        planes_sitios.plan_estructura_jujuy)


_registrar_los_hallados()
for _provincia, _carrera, _url, _lector in _DEL_NORTE:
    DISENOS.setdefault(_provincia, {}).setdefault(_carrera, (_url, _lector))

# A career the institutes name their own way is checked as the title its design carries (a tecnicatura's years).
_TITULO_DEL_DISENO: dict[str, str] = {
    "Analista de Sistemas": "Tecnicatura Superior en Análisis de Sistemas",
    "Bibliotecaria/O de Instituciones Educativas": "Tecnicatura Superior en Bibliotecología de Instituciones Educativas",
    "Analista Programador en Desarrollo de Aplicaciones": "Tecnicatura Superior en Análisis, Desarrollo y Programación de Aplicaciones",
    "Bibliotecario de Instituciones Educativas": "Tecnicatura Superior en Bibliotecología de Instituciones Educativas"
}


def _mismo_nombre(a: str, b: str) -> bool:
    """The same career, whether its name says "Profesorado de" or
    "Profesorado en" ("Profesorado en Educación Primaria")."""
    def clave(nombre: str) -> str:
        # ... or "Educación Nivel Inicial", as the INFoD names it.
        nombre = re.sub(r"^Profesorado en ", "Profesorado de ", nombre)
        # An institute's "Enfermería" is the province's "Tecnicatura Superior en Enfermería".
        nombre = re.sub(r"^Tecnicatura (?:Superior |Universitaria )?(?:en|de) ", "", nombre)
        return re.sub(r"\bEducación Nivel Inicial$", "Educación Inicial", nombre).lower()
    return clave(a) == clave(b)


# Titles and lengths of the designs of Santa Fe, Buenos Aires and the City read from institutes' careers.
_TITULO_DEL_DISENO.update({'Profesorado de Danza con Orientación en Danza Contemporánea': 'Profesorado de Danza con orientación en Danza Contemporánea', 'Tecnicatura Superior en Soporte de Infraestructura de Técnología de la Información': 'Tecnicatura Superior en Soporte de Infraestructura de Tecnología de la Información', 'Profesorado de Educación Especial Orientación en Ciegos y Disminuidos Visuales': 'Profesorado de Educación Especial con Orientación en Ciegos y Disminuidos Visuales'})
_ANIOS_DE_TECNICATURA.update({'Tecnicatura Superior en Óptica y Contactología': 4, 'Tecnicatura Superior en Material Rodante Ferroviario': 2, 'Tecnicatura Superior en Fonoaudiología': 4})


# Santa Fe titles its design "en Ciencias de la Administración"; the offers call it "Profesorado de Administración" (the same
# career, decided by the person).
DE_ALGUNOS_INSTITUTOS += [
    ("Santa Fe", "Profesorado de Administración",
     "https://ens46-sfe.infd.edu.ar/sitio/wp-content/uploads/2018/10/RM_2090-_15_ANEXO_ANEXO_III_Administracion.pdf",
     planes_sitios.plan_formato_ubicacion, ""),
]
_TITULO_DEL_DISENO["Profesorado de Administración"] = "Profesorado de Educación Secundaria en Ciencias de la Administración"


# Buenos Aires designs transcribed from faint scans, taken only when the verifier's reading says every name.
DE_ALGUNOS_INSTITUTOS += [
    ("Buenos Aires", "Tecnicatura Superior en Periodismo",
     'https://abc.gob.ar/secretarias/sites/default/files/2021-06/TS%20en%20Periodismo%20-%20Res.%20505_13_compressed.pdf',
     disenos_santa_fe.plan_pba_periodismo, ""),
    ("Buenos Aires", "Tecnicatura Superior en Comunicación Social para el Desarrollo",
     'https://abc.gob.ar/secretarias/sites/default/files/2026-06/DC%20Tecnicatura%20Superior%20en%20Comunicaci%C3%B3n%20Social%20para%20el%20Desarrollo-%20Res.%204998_10%20y%20Anexos.pdf',
     disenos_santa_fe.plan_pba_comunicacion_social_desarrollo, ""),
    # Res. 3650/00: the verifier's OCR says 24 of its 26 names; taken anyway on the user's yes (2026-12-23), the
    # transcription read against the scan's picture.
    ("Buenos Aires", "Tecnicatura Superior en Mantenimiento Industrial",
     'https://abc.gob.ar/secretarias/sites/default/files/2021-06/TS%20en%20Mantenimiento%20Industrial%20-%20Res.%203650_00_compressed.pdf',
     disenos_santa_fe.plan_pba_mantenimiento_industrial, ""),
]


# Entre Ríos's Special Education design, for every institute of the province that gives the career.
DE_ALGUNOS_INSTITUTOS += [
    ("Entre Ríos", "Profesorado de Educación Especial",
     "https://ischajari-ers.infd.edu.ar/sitio/plan-de-estudios-especial/", disenos_santa_fe.plan_ers_especial, ""),
    # Santiago del Estero's jurisdictional design of the rural orientation, as ISFD 1 publishes it (a picture per year).
    ("Santiago del Estero", "Profesorado de Educación Primaria con orientación en Educación Rural",
     "https://isfd1-sgo.infd.edu.ar/sitio/plan-de-est-orient-ruralidad/", disenos_santa_fe.plan_sgo_primaria_rural, ""),
    # Its Inglés teaching degree: ISFD 1's plan (a picture per year) for ISFD 1 only, and the private San José's own plan,
    # which differs (Teología, split units), for San José; the other institutes publish none. ISFD 1's pictures are
    # small and the verifier's OCR reads too few of their names: that one waits for the user's acceptance.
    ("Santiago del Estero", "Profesorado de Inglés",
     "https://isfd1-sgo.infd.edu.ar/sitio/plan-de-estudios/", disenos_santa_fe.plan_sgo_ingles_isfd1,
     r"^Instituto Superior de Formación Docente N° 1$"),
    ("Santiago del Estero", "Profesorado de Inglés",
     "https://isanjose-sgo.infd.edu.ar/sitio/plan-de-estudios-2/", disenos_santa_fe.plan_sgo_ingles_san_jose,
     r"^Instituto San José Ll-2$"),
]


# Santiago del Estero's jurisdictional design of the Historia teaching degree (DCJ), as ISFD 1 publishes it.
DISENOS.setdefault("Santiago del Estero", {})["Profesorado de Historia"] = (
    "https://isfdc1-sgo.infd.edu.ar/sitio/dcj-historia/upload/DISEN_O_CURRICULAR_HISTORIA_version_borrador.pdf",
    disenos_santa_fe.plan_santiago_historia)

# Santiago del Estero's Geografía teaching degree (Res. 1265/13), as ISFD N° 3 of Fernández publishes its structure.
DISENOS.setdefault("Santiago del Estero", {})["Profesorado de Geografía"] = (
    "https://ifd3-sgo.infd.edu.ar/sitio/wp-content/uploads/2020/02/Taller-Proped%C3%A9utico-2020-GEOGRAFIA.pdf",
    disenos_santa_fe.plan_santiago_geografia)

# Santiago del Estero's Economía teaching degree: the jurisdictional design as the DES publishes it (2014).
DISENOS.setdefault("Santiago del Estero", {})["Profesorado de Economía"] = (
    "https://des-sgo.infd.edu.ar/sitio/upload/Prof._Econom%EDa_DOCUMENTO_EN_PROCESO_DE_APROBACI%D3N.pdf",
    disenos_santa_fe.plan_santiago_economia)

# Chaco's Educación Física design (Res. 0277/17), as the Quitilipi institute publishes it; the province's institutes
# name the career both ways.
for _carrera in ("Profesorado de Educación Física", "Profesorado de Educación Superior en Educación Física"):
    DISENOS.setdefault("Chaco", {})[_carrera] = (
        "https://insquitilipi-cha.infd.edu.ar/sitio/wp-content/uploads/2025/07/Resol-0277_17-DC-EDUC-FISICA-nuevo.pdf",
        disenos_santa_fe.plan_chaco_educacion_fisica)

# Chaco's design of the Artes Visuales teaching degree, Pintura orientation (Res. 7603/14), from Castelli's IES.
# DORMANT unless the verifier's OCR reads the photographed scan (in the scheduled task's sandbox tesseract reads nothing).
DISENOS.setdefault("Chaco", {})["Profesorado de Artes Visuales con orientación en Pintura"] = (
    "https://inscastelli-cha.infd.edu.ar/sitio/wp-content/uploads/2021/10/PE-ARTES-VISUALES-RESOLUCION-7603-14-2015.pdf",
    disenos_santa_fe.plan_chaco_artes_visuales_pintura)

# Misiones' design for Educación Inicial (Res. 183/24), linked by the ministry's repository (repomecyt.blogspot.com).
DISENOS.setdefault("Misiones", {})["Profesorado de Educación Inicial"] = (
    "https://drive.google.com/uc?export=download&id=1vj-IaRhGkz-kS7OVSrtnTKRQgDO4jFZx",
    disenos_santa_fe.plan_misiones_inicial)

# Corrientes' jurisdictional design of the Historia teaching degree (Res. 4657/15), as the national ministry publishes it.
DISENOS.setdefault("Corrientes", {})["Profesorado de Historia"] = (
    "https://www.mec.gob.ar/descargas/Documentos/Disenos%20Curriculares/Educacion%20Superior/ProfesoradoHistoria.pdf",
    disenos_santa_fe.plan_corrientes_historia)

# Corrientes' jurisdictional designs of the Economía and Ciencias de la Administración teaching degrees (2013), as the
# province's ministry publishes them.
DISENOS.setdefault("Corrientes", {})["Profesorado de Economía"] = (
    "https://www.mec.gob.ar/descargas/Documentos/Disenos%20Curriculares/Educacion%20Superior/ProfesoradoEconomia.pdf",
    disenos_santa_fe.plan_corrientes_economia)
DISENOS.setdefault("Corrientes", {})["Profesorado de Ciencias de la Administración"] = (
    "https://www.mec.gob.ar/descargas/Documentos/Disenos%20Curriculares/Educacion%20Superior/ProfesoradoAdministracion.pdf",
    disenos_santa_fe.plan_corrientes_administracion)
# Its Geografía teaching degree (2012), from the same directory.
DISENOS.setdefault("Corrientes", {})["Profesorado de Geografía"] = (
    "https://www.mec.gob.ar/descargas/Documentos/Disenos%20Curriculares/Educacion%20Superior/ProfesoradoGeografia.pdf",
    disenos_santa_fe.plan_corrientes_geografia)

# Buenos Aires' design of the technology teaching degree in Equipos e Instalaciones Electromecánicas (Res. 4435/00,
# Annex I), as abc.gob.ar publishes it; the institutes name the career both ways.
for _carrera in ("Profesorado de Educación Secundaria en Tecnologías c/orient. en Equipos e Instalaciones Electromecánicas",
                 "Profesorado en Tecnologías de Equipos e Instalaciones Electromecánicas"):
    DISENOS.setdefault("Buenos Aires", {})[_carrera] = (
        "https://abc.gob.ar/secretarias/sites/default/files/2021-12/Anexo_I-Res_4435%20tecnicaturas%20superiores.pdf",
        disenos_santa_fe.plan_pba_tecnologias_electromecanicas)

# Corrientes' design of the Bibliotecología tecnicatura, as the province's Dirección General de Nivel Superior publishes it.
DISENOS.setdefault("Corrientes", {})["Tecnicatura Superior en Bibliotecología"] = (
    "https://superior.mec.gob.ar/documento/02-documentos/curriculares/tecnicaturas/DC-Tec-Bibliotecologia.pdf",
    disenos_santa_fe.plan_corrientes_bibliotecologia)

# Chaco's design of the Intercultural Bilingüe teaching degree for primary school (Res. 7628/14, Annex I), as Pampa del
# Indio's IES publishes it; the institutes name the career both ways. DORMANT until the user accepts the nine names the
# verifier's OCR of the photographed scan reads broken (see disenos_santa_fe._CHACO_EIB_SIN_LEER).
for _carrera in ("Profesorado de Educación Intercultural Bilingüe", "Profesorado de Intercultural Bilingüe"):
    DISENOS.setdefault("Chaco", {})[_carrera] = (
        "https://inspampadelindio-cha.infd.edu.ar/sitio/wp-content/uploads/2020/04/Plan-de-Estudio-del-Professorado-EIB-Primaria-2015.pdf",
        disenos_santa_fe.plan_chaco_intercultural_bilingue)

# Chaco's design of the Educación Especial teaching degree, Discapacidad Intelectual orientation (Res. 7591/14; its plan,
# Res. 7629/14 Annex I), as San Fernando Rey's IES publishes it.
DISENOS.setdefault("Chaco", {})["Profesorado de Educación Especial con orientación en Discapacidad Intelectual"] = (
    "https://ispsfrey-cha.infd.edu.ar/sitio/upload/Plan_de_Estudios_PROF_intelectuales.pdf",
    disenos_santa_fe.plan_chaco_especial_intelectual)

# Entre Ríos' Educación Tecnológica teaching degree (Res. 4798/15 CGE), jurisdictional: the INFoD lists it as the
# "Profesorado de Tecnología" of all seven institutes; its plan as ISDICA's page publishes it.
DISENOS.setdefault("Entre Ríos", {})["Profesorado de Tecnología"] = (
    "https://isptconcordia-ers.infd.edu.ar/sitio/plan-de-estudios/",
    con_titulo(disenos_centro.plan_concordia_tecnologica, "Profesorado de Educación Tecnológica", 4))

# Catamarca's (2014 design) and Santa Fe's (Res. 2719/14) Educación Tecnológica teaching degrees, jurisdictional: the
# INFoD lists them as the "Profesorado de Tecnología" (title "Profesor/a de Educación Tecnológica") of four institutes
# each; the same design and reader as the career under its own name.
for _provincia in ("Catamarca", "Santa Fe"):
    _url, _lector = DISENOS[_provincia]["Profesorado de Educación Tecnológica"]
    DISENOS[_provincia]["Profesorado de Tecnología"] = (
        _url, con_titulo(_lector, "Profesorado de Educación Tecnológica", 4))

# Entre Ríos' Ciencia Política teaching degree (Res. 4800/15 CGE), jurisdictional; the design on the DES's site is a
# scan, the plan as the correlatives app of Concordia's Profesorado Superior de Ciencias Sociales carries it.
DISENOS.setdefault("Entre Ríos", {})["Profesorado de Ciencia Política"] = (
    "https://iscsconcordia-ers.infd.edu.ar/sitio/app-correlativas-profesorado-de-ciencia-politica/",
    con_titulo(disenos_centro.plan_concordia_ciencia_politica, "Profesorado de Educación Secundaria en Ciencia Política", 4))

# Entre Ríos' Ciencias de la Educación teaching degree (Res. 4796/15 CGE), jurisdictional; the design on the DES's site is
# a scan, the plan as the page of Gualeguaychú's ISPED D-149 carries it (34 units in 5 years, the UDI left out).
DISENOS.setdefault("Entre Ríos", {})["Profesorado de Ciencias de la Educación"] = (
    "https://isped-ers.infd.edu.ar/sitio/plan-de-estudio-ciencias/",
    con_titulo(disenos_centro.plan_isped_ciencias_educacion, "Profesorado de Educación Superior en Ciencias de la Educación", 5))

# Entre Ríos' Filosofía (Res. 4793/15 CGE) and Psicología (Res. 4797/15 CGE) teaching degrees, jurisdictional; the
# designs on the DES's site are scans, the plans as the Instituto de Profesorado "Concordia" lists them (UDI left out).
DISENOS["Entre Ríos"]["Profesorado de Filosofía"] = (
    "https://ippc-ers.infd.edu.ar/sitio/profesorado-de-filosofia/",
    con_titulo(disenos_centro.plan_ippc_filosofia, "Profesorado de Educación Secundaria en Filosofía", 4))
DISENOS["Entre Ríos"]["Profesorado de Psicología"] = (
    "https://ippc-ers.infd.edu.ar/sitio/profesorado-de-psicologia/",
    con_titulo(disenos_centro.plan_ippc_psicologia, "Profesorado de Educación Secundaria en Psicología", 4))

# Corrientes' Educación Física teaching degree (R.M. 2614/15), from the annex of correlatives its ISEF publishes.
DISENOS.setdefault("Corrientes", {})["Profesorado de Educación Física"] = (
    "https://isef-crr.infd.edu.ar/sitio/wp-content/uploads/2022/04/Correlatividades-2614.pdf",
    disenos_santa_fe.plan_corrientes_educacion_fisica)

# Salta's Inglés teaching degree (Res. 1219/19), from the annex of correlatives the province's DGES publishes. DORMANT
# until the user accepts the nine names the verifier's OCR of the scan reads broken (see disenos_santa_fe.plan_salta_ingles).
DISENOS.setdefault("Salta", {})["Profesorado de Inglés"] = (
    "https://dges-sal.infd.edu.ar/sitio/wp-content/uploads/2019/07/"
    "Disp.-conjunta-129-y-143-2019-regimen-de-correlatividades-Ingl.pdf",
    disenos_santa_fe.plan_salta_ingles)

# Salta's Física, Química and Biología teaching degrees (Res. 2290/14, 511/14 and 510/14), the designs the DGES publishes.
DISENOS["Salta"].update({
    "Profesorado de Educación Secundaria en Física": (
        "https://dges-sal.infd.edu.ar/sitio/profesorados/upload/Res-2290-14_1.pdf", disenos_santa_fe.plan_salta_fisica),
    "Profesorado de Educación Secundaria en Química": (
        "https://dges-sal.infd.edu.ar/sitio/wp-content/uploads/2018/07/Res-511-14_Prof._de_QUIMICA.pdf",
        disenos_santa_fe.plan_salta_quimica),
    "Profesorado de Educación Secundaria en Biología": (
        "https://dges-sal.infd.edu.ar/sitio/profesorados/upload/Res-510-14_Prof._de_BIOLOGIA.pdf",
        disenos_santa_fe.plan_salta_biologia),
})

# Santa Fe's Filosofía teaching degree (Res. Ministerial 425/17), from the plan's form of its Escuela Normal Superior N° 35.
DISENOS.setdefault("Santa Fe", {})["Profesorado de Filosofía"] = (
    "https://ens35-sfe.infd.edu.ar/sitio/wp-content/uploads/sitio/FILOSOFIA_425-2017.pdf",
    disenos_santa_fe.plan_santa_fe_filosofia)

# Catamarca's Música teaching degree (2014), as the province's Dirección de Educación Superior publishes it.
DISENOS.setdefault("Catamarca", {})["Profesorado de Música"] = (
    "https://des-cat.infd.edu.ar/sitio/wp-content/uploads/sitio/Disen_o_Curricular_Profesorado_de_Musica_2014_Final.pdf",
    disenos_santa_fe.plan_catamarca_musica)

# Technical degrees whose design an official page links on Google Drive (see verificacion.DOCUMENTOS_DE_LA_EDUCACION). In
# Misiones each institute has its own resolution, so a design goes only to the institute the repository lists it for;
# Formosa's are jurisdictional.
DE_ALGUNOS_INSTITUTOS += [
    ("Misiones", "Tecnicatura Superior en Higiene y Seguridad en el Trabajo",
     "https://drive.google.com/uc?export=download&id=1KGaxuyNO8frithTHZIY-5mWP4fWEi3UN",
     disenos_santa_fe.plan_misiones_higiene_seguridad, "^Instituto Técnico Superior Instituto Tecnológico Superior N° 2$"),
    ("Misiones", "Tecnicatura Superior en Economía Social y Desarrollo Local",
     "https://drive.google.com/uc?export=download&id=1jyUfj-mu8OcEV_hpRVIhvI62eKyctm_F",
     disenos_santa_fe.plan_misiones_economia_social, "^Colegio Provincial Martín de Moussy$"),
    ("Misiones", "Tecnicatura Superior en Bromatología",
     "https://drive.google.com/uc?export=download&id=1IQmk00WHnG_usGyHQVfwqpsi2g4OnftC",
     disenos_santa_fe.plan_misiones_bromatologia, "^Colegio Provincial Martín de Moussy$"),
    ("Misiones", "Tecnicatura Superior en Gestión Ambiental",
     "https://drive.google.com/uc?export=download&id=17wTZyeVsCOOOFap-g_yt59FEoDUqQ2NA",
     disenos_santa_fe.plan_misiones_gestion_ambiental, "^Colegio Provincial Martín de Moussy$"),
    ("Misiones", "Tecnicatura Superior en Seguridad Vial",
     "https://drive.google.com/uc?export=download&id=13fQbGWcXeqksTUfdC7_PDVuBncdZesEV",
     disenos_santa_fe.plan_misiones_seguridad_vial, "^Instituto Técnico Superior Instituto de Educación Técnica Superior en Seguridad Vial$"),
    ("Formosa", "Tecnicatura Superior en Desarrollo de Software",
     "https://drive.google.com/uc?export=download&id=1iatahPD7u6KpgSq99qHvCjYJwGozAO4m",
     disenos_santa_fe.plan_formosa_listado, ""),
    ("Formosa", "Tecnicatura Superior en Gestión de la Producción Agropecuaria",
     "https://drive.google.com/uc?export=download&id=10pGtdFLyIo2DRdfXUtdzVYF_jKT92-oO",
     disenos_santa_fe.plan_formosa_listado, ""),
    ("Formosa", "Tecnicatura Superior en Tecnología de los Alimentos",
     "https://drive.google.com/uc?export=download&id=1FooKm9IivrnhWU9qCr2ojoTML2suOxC4",
     disenos_santa_fe.plan_formosa_listado, ""),
]


# Buenos Aires' technical degrees of the arts schools (Res. 13253/99 and 13255/99): jurisdictional, for every school.
_PBA_ARTES_VISUALES = "http://catalogo.abc.gov.ar/cendie/checkFile.php?id=13253-99&doctype=RM"
_PBA_ACTUACION = (
    "https://abc.gob.ar/secretarias/sites/default/files/2025-12/"
    "Resoluci%C3%B3n%20DGCYE%20N%C2%BA13255-99%20%20Tecnicatura%20de%20Actuaci%C3%B3n%20Teatral%20Estructura%20Curricular_0.pdf")
DE_ALGUNOS_INSTITUTOS += [
    ("Buenos Aires", "Actor/Actriz", _PBA_ACTUACION, disenos_santa_fe.plan_pba_actor, ""),
    ("Buenos Aires", "Tecnicatura en Actuación Teatral", _PBA_ACTUACION, disenos_santa_fe.plan_pba_actor, ""),
    ("Buenos Aires", "Tecnicatura Superior en Diseño Gráfico", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_diseno_grafico, ""),
    ("Buenos Aires", "Técnico en Diseño Gráfico", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_diseno_grafico, ""),
    ("Buenos Aires", "Tecnicatura Superior en Fotografía y Fotógrafo Profesional", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_fotografia, ""),
    ("Buenos Aires", "Fotógrafo/a Profesional", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_fotografia, ""),
    ("Buenos Aires", "Tecnicatura Superior Ilustrador Profesional", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_ilustrador, ""),
    ("Buenos Aires", "Ilustrador Profesional", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_ilustrador, ""),
    ("Buenos Aires", "Tecnicatura Superior Ceramista", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_ceramista, ""),
    ("Buenos Aires", "Ceramista Técnico Superior", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_ceramista, ""),
    ("Buenos Aires", "Tecnicatura Superior Vitralista", _PBA_ARTES_VISUALES, disenos_santa_fe.plan_pba_vitralista, ""),
    ("Buenos Aires", "Tecnicatura Superior Escenógrafo",
     "https://abc.gob.ar/secretarias/sites/default/files/2025-12/"
     "Resoluci%C3%B3n%20N%C2%BA%203100-2000%20Escenopl%C3%A1sticas%20Tecnicaturas_0.pdf",
     disenos_santa_fe.plan_pba_escenografo, ""),
    ("Buenos Aires", "Tecnicatura Superior en Realizador de Artes Visuales",
     "https://abc.gob.ar/secretarias/sites/default/files/2025-12/"
     "Resoluci%C3%B3n%20N%C2%BA%20283_03%20Realizador%20en%20Artes%20VIsuales.pdf",
     disenos_santa_fe.plan_pba_realizador, r"(?i)Pilar"),
]
# Buenos Aires' music technical degrees (Res. 13235/99): one plan for every instrument and genre of the same title.
_PBA_MUSICA = "https://cbblanca-bue.infd.edu.ar/sitio/wp-content/uploads/2022/03/Anexo-Res.-13235-"
_PBA_MUSICOS = "Cañuelas|Carlos Morel|^Escuela Superior Municipal de Música$|^Instituto Municipal de Música$"
_PBA_MUSICA_POPULAR = (
    "Cantante en Música Popular Folklore",
    "Cantante en Música Popular Folklore- Jazz- Tango",
    "Cantante en Música Popular Jazz",
    "Cantante en Música Popular Tango",
    "Instrumentista en Música Popular Bajo Eléctrico Folklore- Jazz- Tango",
    "Instrumentista en Música Popular Bajo Folklore",
    "Instrumentista en Música Popular Bajo Jazz",
    "Instrumentista en Música Popular Bajo Tango",
    "Instrumentista en Música Popular Batería Folklore",
    "Instrumentista en Música Popular Batería Folklore- Jazz- Tango",
    "Instrumentista en Música Popular Batería Jazz",
    "Instrumentista en Música Popular Batería Tango",
    "Instrumentista en Música Popular Charango Folklore",
    "Instrumentista en Música Popular Contrabajo Jazz- Tango- Folklore",
    "Instrumentista en Música Popular Guitarra Folklore",
    "Instrumentista en Música Popular Guitarra Folklore- Tango- Jazz",
    "Instrumentista en Música Popular Guitarra Jazz",
    "Instrumentista en Música Popular Guitarra Tango",
    "Instrumentista en Música Popular Percusión Folklore- Jazz- Tango",
    "Instrumentista en Música Popular Piano Folklore",
    "Instrumentista en Música Popular Piano Folklore- Jazz- Tango",
    "Instrumentista en Música Popular Piano Jazz",
    "Instrumentista en Música Popular Piano Tango",
    "Instrumentista en Música Popular Saxo Folklore",
    "Instrumentista en Música Popular Saxo Jazz",
    "Instrumentista en Música Popular Saxo Tango",
    "Instrumentista en Música Popular Saxofón Folklore- Jazz- Tango",
    "Instrumentista en Música Popular Trombón Folklore",
    "Instrumentista en Música Popular Trombón Jazz",
    "Instrumentista en Música Popular Trombón Tango",
    "Instrumentista en Música Popular Trompeta Folklore",
    "Instrumentista en Música Popular Trompeta Jazz",
    "Instrumentista en Música Popular Trompeta Tango",
    "Instrumentista en Música Popular Violín Folklore- Tango- Jazz",
)
_PBA_INSTRUMENTISTA_SUPERIOR = (
    "Instrumentista Superior Arpa",
    "Instrumentista Superior Bajo Eléctrico",
    "Instrumentista Superior Bandoneón",
    "Instrumentista Superior Batería",
    "Instrumentista Superior Clarinete",
    "Instrumentista Superior Contrabajo",
    "Instrumentista Superior Flauta",
    "Instrumentista Superior Flauta Dulce",
    "Instrumentista Superior Flauta Traversa",
    "Instrumentista Superior Guitarra",
    "Instrumentista Superior Guitarra Eléctrica",
    "Instrumentista Superior Oboe",
    "Instrumentista Superior Percusión",
    "Instrumentista Superior Piano",
    "Instrumentista Superior Saxofón",
    "Instrumentista Superior Trombón",
    "Instrumentista Superior Trompa",
    "Instrumentista Superior Trompeta",
    "Instrumentista Superior Tuba",
    "Instrumentista Superior Viola",
    "Instrumentista Superior Violoncello",
    "Instrumentista Superior Violín",
    "Instrumentista Superior Órgano",
)
DE_ALGUNOS_INSTITUTOS += [
    ("Buenos Aires", carrera, _PBA_MUSICA + documento, lector, _PBA_MUSICOS)
    for carreras, documento, lector in (
        (_PBA_MUSICA_POPULAR, "Tecnicatura-en-Capacitacion-Instrumental-Vocal-Musica-Popular.pdf",
         disenos_santa_fe.plan_pba_musica_popular),
        (_PBA_INSTRUMENTISTA_SUPERIOR, "Tecnicaturas-en-Capacitacion-Instrumental.pdf",
         disenos_santa_fe.plan_pba_instrumentista_superior),
        (("Cantante Superior",), "Tecnicaturas-en-Capacitacion-Vocal.pdf", disenos_santa_fe.plan_pba_cantante_superior))
    for carrera in carreras
]

# The City's art schools: each one's Plan Curricular Institucional, from the Boletín Oficial's annex with the resolution
# that approves it (parsers/disenos_caba_artes.py). Lola Mora's Pintura (Res. 47/SSPLINED/16) and Grabado (48/16, the
# same units as its 227/18) and Fernando Arranz's Cerámica (166/16). The other schools' PCIs (Lola Mora's Artes
# Visuales, Dibujo and Escultura, Belgrano's Artes Visuales, Yrurtia's four orientations) are linked from the City's
# page of the career on static.buenosaires.gob.ar, a host the verifier does not take: they wait for the user.
_BOLETIN_CABA = "https://documentosboletinoficial.buenosaires.gob.ar/publico/"
DE_ALGUNOS_INSTITUTOS += [
    ("Ciudad Autónoma de Buenos Aires", "Profesorado de Artes Visuales con orientación en Pintura",
     _BOLETIN_CABA + "20160330ax.pdf", disenos_caba_artes.plan_caba_lola_mora_pintura, r"\bLola Mora\b"),
    ("Ciudad Autónoma de Buenos Aires", "Profesorado de Artes Visuales con orientación en Grabado",
     _BOLETIN_CABA + "20160330ax.pdf", disenos_caba_artes.plan_caba_lola_mora_grabado, r"\bLola Mora\b"),
    ("Ciudad Autónoma de Buenos Aires", "Profesorado de Artes Visuales con Orientación Cerámica",
     _BOLETIN_CABA + "20160610ax.pdf", disenos_caba_artes.plan_caba_arranz_ceramica, r"\bFernando Arranz\b"),
]

# Buenos Aires' Ciencias Sagradas teaching degrees are the private institutes' own plans (the DGCyE has no
# jurisdictional design for the career). Santo Cura de Ars (Mercedes) lists its plan on its own page; Pedro Goyena's
# (Lomas de Zamora, Res. 380/03) is only in the buttons' pictures, and the other four institutes publish none.
DE_ALGUNOS_INSTITUTOS += [
    ("Buenos Aires", "Profesorado de Ciencias Sagradas",
     "https://institutosantocuradears.edu.ar/blog/profesorado-en-ciencias-sagradas",
     disenos_centro.plan_isca_sagradas, r"^Instituto Santo Cura de Ars$"),
]


def leer_diseno(visitante: Any, url: str, lector: Any, carrera: str) -> list[tuple[str, int]]:
    """The design's plan, or none when it does not read as the whole plan."""
    archivo = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".pdf")
    if not archivo.exists() or archivo.stat().st_size < 1000:
        respuesta = visitante.client.get(url)
        archivo.write_bytes(respuesta.content if respuesta.status_code == 200 else b"")
        time.sleep(PAUSA)
    guardada = None
    if getattr(lector, "lento", False):
        # A scanned design takes minutes: its reading is kept for the same file and reader.
        huella = hashlib.md5(archivo.read_bytes()).hexdigest()
        guardada = CACHE / f"{huella}.{lector.__name__}.json"
    if guardada and guardada.exists():
        leidas = [(nombre, anio) for nombre, anio in json.loads(guardada.read_text())]
    elif getattr(lector, "ruta", False):
        # A reader of the PDF's own tables takes the file.
        leidas = lector(str(archivo))
    else:
        modo = "-bbox-layout" if getattr(lector, "cajas", False) else "-layout"
        leidas = lector(subprocess.run(["pdftotext", modo, str(archivo), "-"], capture_output=True, text=True,
                                       timeout=300).stdout)
    if guardada and leidas and not guardada.exists():
        guardada.write_text(json.dumps(leidas, ensure_ascii=False))
    materias, vistas = [], set()
    for nombre, anio in leidas:
        if not _FUERA_DEL_PLAN.search(nombre) and nombre.lower() not in vistas:
            vistas.add(nombre.lower())
            materias.append((nombre, anio))
    titulo = getattr(lector, "titulo", None) or _TITULO_DEL_DISENO.get(carrera, carrera)
    # (The librarian of a school's design is a two-year one.)
    anios = 2 if "Bibliotecología" in titulo and max((a for _, a in materias), default=0) == 2 else (getattr(lector, "anios", None) or _ANIOS_DE_TECNICATURA.get(carrera, 3))
    return materias if _parece_el_plan_entero(titulo, materias, None, anios) else []


def main() -> None:
    parser = argparse.ArgumentParser(description="Planes de los terciarios según el diseño curricular de su provincia")
    parser.add_argument("--apply", action="store_true", help="Escribir las materias en Supabase")
    parser.add_argument("--fuentes", action="store_true",
                        help="Sólo volver a escribir las fuentes de los planes ya cargados")
    args = parser.parse_args()

    from rumbo_scraper.database.supabase import get_supabase_client, select_all
    from rumbo_scraper.spiders.visitante import Visitante

    client = get_supabase_client()
    registro = json.loads(REGISTRO.read_text())
    universidades = {u["id"]: u for u in select_all(
        client.table("universidades").select("id,nombre_oficial,nombre_corto,sitio_web"))}
    materias_de: dict[str, set[str]] = {}
    for m in select_all(client.table("materias").select("carrera_id,nombre_materia")):
        if m["carrera_id"]:
            materias_de.setdefault(m["carrera_id"], set()).add(m["nombre_materia"])
    con_materias = set(materias_de)
    carreras = select_all(client.table("carreras").select("id,universidad_id,nombre_carrera"))
    planes, filas = [], []
    with Visitante(timeout=180) as visitante:
        todos = [(provincia, carrera, url, lector, "") for provincia, disenos in DISENOS.items()
                 for carrera, (url, lector) in disenos.items()] + DE_ALGUNOS_INSTITUTOS
        for provincia, carrera_nombre, url, lector, solo in todos:
            institutos = {i for i, u in universidades.items()
                          if (registro.get(u["nombre_oficial"]) or {}).get("jurisdiccion") == provincia
                          and re.search(solo, u["nombre_oficial"])}
            materias = leer_diseno(visitante, url, lector, carrera_nombre)
            # Only where the design is on the institute's own domain: that is
            # where the verifier reads its source.
            destino = [c for c in carreras if c["universidad_id"] in institutos
                       and _mismo_nombre(c["nombre_carrera"], carrera_nombre)
                       and (args.fuentes or c["id"] not in con_materias)
                       and es_oficial(url, universidades[c["universidad_id"]]["sitio_web"])]
            print(f"{provincia:14} {carrera_nombre[:55]:55} {len(materias):3} materias "
                  f"{dict(Counter(a for _, a in materias))} -> {len(destino)} institutos", flush=True)
            if not materias:
                continue
            for carrera in destino:
                # With --fuentes, only a career whose plan is this design's.
                if args.fuentes and materias_de.get(carrera["id"]) != {n for n, _ in materias}:
                    continue
                universidad = universidades[carrera["universidad_id"]]
                # The source goes under the institute's own name for the
                # career ("Profesorado de Educación Nivel Inicial"): that is
                # the name the verifier looks it up by.
                if not args.fuentes:
                    con_materias.add(carrera["id"])
                planes.append({"universidad": universidad["nombre_corto"], "documento": url,
                               "carrera": {"nombre_carrera": carrera["nombre_carrera"]}})
                filas += [{"universidad_id": carrera["universidad_id"], "carrera_id": carrera["id"],
                           "nombre_materia": nombre, "anio_cursada": anio} for nombre, anio in materias]
    if args.fuentes:
        # Only the careers whose plan is this design's: a career loaded from
        # elsewhere keeps its own source.
        guardar_las_fuentes(planes)
        print(f"Fuentes: {len(planes)}")
        return
    if args.apply and filas:
        for inicio in range(0, len(filas), 500):
            client.table("materias").insert(filas[inicio:inicio + 500]).execute()
        guardar_las_fuentes(planes)
    print(f"Planes: {len(planes)}; materias {'cargadas' if args.apply else 'a cargar'}: {len(filas)}")


if __name__ == "__main__":
    main()
