"""Plans of the Universidad Nacional Federico Villarreal (SUNEDU 21): the transparency page links, for each career, the plan adapted to law
31803 (2025) and the grid. One landscape page with a column per semester and a box per course: order number, name, credits.

The box is found by its "CRÉDITOS" label and the drawn lines around it. Small print comes with its letters apart ("COMUNICAC IÓN"): the pieces are
joined when the result is a word the catalogue knows. Not loaded: electives and certificates, internships, thesis and research work.

    python -m rumbo_scraper.paises.mallas_unfv SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import _formas, con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

BASE = "https://www.unfv.edu.pe/transparencia_universitaria/informacion_academica/"
EDU = "Educación Secundaria Especialidad: "
PLANES = {
    "Administración de Turismo": "fa_adm_tur_p", "Negocios Internacionales": "fa_neg_int_p", "Ciencias de la Comunicación": "fccss_cie_com_p",
    "Contabilidad": "fcfc_con_p", "Biología": "fcnm_bio_p", "Estadística": "fcnm_est_p", "Matemática": "fcnm_mat_p", "Química": "fcnm_qui_p",
    "Derecho": "fdcp_der_p", "Educación Física": "fe_edu_fis_p", "Educación Inicial": "fe_edu_ini_p",
    "Educación Primaria": "fe_edu_pri_p", EDU + "Ciencias Histórico Sociales": "fe_edu_schs_p", EDU + "Ciencias Naturales": "fe_edu_scn_p",
    EDU + "Computación e Informática": "fe_edu_sci_p", EDU + "Inglés": "fe_edu_sii_p", EDU + "Lengua y Literatura": "fe_edu_sll_p",
    EDU + "Matemática y Física": "fe_edu_smf_p", "Antropología": "fh_ant_p", "Arqueología": "fh_arq_p", "Historia": "fh_his_p",
    "Lingüística": "fh_lin_p", "Ingeniería Electrónica": "fiei_ing_ele_p", "Ingeniería Informática": "fiei_ing_inf_p",
    "Ingeniería Mecatrónica": "fiei_ing_mec_p", "Ingeniería Ambiental": "figae_ing_amb_p", "Ingeniería Geográfica": "figae_ing_geo_p",
    "Ingeniería Agroindustrial": "fiis_ing_agr_p", "Ingeniería de Sistemas": "fiis_ing_sis_p", "Enfermería": "fmhu_enf_p", "Nutrición": "fmhu_nut_p",
    "Obstetricia": "fmhu_obs_p", "Ingeniería en Acuicultura": "fopca_ing_acu_p", "Ingeniería Alimentaria": "fopca_ing_ali_p",
    "Ingeniería Pesquera": "fopca_ing_pes_p", "Odontología": "fo_odo_p", "Psicología": "fps_psi_p", "Optometría": "ftm_opt_p",
}
# Grids whose text layer is broken or missing, read from the drawing of the page: one line per semester.
A_MANO = {
    "Enfermería": """
Inglés I; Taller de expresión oral y escrita; Estrategias de aprendizaje universitario; Razonamiento matemático; Pensamiento filosófico; Biofísica; Bioquímica; Psicología general y evolutiva
Inglés II; Globalización y realidad nacional; Metodología de la investigación científica; Taller de liderazgo y responsabilidad social; Biología; Anatomía humana; Microbiología y parasitología; Evolución de la enfermería profesional
Inglés III; Bioética en el ejercicio profesional; Desarrollo personal; Medio ambiente y salud; Innovación y emprendimiento; Proceso científico del cuidado de enfermería; Docencia en salud; Fisiología
Farmacología; Cuidado básico enfermero; Nutrición y dietoterapia; Estadística aplicada a la investigación; Cuidado enfermero en la salud de la mujer
Cuidado enfermero en la salud del recién nacido; Investigación científica enfermería I; Cuidados alternativos y complementarios; Cuidado enfermero en la salud del adulto y adulto mayor I; Epidemiología
Cuidado enfermero en la salud del adulto y adulto mayor II; Cuidado enfermero en la salud del niño y adolescente I; Investigación científica enfermería II
Cuidado enfermero en la salud del niño y adolescente II; Cuidado enfermero en salud mental y psiquiatría; Investigación científica enfermería III; Valoración y manejo de las lesiones por presión; Marco legal y políticas sociosanitarias del adulto mayor
Cuidado enfermero en emergencias y desastres; Salud familiar y comunitaria; Gestión de los servicios de salud y enfermería""",
    "Estadística": """
