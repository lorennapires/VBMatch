import tempfile
import unittest
from pathlib import Path

from core.catalogo import IDIOMAS_MAPEADOS, carregar, por_idioma
from core.extrator import extrair_caracteristicas
from core.regras import recomendar


def caracteristicas(**kw):
    c = {"pct_vcv": 0, "pct_vc": 0, "pct_cv": 0, "pct_fora_do_padrao": 0}
    c.update(kw)
    return c


class TestMapaPorIdioma(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.todos = carregar()

    def ids(self, mapa, idioma):
        return {ph.id for ph in mapa[idioma]}

    def test_idiomas_mapeados(self):
        mapa = por_idioma(self.todos)
        self.assertEqual(tuple(mapa), IDIOMAS_MAPEADOS)
        self.assertEqual(IDIOMAS_MAPEADOS, ("ja", "en", "pt-br"))

    def test_default_em_todos_os_idiomas(self):
        mapa = por_idioma(self.todos)
        for idioma in IDIOMAS_MAPEADOS:
            self.assertIn("default", self.ids(mapa, idioma))

    def test_japones(self):
        ids = self.ids(por_idioma(self.todos), "ja")
        self.assertTrue({"ja-vcv", "ja-cvvc", "ja-presamp", "en-to-ja"} <= ids)
        self.assertNotIn("en-arpa", ids)

    def test_ingles(self):
        ids = self.ids(por_idioma(self.todos), "en")
        self.assertTrue({"en-arpa", "en-cv", "en-xsampa"} <= ids)
        self.assertNotIn("ja-vcv", ids)

    def test_portugues(self):
        self.assertEqual(self.ids(por_idioma(self.todos), "pt-br"), {"default", "pt-br-cvc"})

    def test_plugins_so_quando_pedidos(self):
        sem = self.ids(por_idioma(self.todos), "en")
        com = self.ids(por_idioma(self.todos, incluir_plugins=True), "en")
        self.assertNotIn("teto-english", sem)
        self.assertIn("teto-english", com)

    def test_idioma_escolhido(self):
        self.assertEqual(list(por_idioma(self.todos, ["ko"])), ["ko"])


class TestRecomendador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.todos = carregar()

    def ids(self, resultado):
        return {r["codigo"] for r in resultado["compativeis"]}

    def test_vcv_japones(self):
        r = recomendar(caracteristicas(pct_vcv=85, pct_cv=15), self.todos, "ja")
        self.assertEqual(r["estimativa"]["estrutura"], "VCV")
        ids = self.ids(r)
        self.assertTrue({"default", "ja-vcv", "ja-presamp", "en-to-ja"} <= ids)
        self.assertNotIn("ja-cvvc", ids)
        self.assertNotIn("pt-br-cvc", ids)

    def test_cvvc_japones(self):
        r = recomendar(caracteristicas(pct_vc=40, pct_cv=60), self.todos, "ja")
        self.assertEqual(r["estimativa"]["estrutura"], "CVVC")
        ids = self.ids(r)
        self.assertTrue({"ja-cvvc", "ja-presamp"} <= ids)
        self.assertNotIn("ja-vcv", ids)

    def test_cv_japones(self):
        r = recomendar(caracteristicas(pct_cv=100), self.todos, "ja")
        self.assertEqual(r["estimativa"]["estrutura"], "CV")
        ids = self.ids(r)
        self.assertTrue({"ja-vcv", "ja-presamp"} <= ids)
        self.assertNotIn("ja-cvvc", ids)

    def test_hibrido_japones(self):
        r = recomendar(caracteristicas(pct_vcv=45, pct_vc=28, pct_cv=27), self.todos, "ja")
        self.assertEqual(r["estimativa"]["estrutura"], "híbrido (VCV + CVVC)")
        self.assertTrue({"ja-vcv", "ja-cvvc", "ja-presamp"} <= self.ids(r))

    def test_estrutura_desconhecida_so_default(self):
        r = recomendar(caracteristicas(pct_fora_do_padrao=97), self.todos, "ja")
        self.assertEqual(r["estimativa"]["estrutura"], "desconhecido")
        self.assertEqual(self.ids(r), {"default"})

    def test_idioma_filtra(self):
        r = recomendar(caracteristicas(pct_vcv=85, pct_cv=15), self.todos, "en")
        ids = self.ids(r)
        self.assertIn("en-xsampa", ids)
        self.assertNotIn("ja-vcv", ids)

    def test_sem_idioma_nao_filtra(self):
        r = recomendar(caracteristicas(pct_vcv=85, pct_cv=15), self.todos)
        ids = self.ids(r)
        self.assertTrue({"ja-vcv", "ko-vcv", "vi-vcv", "en-xsampa"} <= ids)
        self.assertIsNone(r["idioma"])

    def test_plugins_nao_sao_recomendados(self):
        r = recomendar(caracteristicas(pct_vcv=85, pct_cv=15), self.todos)
        catalogo = {ph.id: ph for ph in self.todos}
        for item in r["compativeis"]:
            self.assertEqual(catalogo[item["codigo"]].origem, "embutido")

    def test_do_voicebank_ate_a_recomendacao(self):
        aliases = ["ka", "a ka", "a ki", "i ka", "u ku", "e ke", "o ko", "a ku", "i ki", "a ko"]
        with tempfile.TemporaryDirectory() as pasta:
            linhas = [f"{i}.wav={alias},0,1,2,3,4" for i, alias in enumerate(aliases)]
            (Path(pasta) / "oto.ini").write_text("\n".join(linhas), encoding="utf-8")
            c = extrair_caracteristicas(pasta)
        self.assertEqual(c["total_aliases"], 10)
        self.assertEqual(c["pct_vcv"], 90.0)
        r = recomendar(c, self.todos, "ja")
        self.assertEqual(r["estimativa"]["estrutura"], "VCV")
        self.assertIn("ja-vcv", self.ids(r))


if __name__ == "__main__":
    unittest.main()
