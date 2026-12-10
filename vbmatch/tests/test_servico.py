import tempfile
import unittest
from pathlib import Path

from vbmatch.banco import Banco
from vbmatch.catalogo import carregar
from vbmatch.interface.servico import IDIOMAS, analisar_e_salvar


def criar_voicebank(pasta, linhas):
    Path(pasta, "oto.ini").write_text("\n".join(linhas) + "\n", encoding="utf-8")


class TestServico(unittest.TestCase):
    def setUp(self):
        self.banco = Banco(":memory:")
        self.catalogo = carregar()
        self.banco.sincronizar_catalogo(self.catalogo)
        self.pasta = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.banco.fechar()
        self.pasta.cleanup()

    def test_analisa_e_grava_no_historico(self):
        criar_voicebank(self.pasta.name, [
            "a_ka.wav=a ka,1,2,3,4,5", "a_ki.wav=a ki,1,2,3,4,5",
            "ka.wav=ka,1,2,3,4,5", "- ka.wav=- ka,1,2,3,4,5",
        ])
        analise_id, caracteristicas, resultado = analisar_e_salvar(
            self.banco, self.catalogo, self.pasta.name, idioma="ja")
        self.assertEqual(caracteristicas["total_aliases"], 4)
        self.assertEqual(resultado["recomendacoes"][0]["codigo"], "ja-vcv")
        historico = self.banco.listar_historico()
        self.assertEqual(historico[0]["id"], analise_id)
        self.assertEqual(historico[0]["melhor_phonemizer"], "JA VCV")

    def test_pasta_sem_oto(self):
        with self.assertRaises(FileNotFoundError):
            analisar_e_salvar(self.banco, self.catalogo, self.pasta.name)

    def test_analisar_duas_vezes_gera_duas_analises(self):
        criar_voicebank(self.pasta.name, ["ka.wav=ka,1,2,3,4,5", "ki.wav=ki,1,2,3,4,5"])
        analisar_e_salvar(self.banco, self.catalogo, self.pasta.name, idioma="ja")
        analisar_e_salvar(self.banco, self.catalogo, self.pasta.name, idioma="ja")
        self.assertEqual(len(self.banco.listar_historico()), 2)
        total = self.banco.conexao.execute("SELECT COUNT(*) FROM voicebank").fetchone()[0]
        self.assertEqual(total, 1)

    def test_idiomas_existem_no_catalogo(self):
        usados = {ph.idioma_banco for ph in self.catalogo}
        for _nome, codigo in IDIOMAS:
            self.assertIn(codigo, usados)


if __name__ == "__main__":
    unittest.main()
