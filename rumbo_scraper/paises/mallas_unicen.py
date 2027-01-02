"""Bolivia: Universidad Central (UNICEN). Each career's page gives its plan as a picture with a box per semester; they are transcribed
here. "Trabajo Final de Grado", a box after the last semester with no semester of its own, is left out.

    python -m rumbo_scraper.paises.mallas_unicen SALIDA.tsv
"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_umsa import leer as leer_malla

UNICEN = "universidad-central"
DESCARGA = "https://unicen.edu.bo/?jet_download="

# (programme, file, "semester: subject; ...")
PLANES = [
    ("Administración de Empresas", "9051e13f9a7b88b71043c32072c4d8eaf67fd5dc", """
1: Administración I; Álgebra; Cálculo I; Computación I; Comunicación Administrativa; Contabilidad Básica; Economía General y Política
2: Administración II; Cálculo II; Computación II; Contabilidad Intermedia; Estadística; Matemática Financiera; Microeconomía
3: Contabilidad de Costos; Derecho Empresarial y Comercial; Estadística Avanzada; Investigación de Operaciones I; Marketing I; Macroeconomía; Sistemas Administrativos
4: Costos para Decisiones; Derecho del Trabajo y Seguridad Social; Gestión de Producción; Investigación de Operaciones II; Marketing II; Modelos Organizacionales
5: Análisis e Interpretación de Estados Financieros; Control de Gestión; Introducción a la Investigación Científica; Investigación de Mercados I; Presupuestos; Seminario de Actualización
6: Administración Pública; Comercio Internacional I; Finanzas I; Gestión del Capital Humano; Mercado de Valores; Planificación Estratégica
7: Comercio Internacional II; E-Commerce; Finanzas II; Gestión de la Calidad; Logística Empresarial; Metodología de la Investigación Científica; Preparación y Evaluación de Proyectos
8: Administración Financiera; Dirección Ejecutiva; Gestión de Emprendimientos; Marketing Digital; Negociaciones; Práctica Pre-Profesional; Taller Integral de Negocios
"""),
    ("Administración de Empresas Turísticas, Hoteleras y Gastronómicas", "4c372bd3397223a4b4ef4d13aadf982dc46ab9b8", """
1: Administración I; Antropología General; Computación I; Contabilidad Básica; Economía General y Política; Tecnología de Alimentos I; Teorías y Escuelas del Turismo
2: Administración II; Contabilidad Intermedia; Estadística; Higiene y Seguridad; Historia de Bolivia; Oferta Turística Nacional; Tecnología de Alimentos II
3: Administración Hotelera I; Contabilidad de Costos; Empresa de Viajes I; Marketing I; Oferta Turística Internacional; Tecnología de Alimentos III; Sociología I
4: Administración Hotelera II; Contabilidad para Empresas Hoteleras y Gastronómicas; Empresa de Viajes II; Marketing de Servicios Turísticos y Hoteleros; Ordenamiento Territorial; Organización de Eventos; Tecnología de Alimentos IV
5: Ecoturismo I; Introducción a la Investigación Científica; Investigación de Mercados I; Legislación Turística; Planificación Turística I; Presupuestos; Tecnología de Alimentos V
6: Administración Hotelera III; Atención al Cliente; Ecoturismo II; Gestión del Capital Humano; Planificación Turística II; Tecnología de Alimentos VI
7: Gestión de Emprendimientos; Metodología de la Investigación Científica; Preparación y Evaluación de Proyectos; Seminario de Actualización; Turismo Rural y Comunitario; Taller de Proyectos Turísticos
8: Taller de Gastronomía; Taller de Hotelería; Taller de Turismo
"""),
    ("Contaduría Pública", "63fca695cbbf3b07757776381bbc4c76f8c030c6", """
