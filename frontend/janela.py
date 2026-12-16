"""Janela principal do VBMatch."""
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from backend.banco import CAMINHO_PADRAO, Banco
from backend.catalogo import carregar
from .painel import PainelResultado
from backend.servico import IDIOMAS, analisar_e_salvar

SEM_IDIOMA = "Não informar"
MESMO_IDIOMA = "Mesmo do voicebank"
CODIGOS = dict(IDIOMAS)


def formatar_data(texto_iso):
    try:
        return datetime.fromisoformat(texto_iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return texto_iso or ""


class Janela(tk.Tk):
    def __init__(self, caminho_banco=CAMINHO_PADRAO):
        super().__init__()
        self.title("VBMatch")
        self.geometry("940x700")
        self.minsize(800, 600)

        self.banco = Banco(caminho_banco)
        self.catalogo = carregar()
        self.banco.sincronizar_catalogo(self.catalogo)
        self.protocol("WM_DELETE_WINDOW", self._fechar)

        self.var_pasta = tk.StringVar()
        self.var_idioma = tk.StringVar(value=SEM_IDIOMA)
        self.var_idioma_letra = tk.StringVar(value=MESMO_IDIOMA)

        abas = ttk.Notebook(self)
        abas.pack(fill="both", expand=True, padx=10, pady=10)
        self.aba_analise = ttk.Frame(abas, padding=14)
        self.aba_historico = ttk.Frame(abas, padding=14)
        abas.add(self.aba_analise, text="Análise")
        abas.add(self.aba_historico, text="Histórico")
        abas.bind("<<NotebookTabChanged>>", lambda _e: self._carregar_historico())

        self._montar_aba_analise()
        self._montar_aba_historico()
        self._carregar_historico()

    # ---------- aba Análise ----------

    def _montar_aba_analise(self):
        aba = self.aba_analise
        aba.columnconfigure(0, weight=1)
        aba.rowconfigure(4, weight=1)

        ttk.Label(aba, text="Pasta do voicebank").grid(row=0, column=0, sticky="w")
        linha_pasta = ttk.Frame(aba)
        linha_pasta.grid(row=1, column=0, sticky="ew", pady=(2, 10))
        linha_pasta.columnconfigure(0, weight=1)
        self.campo_pasta = ttk.Entry(linha_pasta, textvariable=self.var_pasta)
        self.campo_pasta.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(linha_pasta, text="Escolher pasta…",
                   command=self._escolher_pasta).grid(row=0, column=1)

        linha_idiomas = ttk.Frame(aba)
        linha_idiomas.grid(row=2, column=0, sticky="ew")
        nomes = [nome for nome, _codigo in IDIOMAS]
        ttk.Label(linha_idiomas, text="Idioma do voicebank").grid(row=0, column=0, sticky="w")
        ttk.Label(linha_idiomas, text="Idioma da letra").grid(row=0, column=1, sticky="w",
                                                            padx=(12, 0))
        self.combo_idioma = ttk.Combobox(linha_idiomas, textvariable=self.var_idioma,
                                         values=[SEM_IDIOMA] + nomes, state="readonly",
                                         width=24)
        self.combo_idioma.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.combo_idioma_letra = ttk.Combobox(linha_idiomas, textvariable=self.var_idioma_letra,
                                               values=[MESMO_IDIOMA] + nomes, state="readonly",
                                               width=24)
        self.combo_idioma_letra.grid(row=1, column=1, sticky="w", padx=(12, 0), pady=(2, 0))
        self.botao_analisar = ttk.Button(linha_idiomas, text="Analisar",
                                         command=self._analisar)
        self.botao_analisar.grid(row=1, column=2, padx=(16, 0), pady=(2, 0))

        ttk.Separator(aba).grid(row=3, column=0, sticky="ew", pady=12)

        self.painel_analise = PainelResultado(aba, self.banco)
        self.painel_analise.grid(row=4, column=0, sticky="nsew")
        self.painel_analise.limpar("Escolha a pasta de um voicebank e clique em Analisar.")

    def _escolher_pasta(self):
        pasta = filedialog.askdirectory(title="Escolha a pasta do voicebank")
        if pasta:
            self.var_pasta.set(pasta)

    def _analisar(self):
        pasta = self.var_pasta.get().strip()
        if not pasta:
            messagebox.showwarning("VBMatch", "Escolha a pasta do voicebank.")
            return

        idioma = CODIGOS.get(self.var_idioma.get())
        idioma_letra = CODIGOS.get(self.var_idioma_letra.get())
        try:
            analise_id, _caracteristicas, resultado = analisar_e_salvar(
                self.banco, self.catalogo, pasta, idioma=idioma, idioma_letra=idioma_letra)
        except FileNotFoundError as erro:
            messagebox.showerror("VBMatch", str(erro))
            return
        except Exception as erro:  # erro inesperado: avisa em vez de fechar a janela
            messagebox.showerror("VBMatch", f"Não foi possível analisar o voicebank.\n\n{erro}")
            return

        analise = self.banco.obter_analise(analise_id)
        self.painel_analise.mostrar(analise, resultado["avisos"], resultado["motivo"])
        self._carregar_historico()

    # ---------- aba Histórico ----------

    def _montar_aba_historico(self):
        aba = self.aba_historico
        aba.columnconfigure(0, weight=1)
        aba.rowconfigure(1, weight=1)

        topo = ttk.Frame(aba)
        topo.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(topo, text="Análises feitas (as mais recentes primeiro)").pack(side="left")
        ttk.Button(topo, text="Atualizar", command=self._carregar_historico).pack(side="right")

        divisor = ttk.PanedWindow(aba, orient="vertical")
        divisor.grid(row=1, column=0, sticky="nsew")

        quadro_lista = ttk.Frame(divisor)
        quadro_lista.columnconfigure(0, weight=1)
        quadro_lista.rowconfigure(0, weight=1)
        self.lista_historico = ttk.Treeview(
            quadro_lista, columns=("data", "voicebank", "estrutura", "melhor"),
            show="headings", height=7, selectmode="browse")
        for coluna, titulo, largura in (("data", "Data", 130), ("voicebank", "Voicebank", 200),
                                        ("estrutura", "Estrutura", 160),
                                        ("melhor", "Melhor phonemizer", 220)):
            self.lista_historico.heading(coluna, text=titulo)
            self.lista_historico.column(coluna, width=largura, anchor="w",
                                        stretch=(coluna == "melhor"))
        barra = ttk.Scrollbar(quadro_lista, orient="vertical",
                              command=self.lista_historico.yview)
        self.lista_historico.configure(yscrollcommand=barra.set)
        self.lista_historico.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        self.lista_historico.bind("<<TreeviewSelect>>", self._ao_escolher_analise)
        divisor.add(quadro_lista, weight=1)

        self.painel_historico = PainelResultado(divisor, self.banco)
        divisor.add(self.painel_historico, weight=2)

    def _carregar_historico(self):
        selecionada = self.lista_historico.selection()
        self.lista_historico.delete(*self.lista_historico.get_children())
        itens = self.banco.listar_historico()
        for item in itens:
            melhor = "—"
            if item["melhor_phonemizer"]:
                melhor = f"{item['melhor_phonemizer']} ({item['melhor_score']:.2f})"
            self.lista_historico.insert("", "end", iid=str(item["id"]), values=(
                formatar_data(item["executada_em"]), item["voicebank"],
                item["estrutura_estimada"] or "—", melhor))
        if selecionada and self.lista_historico.exists(selecionada[0]):
            self.lista_historico.selection_set(selecionada[0])
        elif not itens:
            self.painel_historico.limpar("Nenhuma análise feita ainda.")
        else:
            self.painel_historico.limpar("Escolha uma análise na lista para ver o ranking.")

    def _ao_escolher_analise(self, _evento=None):
        selecionada = self.lista_historico.selection()
        if not selecionada:
            return
        analise = self.banco.obter_analise(int(selecionada[0]))
        if analise:
            self.painel_historico.mostrar(analise)

    # ---------- encerramento ----------

    def _fechar(self):
        self.banco.fechar()
        self.destroy()


def abrir(caminho_banco=CAMINHO_PADRAO):
    Janela(caminho_banco).mainloop()


if __name__ == "__main__":
    abrir()
