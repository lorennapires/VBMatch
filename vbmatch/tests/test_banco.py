import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from vbmatch.banco import Banco
from vbmatch.catalogo import carregar

CARACT = {
    "total_aliases": 1850, "pct_vcv": 82.4, "pct_vc": 0.0, "pct_cv": 14.1,
    "pct_fora_do_padrao": 3.5, "tem_subbanks": False, "default_phonemizer": None,
}


class TestBanco(unittest.TestCase):
    def setUp(self):
        self.banco = Banco(":memory:")
        self.catalogo = carregar()
        self.banco.sincronizar_catalogo(self.catalogo)

    def tearDown(self):
        self.banco.fechar()

    def contar(self, tabela):
        return self.banco.conexao.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]

    def test_catalogo_gravado(self):
        self.assertEqual(self.contar("phonemizer"), len(self.catalogo))
        estruturas = self.banco.conexao.execute(
            """SELECT estrutura FROM phonemizer_estrutura pe
               JOIN phonemizer p ON p.id = pe.phonemizer_id WHERE p.codigo = 'ja-vcv'"""
        ).fetchall()
        self.assertEqual({e["estrutura"] for e in estruturas}, {"VCV", "CV"})

    def test_sincronizar_duas_vezes_nao_duplica(self):
        self.banco.sincronizar_catalogo(self.catalogo)
        self.assertEqual(self.contar("phonemizer"), len(self.catalogo))

    def test_voicebank_e_caracteristicas(self):
        vid = self.banco.salvar_voicebank("Teste", "/tmp/vb_teste", idioma="ja")
        self.assertEqual(self.banco.salvar_voicebank("Teste 2", "/tmp/vb_teste"), vid)
        self.banco.salvar_caracteristicas(vid, CARACT)
        self.banco.salvar_caracteristicas(vid, dict(CARACT, total_aliases=2000))
        self.assertEqual(self.contar("caracteristicas"), 1)
        idioma = self.banco.conexao.execute(
            "SELECT idioma FROM voicebank WHERE id = ?", (vid,)).fetchone()["idioma"]
        self.assertEqual(idioma, "ja")  # não foi apagado pela segunda gravação

    def test_analise_historico_e_retorno(self):
        vid = self.banco.salvar_voicebank("Teste", "/tmp/vb_teste")
        aid = self.banco.registrar_analise(vid, "regras", "VCV", [
            {"codigo": "ja-vcv", "score": 0.9, "explicacao": "82% VCV"},
            {"codigo": "ja-presamp", "score": 0.8, "explicacao": "aceita VCV"},
        ])
        historico = self.banco.listar_historico()
        self.assertEqual(len(historico), 1)
        self.assertEqual(historico[0]["melhor_phonemizer"], "JA VCV")

        analise = self.banco.obter_analise(aid)
        self.assertEqual([r["posicao"] for r in analise["recomendacoes"]], [1, 2])
        self.assertIsNone(analise["recomendacoes"][0]["funcionou"])

        rid = analise["recomendacoes"][0]["recomendacao_id"]
        self.banco.registrar_retorno(rid, True, "ficou bom")
        self.banco.registrar_retorno(rid, False)  # substitui o anterior
        self.assertEqual(self.contar("retorno"), 1)
        analise = self.banco.obter_analise(aid)
        self.assertEqual(analise["recomendacoes"][0]["funcionou"], 0)

    def test_phonemizer_desconhecido(self):
        vid = self.banco.salvar_voicebank("Teste", "/tmp/vb_teste")
        with self.assertRaises(KeyError):
            self.banco.registrar_analise(vid, "regras", "VCV",
                                         [{"codigo": "nao-existe", "score": 1.0}])
        self.assertEqual(self.contar("analise"), 0)  # nada ficou pela metade

    def test_chave_estrangeira(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.banco.salvar_caracteristicas(999, CARACT)

    def test_apagar_voicebank_apaga_o_resto(self):
        vid = self.banco.salvar_voicebank("Teste", "/tmp/vb_teste")
        self.banco.salvar_caracteristicas(vid, CARACT)
        self.banco.registrar_analise(vid, "regras", "VCV",
                                     [{"codigo": "ja-vcv", "score": 0.9}])
        with self.banco.conexao:
            self.banco.conexao.execute("DELETE FROM voicebank WHERE id = ?", (vid,))
        for tabela in ("caracteristicas", "analise", "recomendacao"):
            self.assertEqual(self.contar(tabela), 0)

    def test_exportar_dataset(self):
        vid = self.banco.salvar_voicebank("Teste", "/tmp/vb_teste", idioma="ja")
        self.banco.salvar_caracteristicas(vid, CARACT)
        self.banco.definir_rotulo(vid, "ja-presamp", 0.7, "Teste no OpenUtau")
        self.banco.definir_rotulo(vid, "ja-vcv", 1.0, "Documentação do autor")
        sem_rotulo = self.banco.salvar_voicebank("Sem rótulo", "/tmp/outro")
        self.banco.salvar_caracteristicas(sem_rotulo, CARACT)

        with tempfile.TemporaryDirectory() as pasta:
            destino = Path(pasta) / "dataset.csv"
            self.assertEqual(self.banco.exportar_dataset(destino), 1)
            with open(destino, encoding="utf-8") as arq:
                linhas = list(csv.DictReader(arq))
        self.assertEqual(linhas[0]["phonemizer_correto"], "ja-vcv")
        self.assertEqual(linhas[0]["fonte_do_rotulo"], "Documentação do autor")


if __name__ == "__main__":
    unittest.main()