1: Administración I; Álgebra; Cálculo I; Computación I; Contabilidad Básica; Derecho Empresarial y Comercial; Economía General y Política
2: Administración II; Computación II; Contabilidad Intermedia; Estadística; Matemática Financiera; Microeconomía
3: Contabilidad Computarizada; Contabilidad de Costos; Contabilidad de Sociedades; Derecho Tributario y Financiero; Investigación de Operaciones I; Macroeconomía; Presupuestos
4: Contabilidad Agropecuaria; Contabilidad de Servicios; Contabilidad Integrada; Contabilidad Minera y Petrolera; Costos para Decisiones; Gestión del Capital Humano; Organización y Métodos
5: Análisis e Interpretación de Estados Financieros; Contabilidad de Entidades Financieras; Gabinete de Contabilidad; Gabinete de Costos; Introducción a la Investigación Científica; Seminario de Actualización I
6: Administración Financiera; Auditoría de Sistemas; Auditoría Financiera I; Comercio Internacional I; Derecho del Trabajo y Seguridad Social; Finanzas I
7: Auditoría Administrativa; Auditoría Financiera II; Auditoría Tributaria I; Gestión de Emprendimientos; Metodología de la Investigación Científica; Preparación y Evaluación de Proyectos
8: Auditoría Forense; Auditoría Gubernamental; Auditoría Tributaria II; Gabinete de Auditoría; Práctica Pre-Profesional; Seminario de Actualización II
"""),
    ("Derecho y Ciencias Jurídicas", "f2984d8edc230b1b1d9aa373386284c96510b919", """
1: Computación I; Criminología y Victimología; Derecho Romano; Filosofía Jurídica y Ética Profesional; Introducción al Derecho; Teorías del Estado
2: Derecho Civil I; Derecho Constitucional I; Derecho Indígena y Comunitario; Derecho Penal I; Psicología Jurídica; Sociología Jurídica
3: Derecho Civil II; Derecho Constitucional II; Derecho Informático; Derecho Penal II; Derecho Tributario y Financiero; Derechos Humanos; Medicina Legal y Criminalística
4: Derecho Autonómico y Legislación Municipal; Derecho Civil III; Derecho Comercial I; Derecho de Familia y Legislación del Niño, Niña y Adolescente; Derecho del Trabajo y Seguridad Social; Derecho Notarial y Registral; Derecho Procesal Constitucional
5: Derecho Civil IV; Derecho Comercial II; Derecho Internacional Público; Derecho Procesal Civil y Organización Judicial; Derecho Procesal Penal; Introducción a la Investigación Científica; Oratoria Jurídica y Forense
6: Derecho Administrativo; Derecho Bancario, Bursátil y Seguros; Derecho Civil V; Derecho de los Recursos Naturales Renovables; Derecho Internacional Privado; Derecho Procesal y Procedimiento Civil; Procedimiento Penal y Ministerio Público
7: Argumentación Jurídica y Técnicas de Litigación; Derecho Agrario; Derecho de los Recursos Naturales No Renovables; Medios Alternos de Solución de Conflictos; Metodología de la Investigación Científica; Práctica Forense Civil I; Práctica Forense Penal I
8: Derecho Aduanero y Comercio Internacional; Gestión de Emprendimientos; Práctica Forense Civil II; Práctica Forense Penal II; Práctica Pre-Profesional; Procuraduría y Defensa Legal del Estado; Seminario de Actualización
"""),
    ("Fisioterapia y Kinesiología", "5af6a76022fd96a326d373aedd0018312f2e5f88", """
1: Anatomía Kinésica I; Biofísica; Ética Profesional y Relaciones Humanas; Primeros Auxilios; Psicología Médica; Sistemas Orgánicos del Cuerpo Humano
2: Anatomía Kinésica II; Biomecánica Articular; Desarrollo Psicomotor; Fisiología Articular; Fisiología Humana; Patología General
3: Anatomía Palpatoria; Biomecánica del Aparato Locomotor; Examen Clínico; Introducción a la Investigación Científica; Neurofisiología; Patología Traumatológica; Terapias Complementarias
4: Bioestadística; Diagnóstico por Imágenes; Fisiopatología; Fisioterapia I; Kinesioterapia Deportiva; Kinesioterapia Manual; Neurología
5: Biomecánica Aplicada; Ergonomía Aplicada; Fisiología del Ejercicio; Fisioterapia II; Kinefilaxia; Medios Tecnológicos Aplicados a la Disfuncionalidad; Patología Cardiorrespiratoria y Renal
6: Clínica Kinésico Física I; Evaluación Cardiorrespiratoria; Evaluación Clínica Funcional del Movimiento; Evaluación Neurológica; Farmacología Aplicada; Psicomotricidad y Estimulación Adecuada
7: Clínica Kinésico Física II; Fisioterapia III; Kinesioterapia Neurológica; Metodología de la Investigación Científica; Patología por Especialidades; Terapia Cardiorrespiratoria y UTI; Terapia Manual I
8: Clínica Kinésico Física III; Gestión de Emprendimientos; Kinesioterapia Estética y Dermatofuncional; Seminario de Actualización; Técnicas y Métodos en Kinesioterapia; Terapia Manual II
"""),
    ("Ingeniería Comercial", "879ec384a5bb2284b31b2c4e8964eba284c68842", """
