import unittest

from vbmatch.catalogo import ESTRUTURAS_DO_EXTRATOR, candidatos, carregar


class TestCatalogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.todos = carregar()

    def test_ids_unicos(self):
        ids = [ph.id for ph in self.todos]
        self.assertEqual(len(ids), len(set(ids)))

    def test_plugins_nao_verificados(self):
        for ph in self.todos:
            if ph.origem == "plugin":
                self.assertFalse(ph.verificado)

    def test_japones_vcv(self):
        ids = {ph.id for ph in candidatos(self.todos, "ja", ["VCV"])}
        self.assertIn("ja-vcv", ids)
        self.assertIn("ja-presamp", ids)
        self.assertIn("en-to-ja", ids)
        self.assertNotIn("ja-cvvc", ids)
        self.assertNotIn("pt-br-cvc", ids)

    def test_portugues(self):
        ids = {ph.id for ph in candidatos(self.todos, "pt-br", ["CVC"])}
        self.assertEqual(ids, {"default", "pt-br-cvc"})

    def test_hibrido_usa_as_duas_estruturas(self):
        estruturas = ESTRUTURAS_DO_EXTRATOR["híbrido (VCV + CVVC)"]
        ids = {ph.id for ph in candidatos(self.todos, "ja", estruturas)}
        self.assertTrue({"ja-vcv", "ja-cvvc", "ja-presamp"} <= ids)

    def test_plugins_so_quando_pedido(self):
        sem = {ph.id for ph in candidatos(self.todos, "en")}
        com = {ph.id for ph in candidatos(self.todos, "en", incluir_plugins=True)}
        self.assertNotIn("teto-english", sem)
        self.assertIn("teto-english", com)


if __name__ == "__main__":
    unittest.main()
