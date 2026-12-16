"""Teste de fumaça da janela. É pulado se não houver Tkinter ou tela disponível."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import tkinter
    from vbmatch.interface.janela import Janela
    TEM_TK = True
except ImportError:
    TEM_TK = False


def tela_disponivel():
    if not TEM_TK:
        return False
    try:
        raiz = tkinter.Tk()
        raiz.destroy()
        return True
    except tkinter.TclError:
        return False


@unittest.skipUnless(tela_disponivel(), "sem Tkinter ou sem tela disponível")
class TestJanela(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        Path(self.pasta.name, "oto.ini").write_text(
            "a_ka.wav=a ka,1,2,3,4,5\na_ki.wav=a ki,1,2,3,4,5\nka.wav=ka,1,2,3,4,5\n",
            encoding="utf-8")
        self.janela = Janela(":memory:")
        self.janela.update()

    def tearDown(self):
        self.janela.destroy()
        self.pasta.cleanup()

    def test_fluxo_completo(self):
        j = self.janela
        j.var_pasta.set(self.pasta.name)
        j.var_idioma.set("Japonês")
        j._analisar()
        j.update()

        linhas = j.painel_analise.tabela.get_children()
        self.assertGreaterEqual(len(linhas), 2)
        self.assertEqual(j.painel_analise.tabela.set(linhas[0], "phonemizer"), "JA VCV")

        # a primeira linha já vem selecionada e os botões ligados
        self.assertEqual(str(j.painel_analise.botao_sim["state"]), "normal")
        j.painel_analise._registrar(True)
        self.assertEqual(j.painel_analise.tabela.set(linhas[0], "retorno"), "Funcionou")

        # o histórico mostra a análise e o retorno gravado
        self.assertEqual(len(j.lista_historico.get_children()), 1)
        j.lista_historico.selection_set(j.lista_historico.get_children()[0])
        j.update()
        linhas_hist = j.painel_historico.tabela.get_children()
        self.assertEqual(j.painel_historico.tabela.set(linhas_hist[0], "retorno"), "Funcionou")

    def test_sem_pasta_avisa(self):
        with mock.patch("vbmatch.interface.janela.messagebox.showwarning") as aviso:
            self.janela._analisar()
        aviso.assert_called_once()

    def test_pasta_sem_oto_mostra_erro(self):
        vazia = tempfile.TemporaryDirectory()
        self.addCleanup(vazia.cleanup)
        self.janela.var_pasta.set(vazia.name)
        with mock.patch("vbmatch.interface.janela.messagebox.showerror") as erro:
            self.janela._analisar()
        erro.assert_called_once()
        self.assertEqual(self.janela.lista_historico.get_children(), ())


if __name__ == "__main__":
    unittest.main()