1: Administración I; Álgebra; Cálculo I; Computación I; Contabilidad Básica; Economía General y Política; Introducción a la Ingeniería Comercial
2: Administración II; Cálculo II; Computación II; Contabilidad Intermedia; Estadística; Matemática Financiera; Microeconomía
3: Contabilidad de Costos; Derecho Empresarial y Comercial; Estadística Avanzada; Investigación de Operaciones I; Marketing I; Macroeconomía; Sistemas Administrativos
4: Comportamiento del Consumidor; Costos para Decisiones; Derecho del Trabajo y Seguridad Social; Gestión de Producción; Investigación de Operaciones II; Marketing II; Publicidad
5: Econometría; Introducción a la Investigación Científica; Investigación de Mercados I; Marketing III; Merchandising; Presupuestos
6: Comercio Internacional I; Finanzas I; Gestión de Ventas; Gestión del Capital Humano; Investigación de Mercados II; Marketing IV; Mercado de Valores
7: Comercio Internacional II; E-Commerce; Finanzas II; Marketing de Servicios y Social; Metodología de la Investigación Científica; Preparación y Evaluación de Proyectos; Seminario de Actualización
8: Dirección Ejecutiva; Gestión de Emprendimientos; Marketing Digital; Marketing Internacional; Negociaciones; Práctica Pre-Profesional; Taller Integral de Negocios
"""),
    ("Ingeniería Financiera", "02e9b65f642e3a958fb4ea80e5f75a8dae3feed2", """
1: Administración I; Álgebra; Cálculo I; Computación I; Contabilidad Básica; Derecho Empresarial y Comercial; Economía General y Política
2: Administración II; Computación II; Contabilidad Intermedia; Estadística; Matemática Financiera; Microeconomía
3: Contabilidad Computarizada; Contabilidad de Costos; Contabilidad de Sociedades; Derecho Tributario y Financiero; Investigación de Operaciones I; Macroeconomía; Presupuestos
4: Contabilidad Agropecuaria; Contabilidad de Servicios; Contabilidad Integrada; Contabilidad Minera y Petrolera; Costos para Decisiones; Gestión del Capital Humano; Organización y Métodos
5: Análisis e Interpretación de Estados Financieros; Contabilidad de Entidades Financieras; Estadística Avanzada; Gabinete de Contabilidad; Gabinete de Costos; Introducción a la Investigación Científica
6: Administración Pública; Auditoría Financiera I; Comercio Internacional I; Finanzas I; Gestión de Emprendimientos; Mercado de Valores
7: Auditoría Financiera II; Econometría; Finanzas II; Metodología de la Investigación Científica; Modelos Financieros; Preparación y Evaluación de Proyectos
8: Administración Financiera; Elementos de Gestión Financiera; Finanzas Internacionales; Finanzas Públicas; Modelos de Programación Financiera; Práctica Pre-Profesional; Seminario de Actualización
"""),
    ("Medicina", "46a531304b9ae0ea62533d924b57a7a00812b731", """
1: Anatomía Humana I; Genética; Histología I; Idioma Nativo I; Informática Médica; Inglés I
2: Anatomía Humana II; Biofísica; Histología II; Embriología; Idioma Nativo II; Inglés II; Introducción a la Investigación Científica
3: Bioquímica I; Fisiología I; Inglés III; Microbiología I; Patología I; Psicología Médica; Salud Pública I
4: Bioquímica II; Ética Médica; Fisiología II; Microbiología II; Parasitología; Patología II; Salud Pública II
5: Farmacología y Terapéutica I; Fisiopatología I; Imagenología I; Inmunología I; Patología III; Salud Pública III; Semiología General y Especial I
6: Farmacología y Terapéutica II; Fisiopatología II; Inmunología II; Anestesiología; Imagenología II; Semiología General y Especial II; Técnica Quirúrgica
7: Cirugía I; Ginecología y Obstetricia I; Medicina Interna I (Cardiología); Medicina Interna I (Neumología); Oftalmología; Pediatría I; Traumatología y Ortopedia
8: Epidemiología; Cirugía II; Ginecología y Obstetricia II; Medicina Interna I (Nefrología); Medicina Interna I (Reumatología); Otorrinolaringología; Pediatría II
9: Cirugía III; Ginecología y Obstetricia III; Medicina Interna II (Gastroenterología); Medicina Interna II (Infectología); Neurología y Neurocirugía; Pediatría III; Urología
10: Administración de Hospitales; Dermatología; Ginecología y Obstetricia IV; Medicina Interna II (Endocrinología); Medicina Interna II (Hematología); Medicina Legal; Psiquiatría
11: Clínica Médica; Clínica Quirúrgica; Clínica Pediátrica; Clínica Gineco Obstetra
"""),
    ("Propaganda, Publicidad y Marketing", "d0734e6c952645effaf3c38ff1728ff16514faa7", """