Inglés I; Lenguaje y comunicación; Filosofía y ética; Fundamentos de cálculo; Metodología del trabajo universitario; Matemática básica; Campo laboral de la estadística
Inglés II; Liderazgo y desarrollo personal; Medio ambiente y desarrollo sostenible; Tecnologías de la información y comunicación; Sociología; Matemática complementaria; Cálculo integral; Fundamentos de estadística
Inglés III; Psicología organizacional; Estadística; Geopolítica y realidad nacional; Metodología de la investigación científica; Álgebra lineal I; Cálculo de probabilidades I; Cálculo de varias variables
Economía general; Gestión y dirección de empresas; Base de datos y programación en estadística; Análisis real; Álgebra lineal II; Cálculo de probabilidades II
Bioestadística y epidemiología; Métodos numéricos; Inferencia estadística paramétrica; Demografía; Investigación operativa; Métodos estadísticos
Software estadístico; Inferencia estadística no paramétrica; Control estadístico de calidad; Muestreo I; Análisis exploratorio de datos
Muestreo II; Modelos lineales; Diseño y análisis de experimentos I; Estadística robusta; Teoría de decisiones estadísticas; Procesos estocásticos
Análisis de regresión; Diseño y análisis de experimentos II; Metodología de investigación en estadística; Investigación de mercados
Estadística bayesiana; Modelos econométricos; Análisis multivariado I
Análisis de series de tiempo; Minería de datos""",
    "Ingeniería de Sistemas": """
Inglés I; Lenguaje y comunicación; Filosofía y ética; Fundamentos de cálculo; Metodología de trabajo universitario; Matemática; Introducción a la ingeniería de sistemas
Inglés II; Liderazgo y desarrollo personal; Medio ambiente y desarrollo sostenible; Tecnologías de la información y comunicación; Sociología; Teoría de sistemas; Cálculo diferencial e integral; Fundamentos de programación I
Inglés III; Psicología organizacional; Estadística; Geopolítica y realidad nacional; Metodología de la investigación científica; Física; Ecuaciones diferenciales; Fundamentos de programación II
Programación aplicada I; Gestión contable; Estadística II; Investigación operativa; Electromagnetismo y electrónica básica; Matemáticas discretas
Programación aplicada II; Ingeniería de costos y presupuestos; Fundamentos de bases de datos; Ingeniería de procesos de negocios; Sistemas digitales y arquitectura de computadoras; Sistemas operativos; Dinámica de sistemas
Programación aplicada III; Administración financiera; Diseño de bases de datos; Ingeniería de requerimientos; Fundamentos de redes y conectividad; Arquitectura de software
Ingeniería de software; Investigación aplicada; Administración y gestión de bases de datos; Planeamiento de recursos empresariales; Arquitectura y conectividad de redes; Ingeniería del conocimiento; Simulación de sistemas
Taller de integración de sistemas; Tópicos especiales de internet de las cosas; Inteligencia de negocios; Seguridad en redes y sistemas de información; Inteligencia artificial
Evaluación de proyectos de TI; Tópicos especiales de Bigdata; Arquitectura empresarial; Ciberseguridad
Auditoría de sistemas de información; Gerencia de proyectos de TI; Fundamentos de business analytics; Tecnologías emergentes e innovación tecnológica""",
    "Educación Inicial": """
