"""Painel de resultados: ranking, justificativas, retorno e PDF."""

import os
import tkinter as tk

from tkinter import filedialog, messagebox
from tkinter import font as tkfont
from tkinter import ttk


TEXTO_RETORNO = {
    None: "—",
    1: "Funcionou",
    0: "Não funcionou"
}


class PainelResultado(ttk.Frame):

    def __init__(self, master, banco):
        super().__init__(master)

        self.banco = banco
        self._recomendacoes = {}
        self._analise_id = None
        self._avisos = ()
        self._motivo = None

        negrito = tkfont.nametofont(
            "TkDefaultFont"
        ).copy()

        negrito.configure(weight="bold")

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=2)
        self.rowconfigure(3, weight=1)

        self.resumo = ttk.Label(
            self,
            text="",
            font=negrito,
            justify="left"
        )

        self.resumo.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 6)
        )

        quadro_tabela = ttk.Frame(self)

        quadro_tabela.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        quadro_tabela.columnconfigure(0, weight=1)
        quadro_tabela.rowconfigure(0, weight=1)

        self.tabela = ttk.Treeview(
            quadro_tabela,
            columns=(
                "posicao",
                "phonemizer",
                "pontuacao",
                "retorno"
            ),
            show="headings",
            height=6,
            selectmode="browse"
        )

        for coluna, titulo, largura, esticar in (
            ("posicao", "Posição", 70, False),
            ("phonemizer", "Phonemizer", 260, True),
            ("pontuacao", "Pontuação", 100, False),
            ("retorno", "Seu retorno", 130, False),
        ):
            self.tabela.heading(
                coluna,
                text=titulo
            )

            self.tabela.column(
                coluna,
                width=largura,
                stretch=esticar,
                anchor=(
                    "w" if coluna == "phonemizer"
                    else "center"
                )
            )

        barra = ttk.Scrollbar(
            quadro_tabela,
            orient="vertical",
            command=self.tabela.yview
        )

        self.tabela.configure(
            yscrollcommand=barra.set
        )

        self.tabela.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        barra.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.tabela.bind(
            "<<TreeviewSelect>>",
            self._ao_selecionar
        )

        ttk.Label(
            self,
            text="Justificativa"
        ).grid(
            row=2,
            column=0,
            sticky="w",
            pady=(10, 2)
        )

        quadro_texto = ttk.Frame(self)

        quadro_texto.grid(
            row=3,
            column=0,
            sticky="nsew"
        )

        quadro_texto.columnconfigure(0, weight=1)
        quadro_texto.rowconfigure(0, weight=1)

        self.detalhe = tk.Text(
            quadro_texto,
            height=6,
            wrap="word",
            state="disabled",
            relief="solid",
            borderwidth=1,
            padx=8,
            pady=6
        )

        barra_texto = ttk.Scrollbar(
            quadro_texto,
            orient="vertical",
            command=self.detalhe.yview
        )

        self.detalhe.configure(
            yscrollcommand=barra_texto.set
        )

        self.detalhe.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        barra_texto.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        botoes = ttk.Frame(self)

        botoes.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(8, 0)
        )

        ttk.Label(
            botoes,
            text="Essa recomendação funcionou?"
        ).pack(
            side="left",
            padx=(0, 8)
        )

        self.botao_sim = ttk.Button(
            botoes,
            text="Funcionou",
            state="disabled",
            command=lambda: self._registrar(True)
        )

        self.botao_nao = ttk.Button(
            botoes,
            text="Não funcionou",
            state="disabled",
            command=lambda: self._registrar(False)
        )

        self.botao_sim.pack(
            side="left",
            padx=(0, 6)
        )

        self.botao_nao.pack(side="left")

        self.botao_pdf = ttk.Button(
            botoes,
            text="Gerar relatório PDF",
            state="disabled",
            command=self._gerar_relatorio
        )

        self.botao_pdf.pack(side="right")

        self.avisos = ttk.Label(
            self,
            text="",
            justify="left",
            foreground="#8a4b00"
        )

        self.avisos.grid(
            row=5,
            column=0,
            sticky="ew",
            pady=(8, 0)
        )

        self.bind(
            "<Configure>",
            self._ajustar_quebra
        )

    def limpar(self, mensagem=""):
        self._recomendacoes = {}
        self._analise_id = None
        self._avisos = ()
        self._motivo = None

        self.botao_pdf.configure(
            state="disabled"
        )

        self.tabela.delete(
            *self.tabela.get_children()
        )

        self.resumo.configure(text="")
        self.avisos.configure(text="")

        self._definir_detalhe(mensagem)
        self._habilitar_botoes(False)

    def mostrar(self, analise, avisos=(), motivo=None):
        """Exibe os dados devolvidos por Banco.obter_analise()."""

        self.limpar()

        if not analise:
            self._definir_detalhe(
                "Não foi possível recuperar os dados desta análise."
            )
            return

        self._analise_id = analise.get("id")
        self._avisos = tuple(avisos or ())
        self._motivo = motivo

        self.botao_pdf.configure(
            state=(
                "normal"
                if self._analise_id is not None
                else "disabled"
            )
        )

        estrutura = (
            analise.get("estrutura_estimada")
            or "desconhecida"
        )

        complemento = (
            f" ({motivo})" if motivo else ""
        )

        self.resumo.configure(
            text=(
                f"{analise.get('voicebank', 'Voicebank')}: "
                f"estrutura estimada {estrutura}{complemento}"
            )
        )

        recomendacoes = analise.get(
            "recomendacoes"
        ) or []

        for rec in recomendacoes:

            iid = str(
                rec.get(
                    "recomendacao_id",
                    f"rec_{rec.get('posicao', len(self._recomendacoes) + 1)}"
                )
            )

            self._recomendacoes[iid] = rec

            score = rec.get("score")

            pontuacao = (
                "N/A"
                if score is None
                else f"{float(score):.2f}"
            )

            retorno = TEXTO_RETORNO.get(
                rec.get("funcionou"),
                "—"
            )

            self.tabela.insert(
                "",
                "end",
                iid=iid,
                values=(
                    rec.get("posicao", "—"),
                    rec.get("nome", "Phonemizer"),
                    pontuacao,
                    retorno
                )
            )

        if self._recomendacoes:

            primeiro = self.tabela.get_children()[0]

            self.tabela.selection_set(primeiro)
            self.tabela.focus(primeiro)

        else:
            self._definir_detalhe(
                "Nenhum candidato foi gravado no ranking desta análise.\n\n"
                "Isso não é um problema de exibição do quadro: "
                "o serviço/recomendador não forneceu recomendações.\n\n"
                "Verifique o idioma, o catálogo e os filtros do recomendador."
            )

        if self._avisos:
            self.avisos.configure(
                text="\n".join(
                    f"Aviso: {aviso}"
                    for aviso in self._avisos
                )
            )

    def _ao_selecionar(self, _evento=None):
        selecionado = self.tabela.selection()

        if not selecionado:
            self._habilitar_botoes(False)
            return

        rec = self._recomendacoes.get(
            selecionado[0],
            {}
        )

        score = rec.get("score")

        pontuacao = (
            "não calculada"
            if score is None
            else f"{float(score):.2f}"
        )

        texto = (
            f"{rec.get('nome', 'Phonemizer')}, "
            f"pontuação {pontuacao}\n\n"
            f"{rec.get('explicacao') or 'Sem justificativa registrada.'}"
        )

        self._definir_detalhe(texto)

        self._habilitar_botoes(
            rec.get("recomendacao_id") is not None
        )

    def _registrar(self, funcionou):
        selecionado = self.tabela.selection()

        if not selecionado:
            return

        iid = selecionado[0]

        rec = self._recomendacoes.get(iid, {})

        recomendacao_id = rec.get(
            "recomendacao_id"
        )

        if recomendacao_id is None:
            return

        try:
            self.banco.registrar_retorno(
                int(recomendacao_id),
                funcionou
            )

        except Exception as erro:
            messagebox.showerror(
                "VBMatch",
                f"Não foi possível registrar o retorno:\n{erro}"
            )
            return

        rec["funcionou"] = int(funcionou)

        self.tabela.set(
            iid,
            "retorno",
            TEXTO_RETORNO[int(funcionou)]
        )

    def _gerar_relatorio(self):
        if self._analise_id is None:
            return

        try:
            from backend.relatorio import (
                gerar_pdf,
                obter_dados
            )

        except ImportError as erro:
            messagebox.showerror(
                "VBMatch",
                "Para gerar o relatório em PDF, instale "
                "a biblioteca reportlab:\n\n"
                "python -m pip install reportlab\n\n"
                f"Detalhe: {erro}"
            )
            return

        try:
            dados = obter_dados(
                self.banco,
                self._analise_id
            )

            if dados is None:
                messagebox.showerror(
                    "VBMatch",
                    "Os dados desta análise não foram encontrados."
                )
                return

            caminho = filedialog.asksaveasfilename(
                title="Salvar relatório",
                defaultextension=".pdf",
                initialfile="relatorio_vbmatch.pdf",
                filetypes=[("Arquivo PDF", "*.pdf")]
            )

            if not caminho:
                return

            gerar_pdf(
                caminho,
                dados,
                self._avisos,
                self._motivo
            )

        except Exception as erro:
            messagebox.showerror(
                "VBMatch",
                f"Não foi possível gerar o relatório PDF:\n\n{erro}"
            )
            return

        if hasattr(os, "startfile"):

            if messagebox.askyesno(
                "VBMatch",
                "Relatório salvo. Deseja abrir o arquivo agora?"
            ):
                try:
                    os.startfile(caminho)

                except OSError as erro:
                    messagebox.showwarning(
                        "VBMatch",
                        f"PDF salvo, mas não foi possível abri-lo:\n{erro}"
                    )

        else:
            messagebox.showinfo(
                "VBMatch",
                f"Relatório salvo em:\n{caminho}"
            )

    def _ajustar_quebra(self, evento):
        largura = max(
            200,
            evento.width - 24
        )

        self.resumo.configure(
            wraplength=largura
        )

        self.avisos.configure(
            wraplength=largura
        )

    def _definir_detalhe(self, texto):
        self.detalhe.configure(
            state="normal"
        )

        self.detalhe.delete(
            "1.0",
            "end"
        )

        self.detalhe.insert(
            "1.0",
            texto
        )

        self.detalhe.configure(
            state="disabled"
        )

    def _habilitar_botoes(self, ativo):
        estado = "normal" if ativo else "disabled"

        self.botao_sim.configure(
            state=estado
        )

        self.botao_nao.configure(
            state=estado
        )
