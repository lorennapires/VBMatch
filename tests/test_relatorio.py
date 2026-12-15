import tempfile
import unittest
from pathlib import Path
from unittest import mock

from backend.banco import Banco
from backend.catalogo import carregar
from backend.servico import analisar_e_salvar
from backend.relatorio import gerar_pdf, obter_dados

try:
    import tkinter
    from frontend.janela import Janela
    TEM_TK = True
except ImportError:
    TEM_TK = False


def criar_voicebank(pasta, linhas):
    Path(pasta, "oto.ini").write_text("\n".join(linhas) + "\n", encoding="utf-8")


LINHAS_VCV = ["a_ka.wav=a ka,1,2,3,4,5", "a_ki.wav=a ki,1,2,3,4,5",
              "ka.wav=ka,1,2,3,4,5", "- ka.wav=- ka,1,2,3,4,5"]


def texto_do_pdf(caminho):
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    return "\n".join(pagina.extract_text() for pagina in PdfReader(str(caminho)).pages)


class TestRelatorio(unittest.TestCase):
    def setUp(self):
        self.banco = Banco(":memory:")
        self.catalogo = carregar()
        self.banco.sincronizar_catalogo(self.catalogo)
        self.pasta = tempfile.TemporaryDirectory()
        self.saida = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.banco.fechar()
        self.pasta.cleanup()
        self.saida.cleanup()

    def test_obter_dados(self):
        criar_voicebank(self.pasta.name, LINHAS_VCV)
        analise_id, _c, _r = analisar_e_salvar(self.banco, self.catalogo, self.pasta.name,
                                               idioma="ja")
        dados = obter_dados(self.banco, analise_id)
        self.assertEqual(dados["idioma"], "ja")
        self.assertEqual(dados["caracteristicas"]["total_aliases"], 4)
        self.assertEqual(dados["recomendacoes"][0]["nome"], "JA VCV")
        self.assertIsNone(obter_dados(self.banco, 999))

    def test_gera_pdf_valido(self):
        criar_voicebank(self.pasta.name, LINHAS_VCV)
        analise_id, _c, resultado = analisar_e_salvar(self.banco, self.catalogo,
                                                      self.pasta.name, idioma="ja")
        dados = obter_dados(self.banco, analise_id)
        destino = Path(self.saida.name, "relatorio.pdf")
        gerar_pdf(destino, dados, resultado["avisos"], resultado["motivo"])
        conteudo = destino.read_bytes()
        self.assertTrue(conteudo.startswith(b"%PDF"))
        self.assertGreater(len(conteudo), 2000)
        texto = texto_do_pdf(destino)
        if texto is not None:
            self.assertIn("JA VCV", texto)
            self.assertIn("Relatório de análise", texto)

    def test_pdf_sem_recomendacoes(self):
        criar_voicebank(self.pasta.name, ["x1.wav=ka2,1,2,3,4,5", "x2.wav=zz9,1,2,3,4,5"])
        analise_id, _c, resultado = analisar_e_salvar(self.banco, self.catalogo,
                                                      self.pasta.name)
        self.assertEqual(resultado["recomendacoes"], [])
        destino = Path(self.saida.name, "vazio.pdf")
        gerar_pdf(destino, obter_dados(self.banco, analise_id), resultado["avisos"])
        self.assertTrue(destino.read_bytes().startswith(b"%PDF"))

    def test_caracteres_especiais_nao_quebram(self):
        dados = {
            "id": 1, "voicebank": "Banco <teste> & cia", "caminho": "C:\\vozes\\ação",
            "idioma": None, "metodo": "regras", "estrutura_estimada": "VCV",
            "executada_em": "2026-12-10T10:00:00", "caracteristicas": None,
            "recomendacoes": [{"posicao": 1, "nome": "FIL VCV & CVVC", "score": 0.9,
                               "explicacao": "Aceita <VCV> & CVVC", "funcionou": 0}],
        }
        destino = Path(self.saida.name, "especial.pdf")
        gerar_pdf(destino, dados, ["Aviso com & e <tags>"])
        self.assertTrue(destino.read_bytes().startswith(b"%PDF"))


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
class TestBotaoPdf(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.saida = tempfile.TemporaryDirectory()
        criar_voicebank(self.pasta.name, LINHAS_VCV)
        self.janela = Janela(":memory:")
        self.janela.update()

    def tearDown(self):
        self.janela.destroy()
        self.pasta.cleanup()
        self.saida.cleanup()

    def test_botao_gera_o_arquivo(self):
        j = self.janela
        painel = j.painel_analise
        self.assertEqual(str(painel.botao_pdf["state"]), "disabled")

        j.var_pasta.set(self.pasta.name)
        j.var_idioma.set("Japonês")
        j._analisar()
        j.update()
        self.assertEqual(str(painel.botao_pdf["state"]), "normal")

        destino = str(Path(self.saida.name, "saida.pdf"))
        with mock.patch("frontend.painel.filedialog.asksaveasfilename",
                        return_value=destino), \
             mock.patch("frontend.painel.messagebox.askyesno", return_value=False), \
             mock.patch("frontend.painel.messagebox.showinfo"):
            painel._gerar_relatorio()
        self.assertTrue(Path(destino).read_bytes().startswith(b"%PDF"))

    def test_cancelar_nao_gera_nada(self):
        j = self.janela
        j.var_pasta.set(self.pasta.name)
        j._analisar()
        with mock.patch("frontend.painel.filedialog.asksaveasfilename",
                        return_value=""):
            j.painel_analise._gerar_relatorio()
        self.assertEqual(list(Path(self.saida.name).iterdir()), [])

    def test_historico_tambem_gera(self):
        j = self.janela
        j.var_pasta.set(self.pasta.name)
        j._analisar()
        j.lista_historico.selection_set(j.lista_historico.get_children()[0])
        j.update()
        self.assertEqual(str(j.painel_historico.botao_pdf["state"]), "normal")


if __name__ == "__main__":
    unittest.main()