1: Administración I; Computación I; Creatividad; Economía General y Política; Marketing I; Sociología I; Taller de Diseño
2: Comunicación I; Diseño Gráfico I; Estadística; Lenguaje Audiovisual; Marketing II; Psicología Social I; Publicidad
3: Comunicación II; Diseño Gráfico II; Investigación de Mercados I; Marketing III; Producción y Edición I; Publicidad Estratégica; Redacción Publicitaria
4: Fotografía; Investigación de Mercados II; Marketing IV; Producción y Edición II; Psicología Publicitaria; Semiología Publicitaria; Taller de Publicidad Digital y Online (Multimedia)
5: Campañas Publicitarias; Derecho Empresarial y Comercial; Introducción a la Investigación Científica; Merchandising; Propaganda I; Publicidad Audiovisual; Taller de Fotografía Publicitaria
6: Comportamiento del Consumidor; Gestión de Ventas; Imagen e Identidad Visual; Propaganda II; Taller de Campañas Publicitarias; Taller de Publicidad Audiovisual
7: Campañas Sociales; E-Commerce; Ética Profesional en la Comunicación Comercial; Gestión de Emprendimientos; Marketing de Servicios y Social; Metodología de la Investigación Científica; Seminario de Actualización
8: Dirección Ejecutiva; Marketing Digital; Marketing Internacional; Práctica Pre-Profesional; Proyectos Publicitarios; Taller de Campañas Sociales
"""),
    ("Psicología", "0c18a334bd0969ecb47e93d40a7eecbf9bcc64cc", """
1: Administración I; Antropología General; Computación I; Escuelas Psicológicas; Ética Profesional; Filosofía; Sociología I
2: Entrevista Psicológica; Estadística; Formación Social Boliviana I; Psicoanálisis; Psicofisiología; Psicología Experimental y Modificación de la Conducta; Psicología Sistémica
3: Evaluación Psicológica I; Facilitación y Psicología de Grupos; Neuropsicología Clínica I; Psicología Cognitivo Conductual; Psicología de la Enseñanza; Psicología del Desarrollo I; Psicología Laboral
4: Evaluación Psicológica II; Neuropsicología Clínica II; Psicología del Aprendizaje; Psicología del Desarrollo II; Psicología Social I; Psicología Organizacional I; Psicopatología I
5: Criminología y Victimología; Evaluación Psicológica III; Introducción a la Investigación Científica; Psicología Educativa I; Psicología Social II; Psicología Organizacional II; Psicopatología II
6: Dotación de Personal; Elaboración y Evaluación de Proyectos Sociales; Gestión del Capital Humano; Psicodiagnóstico; Psicología de la Educación Especial; Psicología Educativa II; Psicología Forense
7: Intervención Organizacional; Intervención Psicoeducativa; Metodología de la Investigación Científica; Peritaje Psicológico; Psicología Clínica; Psicología Clínica Infanto Juvenil; Terapias Breves y Alternativas
8: Gestión de Emprendimientos; Práctica Pre-Profesional; Psicología Comunitaria; Seminario de Actualización; Terapia Psicoanalítica; Terapia Cognitivo Conductual; Terapia Sistémica
"""),
]


def filas() -> list[tuple]:
    return [fila for programa, archivo, malla in PLANES for fila in leer_malla(UNICEN, programa, "grado", DESCARGA + archivo, malla)]


def main() -> None:
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(filas())
    print(len(filas()), "filas,", len(PLANES), "programas")


if __name__ == "__main__":
    main()
