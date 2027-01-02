"""Plans of the Universidad Nacional Mayor de San Marcos, from the study-plans search of its enrolment system (SUM).

sum.unmsm.edu.pe/loginWebSum/planes.htm is public and lists faculty, school, mention and plan; its courses come with cycle and type
(O compulsory, E elective, OP optional, AL alternative). The latest plan of each undergraduate school is read, one request a second.
A course is repeated once per prerequisite; cycle 99 is the pool of electives. Not loaded: anything but compulsory courses, internships and thesis work.
With mentions, only the common courses, and only when they reach the last years.

    python -m rumbo_scraper.paises.mallas_unmsm CARPETA_DE_RESPUESTAS SALIDA.tsv
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

API = "https://sum.unmsm.edu.pe/loginWebSum/api/vigentes/"
NO = re.compile(r"(?i)^internado|^externado|^pr[aá]cticas? pre|\btesis\b|^trabajo de (investigaci|grado)|^electivo|^optativ|suficiencia")
OTRO_NOMBRE = {"educacion fisica": "Educación Física"}
ROMANO = re.compile(r"\b(i{1,3}|iv|vi{0,3}|ix|x)\b(?=$|[ :.,)-])", re.I)

SIGLAS = {p.lower(): p for p in ("IA CAD CAE CAM CNC BIM SQL NIIF NIC NIA NAGA TIC TICs IGV CRM ERP SDN NFV SEO SEM PBL SCM BI ADN SIG GPS RAM 3D 2D TI SST "
                                 "PLC IoT ISO BPM HACCP Python Perú América Latina Latinoamérica Asia Europa").split()} | {"peru": "Perú"}


def nombre(texto: str) -> str:
    """A course's name as a person would write it: the system keeps them in capitals."""
    m = " ".join(texto.split()).rstrip(" .").replace("*", "")
    if not m.isupper():
        return m
    m = re.sub(r"[^\W_]+", lambda p: SIGLAS.get(p[0].lower(), p[0]) if p[0].lower() != "latina" or "américa" in m.lower() else p[0], con_acentos(m))
    m = ROMANO.sub(lambda r: r[0].upper(), m)
    m = re.sub(r"(?i)\bpower BI\b", "Power BI", m).replace("c-Python", "C-Python")
    m = re.sub(r"(?<=Python y )r\b", "R", m)
    return re.sub(r"(?<!proy)(?<=\. )[a-záéíóúñ]", lambda x: x[0].upper() if not m[:x.start()].endswith("proy. ") else x[0], m)


def pedir(carpeta: Path, ruta: str, **datos) -> tuple[list, str]:
    url = API + ruta + ("?" + urlencode(datos) if datos else "")
    guardado = carpeta / (re.sub(r"\W+", "_", url.split("vigentes/")[1]) + ".json")
    if not guardado.exists():
        hecho = subprocess.run(["curl", "-sL", "--max-time", "25", "-A", planes.UA, "-w", "%{http_code}", url], capture_output=True)
        time.sleep(1)
        texto = hecho.stdout.decode("utf-8", "replace")
        if texto[-3:] != "200":
            raise RuntimeError(f"{url}: {texto[-3:]}")
        guardado.write_text(texto[:-3], encoding="utf-8")
    return json.loads(guardado.read_text(encoding="utf-8")), url


def ultimo(codigos: list[str]) -> str | None:
    """The newest plan; before 2018 they are not the one in force."""
    anios = sorted(c for c in codigos if re.fullmatch(r"20\d\d", c) and c >= "2018")
    return anios[-1] if anios else None


def materias(cursos: list[dict]) -> list[tuple[int, str]]:
    filas, vistas = [], set()
    for c in cursos:
        m = " ".join(c["desAsignatura"].split())
        if c["tipoAsignatura"] != "O" or not c["ciclo"].isdigit() or int(c["ciclo"]) > 14 or NO.search(m) or NO_SON.search(m) or plano(m) in vistas:
            continue
        vistas.add(plano(m))
        filas.append((int(c["ciclo"]), nombre(m)))
    return filas


def filas(carpeta: Path) -> list[list]:
    codigo = planes._psql("select codigo from paises_instituciones where pais = 'PER' and nombre ~* 'mayor de san marcos' limit 1;").strip()
    base = {}
    for linea in planes._psql(f"select programa, duracion_anios from paises_programas where pais = 'PER' and nivel = 'grado' and codigo_institucion = '{codigo}';").splitlines():
        programa, anios = linea.split("\t")
        base[plano(programa)] = (programa, float(anios) if anios else 5.0)
    salida, hechas = [], set()
    for facultad in pedir(carpeta, "facultades")[0]:
        f = facultad["codigo"]
        for escuela in pedir(carpeta, "programas", facultad=f)[0]:
            if not re.match(r"(?i)e\. ?p\.", escuela["nombre"]):
                continue
            clave = plano(re.sub(r"(?i)^e\. ?p\. (de (la )?)?", "", escuela["nombre"]))
            clave = plano(OTRO_NOMBRE.get(clave, clave))
            datos = {"facultad": f, "escuela": escuela["codigo"], "especialidad": "0"}
            if "0" not in {e["codigo"] for e in pedir(carpeta, "especialidades", facultad=f, escuela=escuela["codigo"])[0]}:
                print(f"{escuela['nombre'][:60]:60} sin tronco común")
                continue
            plan = ultimo([p["codigo"] for p in pedir(carpeta, "planes", **datos)[0]])
            if not plan or clave not in base or clave in hechas:
                print(f"{escuela['nombre'][:60]:60} {'no está en la base' if clave not in base else 'sin plan desde 2018' if not plan else 'repetida'}")
                continue
            cursos, url = pedir(carpeta, "cursos", **datos, plan=plan)
            programa, anios = base[clave]
            suyas = materias(cursos)
            tope = max((int(c["ciclo"]) for c in cursos if c["ciclo"].isdigit() and int(c["ciclo"]) <= 14), default=0)
            ultima = max((n for n, _ in suyas), default=0)
            entera = len(suyas) >= 25 and tope <= anios * 2 and ultima >= anios * 2 - 3
            print(f"{programa[:50]:50} plan {plan} cursos {len(cursos):3} quedan {len(suyas):3} ciclos {tope} {'' if entera else f'AFUERA: última {ultima}, {anios} años'}")
            if entera:
                hechas.add(clave)
                planes.CACHE.mkdir(parents=True, exist_ok=True)
                copia = planes.CACHE / (hashlib.md5(url.encode()).hexdigest() + ".html")
                # The loader reads this same answer, without asking again; only the line breaks inside a name are taken out.
                copia.write_text(json.dumps([{k: " ".join(v.split()) if isinstance(v, str) else v for k, v in c.items()} for c in cursos],
                                            ensure_ascii=False), encoding="utf-8")
                salida += [["PER", codigo, programa, "grado", (n + 1) // 2, f"ciclo {n}", m, url] for n, m in suyas]
    return salida


if __name__ == "__main__":
    todas = filas(Path(sys.argv[1]))
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
