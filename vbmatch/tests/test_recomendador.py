import unittest

from vbmatch.catalogo import carregar
from vbmatch.recomendador import recomendar


def banco(vcv=0, vc=0, cv=0, fora=0, **extra):
    c = {"voicebank": "x", "total_aliases": 100, "pct_vcv": vcv, "pct_vc": vc,
         "pct_cv": cv, "pct_fora_do_padrao": fora, "tem_subbanks": False,
         "default_phonemizer": None}
    c.update(extra)
    return c


class TestRecomendador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = carregar()

    def ids(self, resultado):
        return [r["codigo"] for r in resultado["recomendacoes"]]

    def test_japones_vcv(self):
        r = recomendar(banco(vcv=85, cv=15), self.catalogo, idioma_banco="ja")
        self.assertEqual(self.ids(r), ["ja-vcv", "ja-presamp"])
        self.assertEqual(r["recomendacoes"][0]["score"], 0.88)

    def test_japones_cvvc(self):
        r = recomendar(banco(vc=40, cv=60), self.catalogo, idioma_banco="ja")
        self.assertEqual(self.ids(r)[0], "ja-cvvc")
        self.assertEqual(r["recomendacoes"][0]["score"], 1.0)

    def test_hibrido_prefere_o_phonemizer_que_aceita_os_dois(self):
        r = recomendar(banco(vcv=45, vc=28, cv=27), self.catalogo, idioma_banco="ja")
        self.assertEqual(self.ids(r)[0], "ja-presamp")
        self.assertIn("ja-cvvc", self.ids(r))

    def test_letra_em_outro_idioma(self):
        r = recomendar(banco(vcv=85, cv=15), self.catalogo,
                       idioma_banco="ja", idioma_letra="en")
        self.assertEqual(self.ids(r), ["en-to-ja"])

    def test_ordem_decrescente(self):
        r = recomendar(banco(vcv=85, cv=15), self.catalogo)
        notas = [x["score"] for x in r["recomendacoes"]]
        self.assertEqual(notas, sorted(notas, reverse=True))
        self.assertTrue(any("Idioma não informado" in a for a in r["avisos"]))

    def test_fora_do_padrao_reduz_a_pontuacao(self):
        limpo = recomendar(banco(vcv=85, cv=15), self.catalogo, idioma_banco="ja")
        sujo = recomendar(banco(vcv=60, cv=10, fora=30), self.catalogo, idioma_banco="ja")
        self.assertLess(sujo["recomendacoes"][0]["score"], limpo["recomendacoes"][0]["score"])
        self.assertTrue(any("fora do padrão" in a for a in sujo["avisos"]))

    def test_portugues_cai_no_aviso(self):
        r = recomendar(banco(vc=40, cv=60), self.catalogo, idioma_banco="pt-br")
        self.assertEqual(self.ids(r), ["pt-br-cvc"])
        self.assertEqual(r["recomendacoes"][0]["score"], 0.2)
        self.assertTrue(any("BRAPA" in a for a in r["avisos"]))

    def test_desconhecido_sem_idioma(self):
        r = recomendar(banco(fora=97), self.catalogo)
        self.assertEqual(r["recomendacoes"], [])
        self.assertTrue(any("Não foi possível" in a for a in r["avisos"]))

    def test_phonemizer_padrao_declarado_vira_aviso(self):
        r = recomendar(banco(vcv=85, cv=15, default_phonemizer="X.Y.Z"),
                       self.catalogo, idioma_banco="ja")
        self.assertTrue(any("X.Y.Z" in a for a in r["avisos"]))

    def test_plugins_so_quando_pedidos(self):
        r = recomendar(banco(vcv=85, cv=15), self.catalogo, idioma_banco="en")
        self.assertNotIn("teto-english", self.ids(r))

    def test_limite(self):
        r = recomendar(banco(vcv=85, cv=15), self.catalogo, limite=2)
        self.assertEqual(len(r["recomendacoes"]), 2)

    def test_explicacao_cita_a_estrutura(self):
        r = recomendar(banco(vcv=85, cv=15), self.catalogo, idioma_banco="ja")
        self.assertIn("VCV", r["recomendacoes"][0]["explicacao"])


if __name__ == "__main__":
    unittest.main()
