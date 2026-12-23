"""The exporter's second pass over an export, without the scraper's base, and the corrections made by hand.

Drops the subjects the verifier says the plan does not have, renames the glued ones and drops the crowded, shared or
unyeared plans, as ``exportar_catalogo`` does after a verification. Before and after that it applies the corrections
kept in ``data/correcciones/`` (each one read in the career's official page, or approved by the person):

- ``ofertas_descartadas.tsv``: institution, career, reason[, campus, modality]. With no campus the whole career goes.
- ``duraciones_corregidas.tsv``: institution, career, years as they come ("-": none comes), right years ("-": each offer
  keeps its own).
- ``enlaces_descartados.tsv``: institution, page. The offer goes only if its career has another page.
- ``planes_corregidos.json``: the plan a career's own page prints, used while the catalogue still brings the wrong one
  (told by a word of its subjects, ``solo_si_trae``), or always, when it has none: a plan read short or not at all.
- ``anios_completados.json``: a year the plan lacks, as the career's page prints it, added while the catalogue still
  brings that plan without it (with the year before it, so a plan read anew and complete is left alone).
- ``titulos_completados.tsv``: institution, career, title, source. Only for a career that comes with no title.
- ``nombres_completos.tsv``: institution, name as it comes, right name. Applied last: the verdicts go by the catalogue's.

    python -m rumbo_scraper.database.correcciones_catalogo ENTRADA SALIDA
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from rumbo_scraper.database import exportar_catalogo as e

CARPETA = Path(__file__).resolve().parents[2] / "data" / "correcciones"


def _filas(ruta: Path, columnas: int) -> list[list[str]]:
    """The file's rows, filled up to ``columnas``; none if there is no file."""
    if not ruta.exists():
        return []
    filas = [linea.split("\t") for linea in ruta.read_text(encoding="utf-8").splitlines()
             if linea.strip() and not linea.startswith("#")]
    return [fila + [""] * (columnas - len(fila)) for fila in filas]


def _oficial(datos: dict[str, Any]) -> str:
    return datos["universidades"][0]["nombre_oficial"]


def corregir_duraciones(datos: dict[str, Any], filas: list[list[str]]) -> int:
    vacia = object()  # "-" as the value that comes: the career brings none and gets the one its page gives
    duraciones = {(f[0], f[1]): (vacia if f[2] == "-" else float(f[2]), None if f[3] == "-" else float(f[3])) for f in filas}
    oficial, cambios = _oficial(datos), 0
    for carrera in datos["carreras"]:
        viejo, nuevo = duraciones.get((oficial, carrera["nombre_carrera"]), (None, None))
        if viejo is not None and carrera.get("duracion_anios") == (None if viejo is vacia else viejo):
            carrera["duracion_anios"] = nuevo
            cambios += 1
    for posgrado in datos.get("posgrados") or []:  # in months; the file is in years
        viejo, nuevo = duraciones.get((oficial, posgrado.get("nombre_programa")), (None, None))
        if viejo is not None and posgrado.get("duracion_meses") == (None if viejo is vacia else viejo * 12):
            posgrado["duracion_meses"] = None if nuevo is None else round(nuevo * 12)
            cambios += 1
    return cambios


def quitar_enlaces_ajenos(datos: dict[str, Any], filas: list[list[str]]) -> int:
    oficial = _oficial(datos)
    ajenos = {f[1] for f in filas if f[0] == oficial}
    if not ajenos:
        return 0

    def ajeno(oferta: dict[str, Any]) -> bool:
        return (oferta.get("url_oficial") or "").rstrip("/") in ajenos

    con_otra = {o["carrera_nombre"] for o in datos["ofertas"] if not ajeno(o)}
    quedan = [o for o in datos["ofertas"] if not (ajeno(o) and o["carrera_nombre"] in con_otra)]
    fuera = len(datos["ofertas"]) - len(quedan)
    datos["ofertas"] = quedan
    return fuera


