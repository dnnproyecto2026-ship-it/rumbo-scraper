import unittest
from importar_paises import con_su_nivel as f
class Nivel(unittest.TestCase):
    def test_reglas(self):
        for a,b in [(("BO","ADMINISTRACION FINANCIERA","Administración Financiera","grado"),"Licenciatura en Administración Financiera"),
            (("BO","Periodismo","Periodismo","pregrado","Técnico Superior"),"Técnico Superior en Periodismo"),
            (("BO","Enfermería","Enfermería","pregrado","Técnico Medio"),"Técnico Medio en Enfermería"),
            (("PE","CONTABILIDAD","Contabilidad","grado"),"Contador Público"),
            (("PE","Administración y Recursos Humanos","Administración en Recursos Humanos","grado"),"Licenciatura en Administración y Recursos Humanos"),
            (("CL","INGENIERIA CIVIL, PLAN COMUN","x","grado"),None),(("UY","Tecnólogo en Informática","x","grado"),None)]:
            self.assertEqual(f(*a),b)
if __name__=="__main__": unittest.main()
