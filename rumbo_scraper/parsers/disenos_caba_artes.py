"""The City of Buenos Aires' art schools: each one's Plan Curricular Institucional (PCI), as the Boletín Oficial publishes
the resolution of the Subsecretaría de Planeamiento e Innovación Educativa that approves it.

A PCI lists its curricular units by field and block (format, annual or term, hours) with no year: the units go in
without one. The table breaks its names over lines and pages, so it is transcribed by eye from the annex and taken only
while the file is that exact annex (md5) and the verifier finds every name in its own reading of it.
"""
import hashlib
from pathlib import Path

from rumbo_scraper.parsers.disenos_santa_fe import _dichas


def _transcripto_sin_anio(huella, nombres):
    filas = [(n.strip(), None) for n in nombres.split(";") if n.strip()]

    def lector(ruta):
        if hashlib.md5(Path(ruta).read_bytes()).hexdigest() != huella:
            return []
        return [] if _dichas(ruta, [n for n, _ in filas]) else filas

    lector.ruta = lector.lento = True
    lector.filas, lector.huella = filas, huella
    return lector


# The general field and the teaching practice of the Lola Mora school's two PCIs (Res. 47 and 48/SSPLINED/16, both in
# the Boletín's annex of 30/3/2016; Res. 227/SSPLINED/18 republished the Grabado one with the same units). The four
# "Actualización Permanente Integral" are seminars and a workshop on Tecnologías, Arte e Identidad, Arte y Ciudadanía
# and Laboratorio de Proyecto y Curaduría.
_LOLA_MORA_GENERAL = (
    "Pedagogía;Didáctica General;Psicología de la Educación;Educación en la Diversidad;Educación Sexual Integral;"
    "Políticas Educativas;Historia de la Educación Argentina;Arte y Sociedad;Gestión Cultural;Sociología;"
    "Apreciación Estética;Filosofía y Teorías Estéticas;TIC, Arte y Educación;Actualización Permanente Integral I;"
    "Actualización Permanente Integral II;Actualización Permanente Integral III;Actualización Permanente Integral IV;"
    "Configuración I;Configuración II;Sistemas de Color;Teorías de la Imagen;Dibujo Integral I;Dibujo Integral II;"
    "Dibujo Integral III;Dibujo Integral IV;Arte Digital y Multimedia;Materiales y Procedimientos;")
_LOLA_MORA_FINAL = (
    "Integración y Experimentación I;Integración y Experimentación II;Arte Contemporáneo;"
    "Arte Argentino y Latinoamericano;Arte Argentino y de las Naciones de América;Didáctica de las Artes Visuales I;"
    "Didáctica de las Artes Visuales II;Didáctica de las Artes Visuales III;Proyecto de Práctica I;"
    "Proyecto de Práctica II;Proyecto de Práctica III;Proyecto de Práctica IV;Proyecto de Práctica V;"
    "Proyecto de Práctica VI;Proyecto de Práctica VII")
_ANEXO_20160330 = "59abd50f773640441f68c32eb4f8c8eb"

plan_caba_lola_mora_pintura = _transcripto_sin_anio(
    _ANEXO_20160330, _LOLA_MORA_GENERAL + "Pintura I;Pintura II;Pintura III;Pintura IV;" + _LOLA_MORA_FINAL)
plan_caba_lola_mora_pintura.__name__ = "plan_caba_lola_mora_pintura"
plan_caba_lola_mora_grabado = _transcripto_sin_anio(
    _ANEXO_20160330, _LOLA_MORA_GENERAL + "Grabado I;Grabado II;Grabado III;Grabado IV;" + _LOLA_MORA_FINAL)
plan_caba_lola_mora_grabado.__name__ = "plan_caba_lola_mora_grabado"

# The Fernando Arranz school's Profesorado de Artes Visuales con Orientación en Cerámica (Res. 166/SSPLINED/16, annex
# of 10/6/2016): 54 units, the same as the PCI the City's page of the career links today.
plan_caba_arranz_ceramica = _transcripto_sin_anio("734fa4ca23f15363a78721924842d8ce", (
    "Pedagogía;Didáctica General;Psicología de la Educación;Enseñanza para la Diversidad;Educación Sexual Integral;"
    "Políticas Educativas;Historia de la Educación Argentina;Arte y Sociedad;Gestión Cultural;Sociología;"
    "Apreciación Estética;Filosofía y Teorías Estéticas;TIC, Arte y Educación;Informática aplicada a las Artes;"
    "Lenguaje Visual I;Lenguaje Visual II;Bidimensión en la pintura;Historia del arte cerámico I;"
    "Historia del arte cerámico II;Historia del arte cerámico III;Arte y cerámica contemporánea;Decoración Cerámica I;"
    "Decoración Cerámica II;Decoración Cerámica III;Decoración Cerámica IV;Modelado Cerámico I;Modelado Cerámico II;"
    "Modelado Cerámico III;Modelado Cerámico IV;Moldería Cerámica I;Moldería Cerámica II;Serialización Cerámica;"
    "Alfarería I;Alfarería II;Alfarería III;Alfarería IV;Química Aplicada a la Cerámica;Tecnología Cerámica I;"
    "Tecnología Cerámica II;Alta Temperatura;Dibujo I;Dibujo II;Dibujo III;Dibujo IV;Mural en espacio público;Grabado;"
    "Didáctica de las Artes Visuales I;Didáctica de las Artes Visuales II;Proyecto de Práctica I;Proyecto de Práctica II;"
    "Proyecto de Práctica III;Proyecto de Práctica IV;Proyecto de Práctica V;Proyecto de Práctica VI"))
plan_caba_arranz_ceramica.__name__ = "plan_caba_arranz_ceramica"