def descartar_ofertas(datos: dict[str, Any], filas: list[list[str]]) -> int:
    descartadas = {(f[0], f[1], f[3], f[4].lower()) for f in filas}
    oficial, ofertas = _oficial(datos), datos.get("ofertas", [])
    datos["ofertas"] = [
        o for o in ofertas
        if (oficial, o.get("carrera_nombre"), "", "") not in descartadas
        and (oficial, o.get("carrera_nombre"), o.get("sede") or "", (o.get("modalidad") or "").lower()) not in descartadas]
    return len(ofertas) - len(datos["ofertas"])


def reemplazar_planes(datos: dict[str, Any], planes: list[dict[str, Any]]) -> int:
    oficial, cambios = _oficial(datos), 0
    por_carrera: dict[str, list[dict[str, Any]]] = {}
    for plan in planes:
        if plan["institucion"] == oficial:
            por_carrera.setdefault(plan["carrera"], []).append(plan)
    for carrera, suyos in por_carrera.items():
        viejas = [m for m in datos["materias"] if m["carrera_o_programa"] == carrera]
        senal = suyos[0].get("solo_si_trae")
        if senal and not any(senal in m["nombre_materia"].lower().split() for m in viejas):
            continue
        ficha = next((c for c in datos["carreras"] if c["nombre_carrera"] == carrera), None)
        if ficha is None:
            continue
        molde = viejas[0] if viejas else {"carrera_o_programa": carrera}
        datos["materias"] = [m for m in datos["materias"] if m["carrera_o_programa"] != carrera]
        for plan in suyos:
            nombre, modalidad = carrera, plan["modalidad"]
            if modalidad == "presencial":
                ficha["denominacion_canonica"] = carrera + " (presencial)"
            elif modalidad:
                nombre = f"{carrera} {modalidad}"
                datos["carreras"].append(dict(ficha, nombre_carrera=nombre, denominacion_canonica=nombre))
                for oferta in datos["ofertas"]:
                    if oferta["carrera_nombre"] == carrera and (oferta.get("modalidad") or "") == modalidad:
                        oferta["carrera_nombre"] = nombre
            datos["materias"] += [dict(molde, nombre_materia=materia, carrera_o_programa=nombre, anio_cursada=anio,
                                       descripcion_breve=None) for materia, anio in plan["materias"]]
        cambios += 1
    return cambios


def completar_titulos(datos: dict[str, Any], filas: list[list[str]]) -> int:
    titulos = {(f[0], f[1]): f[2] for f in filas if f[2]}
    oficial, cambios = _oficial(datos), 0
    for carrera in datos["carreras"]:
        titulo = titulos.get((oficial, carrera["nombre_carrera"]))
        if titulo and not carrera.get("titulo_otorgado"):
            carrera["titulo_otorgado"] = titulo
            cambios += 1
    return cambios


def completar_anios(datos: dict[str, Any], faltantes: list[dict[str, Any]]) -> int:
    oficial, cambios = _oficial(datos), 0
    for falta in faltantes:
        if falta["institucion"] != oficial:
            continue
        plan = [m for m in datos["materias"] if m["carrera_o_programa"] == falta["carrera"]]
        anios = {m.get("anio_cursada") for m in plan}
        if not plan or falta["anio"] in anios or falta["anio"] - 1 not in anios:
            continue
        datos["materias"] += [dict(plan[-1], nombre_materia=materia, anio_cursada=falta["anio"], descripcion_breve=None)
                              for materia in falta["materias"]]
        cambios += 1
    return cambios


def completar_nombres(datos: dict[str, Any], filas: list[list[str]]) -> None:
    oficial = _oficial(datos)
    completos = {f[1]: f[2] for f in filas if f[0] == oficial}
    if not completos:
        return
    for seccion in datos.values():
        for fila in seccion if isinstance(seccion, list) else []:
            for campo in ("nombre_carrera", "denominacion_canonica", "carrera_nombre", "carrera_o_programa"):
                if isinstance(fila, dict) and fila.get(campo) in completos:
                    fila[campo] = completos[fila[campo]]


