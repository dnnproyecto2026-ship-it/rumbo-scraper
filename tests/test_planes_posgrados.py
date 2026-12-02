import unittest

class PaginasRepetidas(unittest.TestCase):
    def test_una_pagina_de_plan_usada_por_dos_programas_no_es_de_ninguno(self):
        from rumbo_scraper.database.planes_posgrados import sin_paginas_repetidas

        propia = {"posgrado_id": "1", "url": "https://u.edu.ar/a", "fuente": "https://u.edu.ar/a", "materias": ["x"]}
        enlazada = {"posgrado_id": "2", "url": "https://u.edu.ar/b", "fuente": "https://u.edu.ar/plan", "materias": ["y"]}
        repetida1 = {"posgrado_id": "3", "url": "https://u.edu.ar/c", "fuente": "https://u.edu.ar/comun", "materias": ["z"]}
        repetida2 = {"posgrado_id": "4", "url": "https://u.edu.ar/d", "fuente": "https://u.edu.ar/comun", "materias": ["z"]}
        self.assertEqual([h["posgrado_id"] for h in sin_paginas_repetidas([propia, enlazada, repetida1, repetida2])], ["1", "2"])