Inglés I; Lenguaje; Metodología del trabajo universitario; Filosofía general; Matemática; Sociología; Psicología general; Modelos pedagógicos
Inglés II; Comunicación y redacción académica; Lógica; Ética y responsabilidad social; Economía; Biología general; Legislación educativa; Innovaciones pedagógicas y entornos virtuales
Inglés III; Constitución y derechos humanos; Metodología de la investigación científica; Ecología y medio ambiente; Proceso histórico peruano; Epistemología; Sociología de la educación; Bases psicológicas del aprendizaje
Gestión de la innovación y el emprendimiento; Filosofía de la educación; Administración general; Didáctica general; Diagnóstico del desarrollo integral del niño; Expresión gráfico plástica; Educación para la salud materno infantil
Teoría curricular; Estadística general; Experiencias tempranas para niños de 0 a 3 años; Expresión y apreciación gráfico plástico infantil; Dramatización creativa; Habilidades musicales; Desarrollo socioemocional del niño
Investigación I; Planificación y programación curricular; Instrumentos de evaluación de aprendizaje; Experiencias comunicativas orales en niños de jardín; Dramatización y títeres; Producción musical para niños
Investigación II; Evaluación curricular; Estadística aplicada a la investigación; Expresión corporal en educación inicial; Educación en el movimiento del niño; Planificación curricular en cuna
Gestión educativa; Experiencias matemáticas para niños de jardín; Comprensión y producción de textos en jardín; Planificación curricular en jardín; Desarrollo del pensamiento prelógico
Seminario de desarrollo de proyectos educativos sociales; Evaluación de los aprendizajes en inicial; Educación inclusiva y transdisciplinaria; Experiencias científicas innovadoras para niños menores de 6 años; Trabajos con padres de familia; Adaptaciones curriculares
Proyección social comunitaria; Gestión de proyectos educativos; Planificación de proyectos educativos; Literatura infantil; Programas alternativos en educación inicial""",
    "Química": """
Inglés I; Lenguaje y comunicación; Filosofía y ética; Fundamentos de cálculo; Metodología del trabajo universitario; Matemática I; Biología
Inglés II; Liderazgo y desarrollo personal; Medio ambiente y desarrollo sostenible; Tecnologías de la información y comunicación; Sociología; Cálculo; Química general
Inglés III; Psicología organizacional; Estadística; Geopolítica y realidad nacional; Metodología de la investigación científica; Matemática II; Química inorgánica I
Ecuaciones diferenciales; Física I; Química inorgánica II; Química orgánica I
Cálculo vectorial; Física II; Química inorgánica III; Química orgánica II; Química analítica
Probabilidades; Física III; Química ambiental; Química orgánica III; Fisicoquímica I
Programación; Quimiometría; Química orgánica IV; Análisis instrumental I; Fisicoquímica II
Productos naturales I; Bioquímica I; Química cuántica I
Investigación en química""",
    "Arqueología": """
Inglés I; Lenguaje; Metodología del trabajo universitario; Filosofía general; Matemática; Proceso histórico peruano; Geografía general; Sociología
Inglés II; Lógica; Lingüística; Comunicación y redacción académica; Economía; Ecología y medio ambiente; Teoría antropológica; Informática aplicada a la arqueología I
Inglés III; Metodología de la investigación científica; Constitución y derechos humanos; Ética y responsabilidad social; Estadística aplicada a la investigación; Informática aplicada a la arqueología II; Zooarqueología; Iconografía
Metodología de las ciencias humanas; Taller de liderazgo y responsabilidad social; Paleografía siglos XVI - XVII; Etnografía andina; Etnohistoria del Perú siglo XVI; Semiótica de la imagen; Historia del arte americano
Arqueología andina I: los orígenes; Dibujo y topografía; Teoría arqueológica I; Seminario taller de campo I: métodos y técnicas; Conservación del material mueble; Patrimonio arqueológico y gestión cultural; Apreciación estética y musical
Arqueología andina II: formaciones sociales y religiosas; Métodos de investigación arqueológica I: excavaciones; Teoría arqueológica II; Arqueología del viejo mundo I; Seminario taller de campo I: reconocimiento de sitios arqueológicos; Investigación I; Gestión de la innovación y el emprendimiento
Arqueología andina III: diversidad social y política; Antropología física I; Arqueología del viejo mundo II; Diseño de proyectos de investigación arqueológica; Análisis de los asentamientos humanos; Investigación II; Arqueología amazónica I
Arqueología andina IV: estado y organización sociopolítica; Arqueología amazónica II; Arqueología física II: forense; Arqueología de América I: Norte y Mesoamérica; Arquitectura y urbanismo prehispánico; Arqueología histórica e industrial
Arqueología andina V: señoríos política i territorialidad; Gestión de la propiedad intelectual; Arqueología de América II: Sudamérica
Arqueología andina VI: Tahuantinsuyu; Museología; Evaluación del impacto ambiental; Arqueología de contrato""",
    "Antropología": """