def filtrar_materias(datos: dict[str, Any], contradichas: set, corregidas: dict) -> int:
    oficial, sigla, nuevas = _oficial(datos), datos["universidades"][0]["nombre_corto"], []
    antes = len(datos["materias"])
    for materia in datos["materias"]:
        clave = (oficial, materia["carrera_o_programa"], materia["nombre_materia"])
        if clave not in contradichas:
            nuevas.append(dict(materia, nombre_materia=corregidas.get(clave, materia["nombre_materia"])))
    nuevas = e.sin_texto_de_pagina(sigla, nuevas)
    datos["materias"] = e.sin_planes_repartidos(e.sin_planes_salteados(e.sin_planes_amontonados(e.sin_filas_sin_anio(nuevas))))
    if antes != len(datos["materias"]):
        print(f"{sigla or oficial}: {antes} -> {len(datos['materias'])}")
    return antes - len(datos["materias"])


def corregir(catalogo: dict[str, Any], carpeta: Path = CARPETA, contradichas: set | None = None,
             corregidas: dict | None = None) -> dict[str, int]:
    """Corrects ``catalogo`` in place and says how much each step changed."""
    contradichas = e.materias_contradichas() if contradichas is None else contradichas
    corregidas = e.materias_corregidas() if corregidas is None else corregidas
    duraciones = _filas(carpeta / "duraciones_corregidas.tsv", 4)
    enlaces = _filas(carpeta / "enlaces_descartados.tsv", 2)
    descartadas = _filas(carpeta / "ofertas_descartadas.tsv", 5)
    nombres = _filas(carpeta / "nombres_completos.tsv", 3)
    titulos = _filas(carpeta / "titulos_completados.tsv", 4)
    ruta_planes = carpeta / "planes_corregidos.json"
    planes = json.loads(ruta_planes.read_text(encoding="utf-8")) if ruta_planes.exists() else []
    ruta_anios = carpeta / "anios_completados.json"
    faltantes = json.loads(ruta_anios.read_text(encoding="utf-8")) if ruta_anios.exists() else []
    cuenta = dict.fromkeys(("duraciones corregidas", "ofertas con página de otra carrera, fuera",
                            "ofertas descartadas a propósito, fuera", "materias quitadas",
                            "planes reemplazados por el de su página", "planes completados con el año que faltaba", "títulos completados"), 0)
    for universidad in catalogo["universidades"]:
        datos = universidad["datos"]
        cuenta["duraciones corregidas"] += corregir_duraciones(datos, duraciones)
        cuenta["ofertas con página de otra carrera, fuera"] += quitar_enlaces_ajenos(datos, enlaces)
        cuenta["ofertas descartadas a propósito, fuera"] += descartar_ofertas(datos, descartadas)
        cuenta["materias quitadas"] += filtrar_materias(datos, contradichas, corregidas)
        cuenta["planes reemplazados por el de su página"] += reemplazar_planes(datos, planes)
        cuenta["planes completados con el año que faltaba"] += completar_anios(datos, faltantes)
        cuenta["títulos completados"] += completar_titulos(datos, titulos)
        completar_nombres(datos, nombres)
    return cuenta


def main() -> None:
    parser = argparse.ArgumentParser(description="Filtrar un catálogo y aplicarle las correcciones hechas a mano")
    parser.add_argument("entrada", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()
    if not CARPETA.is_dir():  # with no lists every corrected value would go back to the wrong one
        raise SystemExit(f"No está {CARPETA}: no se filtra sin las correcciones")
    catalogo = json.loads(args.entrada.read_text(encoding="utf-8"))
    cuenta = corregir(catalogo)
    args.salida.write_text(json.dumps(catalogo, ensure_ascii=False), encoding="utf-8")
    for nombre, cantidad in cuenta.items():
        print(f"{nombre}: {cantidad}")


if __name__ == "__main__":
    main()
