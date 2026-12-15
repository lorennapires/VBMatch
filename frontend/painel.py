"""Painel que mostra o resultado de uma análise: ranking, justificativa e retorno."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import font as tkfont
from tkinter import ttk

TEXTO_RETORNO = {None: "—", 1: "Funcionou", 0: "Não funcionou"}


class PainelResultado(ttk.Frame):
    def __init__(self, master, banco):
        super().__init__(master)
        self.banco = banco
        self._recomendacoes = {}
        self._analise_id = None
        self._avisos = ()
        self._motivo = None

        negrito = tkfont.nametofont("TkDefaultFont").copy()
        negrito.configure(weight="bold")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=2)
        self.rowconfigure(3, weight=1)

        self.resumo = ttk.Label(self, text="", font=negrito, justify="left")
        self.resumo.grid(row=0, column=0, sticky="w", pady=(0, 6))

        quadro_tabela = ttk.Frame(self)
        quadro_tabela.grid(row=1, column=0, sticky="nsew")
        quadro_tabela.columnconfigure(0, weight=1)
        quadro_tabela.rowconfigure(0, weight=1)
        self.tabela = ttk.Treeview(
            quadro_tabela, columns=("posicao", "phonemizer", "pontuacao", "retorno"),
            show="headings", height=6, selectmode="browse")
        for coluna, titulo, largura, esticar in (
                ("posicao", "Posição", 70, False),
                ("phonemizer", "Phonemizer", 260, True),
                ("pontuacao", "Pontuação", 90, False),
                ("retorno", "Seu retorno", 130, False)):
            self.tabela.heading(coluna, text=titulo)
            self.tabela.column(coluna, width=largura, stretch=esticar,
                               anchor="w" if coluna == "phonemizer" else "center")
        barra = ttk.Scrollbar(quadro_tabela, orient="vertical", command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=barra.set)
        self.tabela.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        self.tabela.bind("<<TreeviewSelect>>", self._ao_selecionar)

        ttk.Label(self, text="Justificativa").grid(row=2, column=0, sticky="w", pady=(10, 2))
        quadro_texto = ttk.Frame(self)
        quadro_texto.grid(row=3, column=0, sticky="nsew")
        quadro_texto.columnconfigure(0, weight=1)
        quadro_texto.rowconfigure(0, weight=1)
        self.detalhe = tk.Text(quadro_texto, height=6, wrap="word", state="disabled",
                               relief="solid", borderwidth=1, padx=8, pady=6)
        barra_texto = ttk.Scrollbar(quadro_texto, orient="vertical", command=self.detalhe.yview)
        self.detalhe.configure(yscrollcommand=barra_texto.set)
        self.detalhe.grid(row=0, column=0, sticky="nsew")
        barra_texto.grid(row=0, column=1, sticky="ns")

        botoes = ttk.Frame(self)
        botoes.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(botoes, text="Essa recomendação funcionou?").pack(side="left", padx=(0, 8))
        self.botao_sim = ttk.Button(botoes, text="Funcionou", state="disabled",
                                    command=lambda: self._registrar(True))
        self.botao_nao = ttk.Button(botoes, text="Não funcionou", state="disabled",
                                    command=lambda: self._registrar(False))
        self.botao_sim.pack(side="left", padx=(0, 6))
        self.botao_nao.pack(side="left")
        self.botao_pdf = ttk.Button(botoes, text="Gerar relatório PDF", state="disabled",
                                    command=self._gerar_relatorio)
        self.botao_pdf.pack(side="right")

        self.avisos = ttk.Label(self, text="", justify="left", foreground="#8a4b00")
        self.avisos.grid(row=5, column=0, sticky="w", pady=(8, 0))

        self.bind("<Configure>", self._ajustar_quebra)

    # ---------- conteúdo ----------

    def limpar(self, mensagem=""):
        self._recomendacoes = {}
        self._analise_id = None
        self._avisos = ()
        self._motivo = None
        self.botao_pdf.configure(state="disabled")
        self.tabela.delete(*self.tabela.get_children())
        self.resumo.configure(text="")
        self.avisos.configure(text="")
        self._definir_detalhe(mensagem)
        self._habilitar_botoes(False)

    def mostrar(self, analise, avisos=(), motivo=None):
        """analise: dicionário devolvido por Banco.obter_analise()."""
        self.limpar()
        self._analise_id = analise["id"]
        self._avisos = tuple(avisos)
        self._motivo = motivo
        self.botao_pdf.configure(state="normal")
        estrutura = analise["estrutura_estimada"] or "desconhecida"
        if motivo:
            estrutura = f"{estrutura} ({motivo})"
        self.resumo.configure(
            text=f"{analise['voicebank']}: estrutura estimada {estrutura}")

        for rec in analise["recomendacoes"]:
            iid = str(rec["recomendacao_id"])
            self._recomendacoes[iid] = rec
            self.tabela.insert("", "end", iid=iid, values=(
                rec["posicao"], rec["nome"], f"{rec['score']:.2f}",
                TEXTO_RETORNO[rec["funcionou"]]))

        if self._recomendacoes:
            primeiro = self.tabela.get_children()[0]
            self.tabela.selection_set(primeiro)
            self.tabela.focus(primeiro)
        else:
            self._definir_detalhe("Nenhum phonemizer pôde ser recomendado para este banco.")

        if avisos:
            self.avisos.configure(text="\n".join(f"Aviso: {aviso}" for aviso in avisos))

    # ---------- eventos ----------

    def _ao_selecionar(self, _evento=None):
        selecionado = self.tabela.selection()
        if not selecionado:
            self._habilitar_botoes(False)
            return
        rec = self._recomendacoes[selecionado[0]]
        texto = f"{rec['nome']}, pontuação {rec['score']:.2f}\n\n{rec['explicacao']}"
        self._definir_detalhe(texto)
        self._habilitar_botoes(True)

    def _registrar(self, funcionou):
        selecionado = self.tabela.selection()
        if not selecionado:
            return
        iid = selecionado[0]
        self.banco.registrar_retorno(int(iid), funcionou)
        self._recomendacoes[iid]["funcionou"] = int(funcionou)
        self.tabela.set(iid, "retorno", TEXTO_RETORNO[int(funcionou)])

    def _gerar_relatorio(self):
        if self._analise_id is None:
            return
        try:
            from backend.relatorio import gerar_pdf, obter_dados
        except ImportError:
            messagebox.showerror(
                "VBMatch",
                "Para gerar o relatório em PDF, instale a biblioteca reportlab:\n\n"
                "pip install reportlab")
            return

        dados = obter_dados(self.banco, self._analise_id)
        caminho = filedialog.asksaveasfilename(
            title="Salvar relatório", defaultextension=".pdf",
            initialfile=f"relatorio_{dados['voicebank']}.pdf",
            filetypes=[("Arquivo PDF", "*.pdf")])
        if not caminho:
            return
        try:
            gerar_pdf(caminho, dados, self._avisos, self._motivo)
        except OSError as erro:
            messagebox.showerror(
                "VBMatch",
                f"Não foi possível salvar o arquivo. Ele pode estar aberto em outro "
                f"programa.\n\n{erro}")
            return

        if hasattr(os, "startfile"):  # Windows
            if messagebox.askyesno("VBMatch", "Relatório salvo. Deseja abrir o arquivo agora?"):
                os.startfile(caminho)
        else:
            messagebox.showinfo("VBMatch", f"Relatório salvo em:\n{caminho}")

    def _ajustar_quebra(self, evento):
        largura = max(200, evento.width - 24)
        self.resumo.configure(wraplength=largura)
        self.avisos.configure(wraplength=largura)

    # ---------- utilitários ----------

    def _definir_detalhe(self, texto):
        self.detalhe.configure(state="normal")
        self.detalhe.delete("1.0", "end")
        self.detalhe.insert("1.0", texto)
        self.detalhe.configure(state="disabled")

    def _habilitar_botoes(self, ativo):
        estado = "normal" if ativo else "disabled"
        self.botao_sim.configure(state=estado)
        self.botao_nao.configure(state=estado)