Inglés I; Lenguaje; Metodología del trabajo universitario; Filosofía general; Matemática; Sociología; Antropología
Inglés II; Lógica; Comunicación y redacción académica; Economía; Ecología y medio ambiente; Diversidad cultural e interculturalidad en el Perú; Apreciación estética y musical
Inglés III; Metodología de la investigación científica; Constitución y derechos humanos; Ética y responsabilidad social; Proceso histórico peruano; Semiótica; Comprensión de lectura y crítica literaria; Metodología antropológica I
Geografía humana; Etnohistoria del Perú prehispánico; Cultura tradicional y folclore en el Perú; Inglés: comprensión de lectura; Análisis histórico del Perú contemporáneo; Estadística aplicada a las ciencias humanas; Metodología antropológica II
Etnología y etnografía; Pensamiento económico; Taller de forums participativos; Antropología visual; Etnomusicología; Paleografía; Idioma nativo I; Teoría antropológica
Aspectos ambientales y territorio (manejo de cuencas y bosques); Antropología física I: forense; Procesos y cambios sociales en el Perú; Antropología aplicada; Etnopsicología; Idioma nativo II; Gestión de la innovación y el emprendimiento; Investigación I
Antropología física II: criminalística y forense; Cambios sociales en el Perú y el mundo; Gestión del patrimonio cultural; Planificación y elaboración de proyectos de desarrollo; Idioma nativo III; Métodos participativos de trabajo social y relaciones comunitarias; Gestión de la propiedad intelectual; Investigación II
Cosmovisión andina y amazónica; Antropología rural urbana; Antropología jurídica; Antropología política: movimientos sociales; Idioma nativo IV
Antropología y educación intercultural; Antropología social: conflictos mineros y agua; Medicina tradicional (etnomedicina); Filosofía antropológica; Idioma nativo V""",
    "Historia": """
