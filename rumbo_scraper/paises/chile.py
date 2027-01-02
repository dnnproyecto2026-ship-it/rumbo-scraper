"""Chile: SIES "Oferta Académica 2026" (mifuturo.cl, Subsecretaría de Educación Superior). One row per program per site,
schedule and version; it gives level, official duration, degree title and modality, but no plan of subjects."""
import csv
import sys
import unicodedata

# "Nivel Carrera" -> our level (glossary of the file); diplomas are post-titles in Chile.
NIVELES_TEXTO = {"Técnico de Nivel Superior": "tecnicatura", "Profesional Sin Licenciatura": "grado",
                 "Profesional Con Licenciatura": "grado", "Licenciatura No Conducente A Título": "grado",
                 "Bachillerato, Ciclo Inicial O Plan Común": "pregrado", "Diplomado (desde un semestre)": "diplomado",
                 "Postítulo": "especializacion", "Especialidad Médica U Odontológica": "especializacion",
                 "Magíster": "maestria", "Doctorado": "doctorado"}
ANIOS_POR_PERIODO = {1: 0.5, 2: 1 / 3, 3: 1.0}  # semesters, trimesters, years -> years


def _clave(texto: str) -> str:
    sin = unicodedata.normalize("NFD", texto.lower())
    return " ".join("".join(c for c in sin if unicodedata.category(c) != "Mn").split())


NIVELES = {_clave(k): v for k, v in NIVELES_TEXTO.items()}


def _filas(ruta: str):
    import openpyxl
    hoja = openpyxl.load_workbook(ruta, read_only=True, data_only=True).worksheets[0]
    filas = hoja.iter_rows(values_only=True)
    cab = [str(c).strip() if c is not None else "" for c in next(filas)]
    for f in filas:
        if f and f[0]:
            yield dict(zip(cab, f))


# What the file writes in "Plan Especial" when it does not say what the plan is.
SIN_DESCRIPCION = {"NONE", "NO APLICA", "SEGUN LO DEFINE EL PROGRAMA", "SEGÚN LO DEFINE EL PROGRAMA", "OTRO", "OTROS", "-"}
ABIERTA = "Vigente con estudiantes nuevos"
REGULAR = "Plan Regular"


def _anios(f: dict):
    """Years of the formal regime. Regime 4 counts bimesters in some institutions and modules or cycles in others (IACC: 20
    periods, 8 semesters, "4 años" on its site), so there the years come from "Duración Estudios", which is in semesters."""
    try:
        if int(f["Régimen"]) == 4:
            return round(float(f["Duración Estudios"]) / 2, 2) or ""
        return round(float(f["Duración formal del Régimen"]) * ANIOS_POR_PERIODO[int(f["Régimen"])], 2)
    except (KeyError, TypeError, ValueError):
        return ""


def _mas_comun(valores: list):
    valores = [v for v in valores if v != ""]
    return max(sorted(set(valores), key=str), key=valores.count) if valores else ""


PIDE_TITULO = ("Técnico", "Título", "Licenciatura")


def _para_titulados(f: dict) -> bool:
    return (f["_nivel"] in ("grado", "pregrado", "tecnicatura") and f.get("Tipo Carrera") != REGULAR
            and str(f.get("Requisito Ingreso") or "").startswith(PIDE_TITULO))


def _ofertas(vigentes: list[dict]) -> str:
    """"modalidad@Comuna@años" of each pair the file lists. A program can be on-site in one city and online in another, so
    crossing its sites with its modalities makes up offers. The years are those of its regular plan, if it has one: a continuation
    plan is shorter. Rows that only admit graduates are left out if there are others."""
    pares: dict[tuple, list[dict]] = {}
    for f in [f for f in vigentes if not _para_titulados(f)] or vigentes:
        pares.setdefault((str(f["Modalidad"]).strip(), str(f["Comuna Sede"]).title()), []).append(f)
    return "; ".join(f"{m}@{c}@{_mas_comun([_anios(f) for f in fs if f.get('Tipo Carrera') == REGULAR])}"
                     for (m, c), fs in sorted(pares.items()))


def leer_programas(ruta: str) -> list[dict]:
    """One dict per (institution, program name, level, degree title); the sites, schedules and versions are joined.

    A program has a row per site, schedule and version, and they can differ: the duration and the modality are read
    from the rows that take new students on the regular plan, the ones a student applying in 2026 would be in. What
    the file says of the program as a whole goes in ``observaciones``: that it takes no new students, or that it is
    only a special or continuation plan (for workers, for graduates) and what it asks to get in."""
    grupos: dict[tuple, list[dict]] = {}
    for f in _filas(ruta):
        nivel = NIVELES.get(_clave(str(f["Nivel Carrera"])))
        nombre = " ".join(str(f["Nombre Carrera"]).split())
        if not nivel or not nombre:
            continue
        titulo = " ".join(str(f["Nombre Título"] or "").split())
        grupos.setdefault((f["Código IES"], _clave(nombre), nivel, _clave(titulo)), []).append(
            dict(f, _nombre=nombre, _nivel=nivel, _titulo=titulo))
    salida = []
    for filas in grupos.values():
        abiertas = [f for f in filas if f.get("Vigencia") == ABIERTA]
        vigentes = abiertas or filas
        regulares = [f for f in vigentes if f.get("Tipo Carrera") == REGULAR] or vigentes
        f0 = regulares[0]
        notas = []
        if not abiertas:
            notas.append("Sin estudiantes nuevos en la oferta 2026 (SIES)")
        if not any(f.get("Tipo Carrera") == REGULAR for f in vigentes):
            tipo = _mas_comun([str(f.get("Tipo Carrera") or "") for f in vigentes])
            especial = _mas_comun([" ".join(str(f.get("Plan Especial") or "").split()) for f in vigentes])
            notas.append(f"{tipo}: {especial.capitalize()}" if especial and especial.upper() not in SIN_DESCRIPCION else tipo)
            requisito = _mas_comun([str(f.get("Requisito Ingreso") or "") for f in vigentes])
            if requisito and requisito != "Educación Media":
                notas.append(f"Requisito de ingreso: {requisito}")
        salida.append({"pais": "CHL", "codigo_universidad": str(f0["Código IES"]), "universidad": " ".join(str(f0["Nombre IES"]).split()),
                       "tipo_institucion": str(f0["Tipo Institución 1"]).strip(), "programa": f0["_nombre"], "nivel": f0["_nivel"],
                       "titulo": f0["_titulo"], "grado_academico": " ".join(str(f0["Grado Académico"] or "").split()),
                       "duracion_anios": _mas_comun([_anios(f) for f in regulares]),
                       "modalidad": "; ".join(sorted({str(f["Modalidad"]).strip() for f in vigentes})),
                       "area": str(f0["Cine-F 13 Área"]).strip(), "acreditada": str(f0["Acreditación Carrera o Programa"]).strip(),
                       "observaciones": ". ".join(notas),
                       "sedes": "; ".join(sorted({str(f["Comuna Sede"]).title() for f in vigentes})),
                       "ofertas": _ofertas(vigentes)})
    return salida
