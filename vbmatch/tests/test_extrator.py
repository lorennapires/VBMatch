import unittest

from vbmatch.extrator import classificar, normalizar
from vbmatch.kana import kana_para_romaji
from vbmatch.regras import estimar_estrutura


class TestKana(unittest.TestCase):
    def test_basico(self):
        self.assertEqual(kana_para_romaji("か"), "ka")
        self.assertEqual(kana_para_romaji("カ"), "ka")
        self.assertEqual(kana_para_romaji("し"), "shi")

    def test_yoon(self):
        self.assertEqual(kana_para_romaji("きゃ"), "kya")
        self.assertEqual(kana_para_romaji("しゃ"), "sha")
        self.assertEqual(kana_para_romaji("じょ"), "jo")

    def test_desconhecido(self):
        self.assertIsNone(kana_para_romaji("漢"))
        self.assertIsNone(kana_para_romaji("っ"))


class TestClassificar(unittest.TestCase):
    def test_padroes_latinos(self):
        self.assertEqual(classificar("ka"), "cv")
        self.assertEqual(classificar("a ka"), "vcv")
        self.assertEqual(classificar("- ka"), "vcv")
        self.assertEqual(classificar("a k"), "vc")

    def test_kana(self):
        self.assertEqual(classificar("か"), "cv")
        self.assertEqual(classificar("あ か"), "vcv")

    def test_sufixo_de_altura(self):
        self.assertEqual(normalizar("ka_C4"), "ka")
        self.assertEqual(classificar("a ka_G#3"), "vcv")

    def test_fora_do_padrao(self):
        self.assertEqual(classificar("ka2"), "fora_do_padrao")
        self.assertEqual(classificar("漢字"), "fora_do_padrao")
        self.assertEqual(classificar("k"), "fora_do_padrao")


class TestRegras(unittest.TestCase):
    def base(self, **kw):
        c = {"pct_vcv": 0, "pct_vc": 0, "pct_cv": 0, "pct_fora_do_padrao": 0}
        c.update(kw)
        return c

    def test_estruturas(self):
        self.assertEqual(estimar_estrutura(self.base(pct_vcv=85, pct_cv=15))["estrutura"], "VCV")
        self.assertEqual(estimar_estrutura(self.base(pct_vc=40, pct_cv=60))["estrutura"], "CVVC")
        self.assertEqual(estimar_estrutura(self.base(pct_cv=100))["estrutura"], "CV")
        self.assertEqual(estimar_estrutura(self.base(pct_vcv=45, pct_vc=28, pct_cv=27))["estrutura"], "híbrido (VCV + CVVC)")
        self.assertEqual(estimar_estrutura(self.base(pct_fora_do_padrao=97))["estrutura"], "desconhecido")


if __name__ == "__main__":
    unittest.main()
