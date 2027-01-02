# Diseños curriculares de Corrientes en la DGES (superior.mec.gob.ar)

El host `superior.mec.gob.ar` ya es oficial para el cargador (`HOSTS_DE_LA_EDUCACION`). Su centro de documentación
(`https://superior.mec.gob.ar/documentacion`) lista ~50 diseños de la provincia en
`/documento/02-documentos/curriculares/{profesorado,tecnicaturas}/` y `/subidos/`. Estado al 2026-12-24
(ofertas de terciarios de Corrientes sin plan entre paréntesis):

| Carrera (ofertas) | Archivo | Estado |
|---|---|---|
| Tec. Bibliotecología (4) | tecnicaturas/DC-Tec-Bibliotecologia.pdf | CARGADO (3 institutos), `plan_corrientes_bibliotecologia` |
| Prof. Historia (8) | profesorado/DC-Prof-Historia-Rm-4657-2015.pdf (8,5 MB) | escaneo; el OCR rompe 6 nombres. La edición limpia está en `www.mec.gob.ar/descargas/.../ProfesoradoHistoria.pdf` (lector `plan_corrientes_historia`, 35 materias, dormido): necesita aprobar `mec.gob.ar` como host |
| Prof. Educación Física (5) | profesorado/DC-Prof-EduFisica-Rm-2614-2015.pdf (11,6 MB) | escaneo (OCR) |
| Prof. Educación Especial (5) | profesorado/DC-Prof-EduEspecial{DiscIntel-Rm-2618,Ciegos-Rm-2615,Sordos-Rm-2613}-2015.pdf | escaneos (OCR); Discapacidad Intelectual ya tiene entrada |
| Prof. Ciencias de la Administración (4) | profesorado/DC-Prof-CienciasAdministracion-Rm-4968-2015.pdf (15,5 MB) | escaneo (OCR) |
| Prof. Economía (4) | profesorado/DC-Prof-Economia-Rm-4593-2015.pdf (16,6 MB) | escaneo (OCR) |
| Prof. Geografía (4) | profesorado/DC-Prof-Geografia-Rm-3318-2014.pdf (9,5 MB, OCR con errores) y DC-Prof-Goegrafia-Rm-3191-2024.pdf (54 MB, más de 50 MB: no se baja sin permiso) | pendiente |
| Prof. Educación Tecnológica (3) | profesorado/DC-Prof-EduTecnologica-Rm-4172-2016.pdf (16,7 MB) | escaneo (OCR) |
| Tec. Administración Pública (6) | subidos/DISENO---Tecnicatura-Superior-en-Administracion-Publica-orientada-al-Desarrollo-Local.pdf | texto, pero la tabla es una grilla por cuatrimestres: el año sale de la columna |
| Tec. Logística (5) | tecnicaturas/DC-Tec-Logistica.pdf | escaneo (sin texto) |
| Tec. Seguridad Vial (1), Gastronomía, Hotelería, Turismo, Forestal, Higiene y Seguridad, Ciencia de Datos, Infraestructura | tecnicaturas/DC-Tec-*.pdf, subidos/DISENO-T.S.-INFRAESTRUCTURA-INFORMATICA.pdf | con texto; plantilla de fichas ("Denominación:" y "Ubicación en el diseño curricular: N° Año") en Gastronomía y Seguridad Vial; las demás cada una con su plantilla |

Plantilla de Bibliotecología (tabla "Unidades curriculares que componen la estructura curricular, organizadas en años",
fila numerada con régimen "Cuat 1º"): se transcribió por año porque `plan_numeradas_corrientes` no toma ese régimen.
Los escaneos tardan minutos por OCR (`_texto_del_pdf`) y su lectura queda guardada; transcribir por año con
`_transcripto` (nombres que el OCR no confirma solo entran con aceptación del usuario).