Inglés I; Lenguaje; Metodología del trabajo universitario; Filosofía general; Matemática; Sociología; Fundamentos de las ciencias humanas; Museos y monumentos históricos del Perú
Inglés II; Lógica; Comunicación y redacción académica; Economía; Ecología y medio ambiente; Estadística aplicada a la investigación; Introducción a la historia; Antropología andina y amazónica
Inglés III; Metodología de la investigación científica; Constitución y derechos humanos; Ética y responsabilidad social; Proceso histórico peruano; Archivística I; Teoría de la historia; Historia de las instituciones del Perú
Historia general del arte; Museología; Historia del mundo antiguo; Historia de América I: prehispánica; Historia andina prehispánica; Archivística II; Filosofía de la historia
Metodología de la investigación histórica I; Fuentes históricas I; Historia económica; Historia de América II: conquista y colonia; Historia del Perú: conquista y siglo XVII; Paleografía I; Historia del mundo (Europa medieval y moderna)
Metodología de la investigación histórica II; Fuentes históricas II; Historia económica del Perú; Historia de América III: independencia y república; Historia del Perú: siglo XVIII e independencia; Paleografía II; Historia de África y Asia colonial
Metodología de la investigación histórica III; Historiografía I; Historia conceptual e intelectual; Historia cultural; Historia del Perú republicano: 1826-1930; Historia del arte en el Perú; Historia de África y Asia poscolonial
Metodología de la investigación histórica IV; Historiografía II; Historia del pensamiento social y político del Perú; Historia del mundo contemporáneo; Historia del Perú republicano: 1930-actualidad
Historiografía peruana; Seminario: historia de los movimientos sociales de América Latina; Seminario: historia de los movimientos políticos de América Latina
Didáctica de la historia; Seminario: historia de los movimientos sociales en el Perú; Seminario: historia de los movimientos políticos en el Perú""",
}
# Names that come with letters lost or misprinted → what the page shows.
ARREGLOS = {
    "Relaciones inter laborales con personas de de habilidades d if er en c ia d as": "Relaciones interlaborales con personas de habilidades diferenciadas",
    "Training to urs nacional e internacional": "Training tours nacional e internacional",
    "Organización y administración de h os p ed aj es": "Organización y administración de hospedajes",
    "Gerencia deempresas multinacionales": "Gerencia de empresas multinacionales", "Biología celkular": "Biología celular", "Álgebral lineal II": "Álgebra lineal II",
    "Derecho constitucional p er u año": "Derecho constitucional peruano", "Anatomía huamana": "Anatomía humana", "Proceso históricos peruano": "Proceso histórico peruano",
    "Actividades físicas para dis capacitados y adulto mayor": "Actividades físicas para discapacitados y adulto mayor",
    "Arquitectura reparación y en samb la j e de computadoras": "Arquitectura reparación y ensamblaje de computadoras",
    "Aprendizaje cooperativo y entornos virtuales en la matemática y física didáctica de la matemática":
        "Aprendizaje cooperativo y entornos virtuales en la matemática y física; Didáctica de la matemática",
    "Seminario de dialectología del español p er u año": "Seminario de dialectología del español peruano",
    "Estrategias der ev it alización lingüística": "Estrategias de revitalización lingüística", "Psicología organzacional": "Psicología organizacional",
    "Diseño de control d if uso y redes neuronales": "Diseño de control difuso y redes neuronales", "Medioambiente y desarrollo sostén b le": "Medio ambiente y desarrollo sostenible",
    "Fotogrametría y foto interpretacóon digital": "Fotogrametría y fotointerpretación digital", "Gestión ambiental en la agroidustria": "Gestión ambiental en la agroindustria",
    "Refrigeraci ón y con g elación de alimentos": "Refrigeración y congelación de alimentos",
    "Proyecto integrador VIII: cap a c it a y emp o d era al íd er es de una comunidad": "Proyecto integrador VIII: capacita y empodera a líderes de una comunidad",
    "Neuro oculomotridad": "Neuro oculomotricidad", "Patología y semiología ocular del seg m ent o a n t er I or": "Patología y semiología ocular del segmento anterior",
    "Procedimientos clínicos en op to met r ía": "Procedimientos clínicos en optometría", "Patología y semiología del seg me n to pos te río r": "Patología y semiología del segmento posterior",
    "Exámenes especiales del segmento ante río r": "Exámenes especiales del segmento anterior", "Exámenes especiales del segmento post er I or": "Exámenes especiales del segmento posterior",
    "Derecho de contrataciones mercantil es": "Derecho de contrataciones mercantiles", "Sistemas digtales II": "Sistemas digitales II",
    "Derecho de gobierno locales y regionales": "Derecho de gobiernos locales y regionales", "Derecho bursatil y de titulo valores": "Derecho bursátil y de títulos valores",
    "Derecho bursátil y de título valores": "Derecho bursátil y de títulos valores",
    "Psicoprofilaxis obstétrica y estimulación pr en at al": "Psicoprofilaxis obstétrica y estimulación prenatal",
    "Optometría pedriátrica": "Optometría pediátrica",
}
DE_TEXTO = {p: c for p, c in PLANES.items() if p not in A_MANO}
CREDITOS = re.compile(r"(creditos?|cred)\.?:?(\d+)?$")
FUERA = re.compile(r"^e |electiv|certificacion|\bmencion\b|semestre|^c ?p ?\d|^c ?p |actividades culturales|^e ?\d|consolidado|creditos ?:|practicas? (pre|profes)|internado|externado|tesis|trabajo de investig|^total")


def renglones(palabras: list[dict]) -> str:
    filas: list[list] = []
    for x in sorted(palabras, key=lambda x: x["cy"]):
        if filas and abs(filas[-1][0] - x["cy"]) < (x["bottom"] - x["top"]) * .45:
            filas[-1][1].append(x)
        else:
            filas.append([x["cy"], [x]])
    return " ".join(y["text"] for _, f in filas for y in sorted(f, key=lambda y: y["x0"]))


def columnas_de(palabras: list[dict], lineas: list[tuple[float, float, float]]) -> list[list[tuple[int | None, str]]]:
    """[[(order number, name) per box] per semester]."""
    cajas = []
    for c in palabras:
        if not CREDITOS.match(plano(c["text"])):
            continue
        y = c["top"] - 2.5
        xs = sorted({x for x, a, b in lineas if a - 1 <= y <= b + 1})
        izq, der = [x for x in xs if x <= c["x0"] + 1], [x for x in xs if x > c["x1"] + 3]
        # the first line after "CRÉDITOS" only separates its number: the box ends after it (the number can be missing, and that line can be double)
        valor = [x["x1"] for x in palabras if izq and der and abs(x["cy"] - c["cy"]) < 2 and re.fullmatch(r"\d{1,2}", x["text"])
                 and der[0] - 1 <= x["x0"] < der[0] + (der[0] - izq[-1]) * .5]
        if valor:
            der = [x for x in der if x > min(valor)]
        if izq and der:
            cajas.append((izq[-1], der[0], c))
    if len(cajas) < 10:
        return []
    ancho, columnas = sorted(b - a for a, b, _ in cajas)[len(cajas) // 2], []
    for caja in sorted(cajas, key=lambda t: t[0]):
        if columnas and caja[0] - columnas[-1][0][0] < ancho * .35:
            columnas[-1].append(caja)
        else:
            columnas.append([caja])
    salida = []
    for col in columnas:
        arriba, lista = 0.0, []
        for a, b, c in sorted(col, key=lambda t: t[2]["cy"]):
            dentro = [x for x in palabras if a - 1 <= x["cx"] <= b + 1 and arriba < x["cy"] < c["cy"] - 1.5]
            numeros = sorted((x for x in dentro if re.fullmatch(r"\d{1,2}", x["text"])), key=lambda x: x["cy"])
            y0 = numeros[0]["cy"] if numeros else arriba
            nombre = [x for x in dentro if x["cy"] > y0 - 2 and not re.fullmatch(r"[\d,;.\-/]+|req\w*\.?:?", plano(x["text"]))
                      and not re.fullmatch(r"[\d,;.\-/]+", x["text"])]
            lista.append((int(numeros[0]["text"]) if numeros else None, renglones(nombre)))
            arriba = c["cy"] + 1.5
        salida.append(lista)
    return salida


def unir(texto: str) -> tuple[float, str]:
    """"COMUNICAC IÓN" → "COMUNICACIÓN": the cheapest way of joining neighbours into known words, with its cost."""
    p, conocidas = texto.split(), _formas()

    def costo(i: int, j: int) -> float:
        junta = plano("".join(p[i:j])).strip(".,:()-")
        if re.fullmatch(r"[ivx]+|[yeoau]|\W*|\d+", junta):
            return 1.4
        if junta in conocidas:
            return 1.0 if j - i == 1 or any(plano(x).strip(".,:()-") not in conocidas or len(x) < 3 for x in p[i:j]) else 9.0
        return 3.0 + len(junta) * (1 if j - i > 1 else .6)

    mejor: list[tuple[float, list[str]]] = [(0.0, [])]
    for j in range(1, len(p) + 1):
        mejor.append(min(((mejor[i][0] + costo(i, j), mejor[i][1] + ["".join(p[i:j])]) for i in range(max(0, j - 16), j)), key=lambda t: t[0]))
    return mejor[-1][0], " ".join(mejor[-1][1])


def grilla(ruta: str) -> list[list[tuple[int | None, str]]]:
    import pdfplumber
    logging.disable(logging.CRITICAL)
    salida: list[list[tuple[int | None, str]]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            ps = pagina.extract_words(x_tolerance=1.5)
            for x in ps:
                x["cx"], x["cy"] = (x["x0"] + x["x1"]) / 2, (x["top"] + x["bottom"]) / 2
            if sum(plano(x["text"]).startswith("semestre") for x in ps) < 8 or sum(bool(CREDITOS.match(plano(x["text"]))) for x in ps) < 30:
                continue
            cols = columnas_de(ps, [(e["x0"], e["top"], e["bottom"]) for e in pagina.edges if e["orientation"] == "v" and e["bottom"] - e["top"] > 2])
            salida = [a + b for a, b in zip(salida, cols)] if len(salida) == len(cols) else salida or cols
    return salida


def leer(clave: str) -> tuple[str, list[tuple[int, int | None, str]]]:
    """(document, [(semester, order number, name)]) from the plan or, when it is an image, from the grid."""
    opciones: list[tuple[int, float, str, list]] = []
    limpios: dict[str, tuple[float, str]] = {}  # the same name can come clean in one document and in pieces in the other
    for carpeta in ("plan_estudio", "malla_curricular"):
        archivo = "fiei_ing_inf_mod_p" if carpeta == "malla_curricular" and clave == "fiei_ing_inf_p" else clave
        url = f"{BASE}{carpeta}/pregrado/{archivo}.pdf"
        try:
            cols = grilla(planes.descargar(url))
        except Exception:  # not a PDF, or one pdfplumber cannot open
            continue
        filas, costo = [], 0.0
        for s, col in enumerate(cols, 1):
            for n, t in col:
                if t:
                    u = unir(t)
                    letras = re.sub(r"\W", "", plano(t))
                    limpios[letras] = min(u, limpios.get(letras, u))
                    filas.append((s, n, u[1]))
                    costo += u[0]
        if len(cols) >= 10:
            opciones.append((len({n for _, n, t in filas if n and not FUERA.search(plano(t))}), costo, url, filas))
    if not opciones:
        return "", []
    completo = max(o[0] for o in opciones)
    _, _, url, filas = min((o for o in opciones if o[0] >= completo - 1), key=lambda o: o[1])  # both print the same courses: the one with fewer broken words
    return url, [(s, n, limpios[re.sub(r"\W", "", plano(t))][1]) for s, n, t in filas]


def limpio(texto: str) -> str:
    texto = re.sub(r"\s*\(+C ?P[\d. ]*\)", "", texto.upper())  # compulsory courses that also count for a certificate
    t = re.sub(r"(?i)\b(de|a)la\b", r"\1 LA", re.sub(r"(?i)\b(taller|seminario|trabajo|desarrollo|gestión|evaluación|formulación)de\b", r"\1 DE", texto.upper()))
    n = con_acentos(re.sub(r"\s+([:,;])\s*", r"\1 ", t)).rstrip(" .:")
    return re.sub(r"\b(perú|peru|américa|asia|áfrica|amazonía)\b", lambda m: "Perú" if m[0][0] == "p" else m[0].capitalize(), n).replace(" 3d ", " 3D ").replace("(a &b)", "(A&B)")


def a_mano(programa: str) -> tuple[str, list[tuple[int, str]]]:
    lineas = A_MANO[programa].strip().split("\n")
    return f"{BASE}malla_curricular/pregrado/{PLANES[programa]}.pdf", [(s, n.strip()) for s, l in enumerate(lineas, 1) for n in l.split(";")]


def materias(filas: list[tuple[int, int | None, str]]) -> list[tuple[int, str]]:
    salida, vistas = [], set()
    for semestre, numero, texto in filas:
        p = plano(texto)
        if numero is None or FUERA.search(p) or NO_SON.search(p) or p in vistas or len(p) < 4:
            continue
        if FUERA.search(plano(limpio(texto))):
            continue
        for nombre in ARREGLOS.get(limpio(texto), limpio(texto)).split("; "):
            if plano(nombre) not in vistas:
                vistas.add(plano(nombre))
                salida.append((semestre, nombre))
    return salida


def main(destino: str) -> None:
    with ProcessPoolExecutor(4) as grupo, open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        leidos = {p: (u, materias(filas)) for (p, _), (u, filas) in zip(DE_TEXTO.items(), grupo.map(leer, DE_TEXTO.values()))}
        for programa in PLANES:
            url, lista = leidos.get(programa) or a_mano(programa)
            print(f"{programa}: {len(lista)} materias, {len({s for s, _ in lista})} semestres")
            for semestre, nombre in lista:
                w.writerow(["PER", "21", programa, "grado", (semestre + 1) // 2, f"ciclo {semestre}", nombre, url] + [""] * (len(planes.COLUMNAS) - 8))


if __name__ == "__main__":
    main(sys.argv[1])
