"""Banco de dados local do VBMatch (SQLite).

Guarda os voicebanks, as características extraídas, o catálogo de phonemizers,
o gabarito do dataset, o histórico de análises e o retorno do usuário.
O esquema está em dados/esquema.sql.
"""
import csv
import sqlite3
from datetime import datetime
from pathlib import Path

CAMINHO_PADRAO = Path.home() / ".vbmatch" / "vbmatch.db"
ESQUEMA = Path(__file__).parent / "dados" / "esquema.sql"


def agora():
    return datetime.now().isoformat(timespec="seconds")


class Banco:
    def __init__(self, caminho=CAMINHO_PADRAO):
        if str(caminho) != ":memory:":
            Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        self.conexao = sqlite3.connect(str(caminho))
        self.conexao.row_factory = sqlite3.Row
        self.conexao.execute("PRAGMA foreign_keys = ON")
        self.criar_tabelas()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.fechar()

    def fechar(self):
        self.conexao.close()

    def criar_tabelas(self):
        self.conexao.executescript(ESQUEMA.read_text(encoding="utf-8"))

    # ---------- catálogo de phonemizers ----------

    def sincronizar_catalogo(self, phonemizers):
        """Grava (ou atualiza) os phonemizers do catálogo e suas estruturas."""
        with self.conexao:
            for ph in phonemizers:
                self.conexao.execute(
                    """INSERT INTO phonemizer
                       (codigo, nome, idioma_banco, idioma_letra, origem, verificado, evidencia)
                       VALUES (?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(codigo) DO UPDATE SET
                           nome = excluded.nome,
                           idioma_banco = excluded.idioma_banco,
                           idioma_letra = excluded.idioma_letra,
                           origem = excluded.origem,
                           verificado = excluded.verificado,
                           evidencia = excluded.evidencia""",
                    (ph.id, ph.nome, ph.idioma_banco, ph.idioma_letra,
                     ph.origem, int(ph.verificado), ph.evidencia),
                )
                phonemizer_id = self._id_phonemizer(ph.id)
                self.conexao.execute(
                    "DELETE FROM phonemizer_estrutura WHERE phonemizer_id = ?",
                    (phonemizer_id,),
                )
                self.conexao.executemany(
                    "INSERT INTO phonemizer_estrutura (phonemizer_id, estrutura) VALUES (?, ?)",
                    [(phonemizer_id, estrutura) for estrutura in ph.estruturas],
                )

    def _id_phonemizer(self, codigo):
        linha = self.conexao.execute(
            "SELECT id FROM phonemizer WHERE codigo = ?", (codigo,)
        ).fetchone()
        if linha is None:
            raise KeyError(f"Phonemizer desconhecido: {codigo}")
        return linha["id"]

    # ---------- voicebanks e características ----------

    def salvar_voicebank(self, nome, caminho, idioma=None, tipo_declarado=None,
                         origem=None, licenca=None):
        """Cadastra um voicebank (ou atualiza, se o caminho já existir). Devolve o id."""
        caminho = str(Path(caminho).expanduser().resolve())
        with self.conexao:
            self.conexao.execute(
                """INSERT INTO voicebank
                   (nome, caminho, idioma, tipo_declarado, origem, licenca, criado_em)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(caminho) DO UPDATE SET
                       nome = excluded.nome,
                       idioma = COALESCE(excluded.idioma, voicebank.idioma),
                       tipo_declarado = COALESCE(excluded.tipo_declarado, voicebank.tipo_declarado),
                       origem = COALESCE(excluded.origem, voicebank.origem),
                       licenca = COALESCE(excluded.licenca, voicebank.licenca)""",
                (nome, caminho, idioma, tipo_declarado, origem, licenca, agora()),
            )
        return self.conexao.execute(
            "SELECT id FROM voicebank WHERE caminho = ?", (caminho,)
        ).fetchone()["id"]

    def salvar_caracteristicas(self, voicebank_id, c):
        """Grava as características extraídas (substitui as anteriores do mesmo banco)."""
        with self.conexao:
            self.conexao.execute(
                """INSERT INTO caracteristicas
                   (voicebank_id, total_aliases, pct_vcv, pct_vc, pct_cv,
                    pct_fora_do_padrao, tem_subbanks, default_phonemizer, extraido_em)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(voicebank_id) DO UPDATE SET
                       total_aliases = excluded.total_aliases,
                       pct_vcv = excluded.pct_vcv,
                       pct_vc = excluded.pct_vc,
                       pct_cv = excluded.pct_cv,
                       pct_fora_do_padrao = excluded.pct_fora_do_padrao,
                       tem_subbanks = excluded.tem_subbanks,
                       default_phonemizer = excluded.default_phonemizer,
                       extraido_em = excluded.extraido_em""",
                (voicebank_id, c["total_aliases"], c["pct_vcv"], c["pct_vc"], c["pct_cv"],
                 c["pct_fora_do_padrao"], int(bool(c["tem_subbanks"])),
                 c.get("default_phonemizer"), agora()),
            )

    # ---------- análises, recomendações e retorno ----------

    def registrar_analise(self, voicebank_id, metodo, estrutura_estimada,
                          recomendacoes, experimento_id=None):
        """Grava uma análise e o seu ranking. Devolve o id da análise.

        recomendacoes: lista já ordenada, do melhor para o pior, em que cada item
        é um dicionário com 'codigo' (do phonemizer), 'score' e 'explicacao'.
        """
        with self.conexao:
            cursor = self.conexao.execute(
                """INSERT INTO analise
                   (voicebank_id, metodo, experimento_id, estrutura_estimada, executada_em)
                   VALUES (?, ?, ?, ?, ?)""",
                (voicebank_id, metodo, experimento_id, estrutura_estimada, agora()),
            )
            analise_id = cursor.lastrowid
            for posicao, rec in enumerate(recomendacoes, start=1):
                self.conexao.execute(
                    """INSERT INTO recomendacao
                       (analise_id, phonemizer_id, score, posicao, explicacao)
                       VALUES (?, ?, ?, ?, ?)""",
                    (analise_id, self._id_phonemizer(rec["codigo"]), rec["score"],
                     posicao, rec.get("explicacao")),
                )
        return analise_id

    def listar_historico(self, limite=50):
        """Análises mais recentes primeiro, com o phonemizer em 1º lugar."""
        linhas = self.conexao.execute(
            """SELECT a.id, v.nome AS voicebank, a.metodo, a.estrutura_estimada,
                      a.executada_em, p.nome AS melhor_phonemizer, r.score AS melhor_score
               FROM analise a
               JOIN voicebank v ON v.id = a.voicebank_id
               LEFT JOIN recomendacao r ON r.analise_id = a.id AND r.posicao = 1
               LEFT JOIN phonemizer p ON p.id = r.phonemizer_id
               ORDER BY a.id DESC
               LIMIT ?""",
            (limite,),
        ).fetchall()
        return [dict(linha) for linha in linhas]

    def obter_analise(self, analise_id):
        """Devolve a análise com o ranking completo e o retorno do usuário, se houver."""
        analise = self.conexao.execute(
            """SELECT a.id, v.nome AS voicebank, a.metodo, a.estrutura_estimada, a.executada_em
               FROM analise a JOIN voicebank v ON v.id = a.voicebank_id
               WHERE a.id = ?""",
            (analise_id,),
        ).fetchone()
        if analise is None:
            return None
        recomendacoes = self.conexao.execute(
            """SELECT r.id AS recomendacao_id, r.posicao, p.codigo, p.nome, r.score,
                      r.explicacao, t.funcionou, t.comentario
               FROM recomendacao r
               JOIN phonemizer p ON p.id = r.phonemizer_id
               LEFT JOIN retorno t ON t.recomendacao_id = r.id
               WHERE r.analise_id = ?
               ORDER BY r.posicao""",
            (analise_id,),
        ).fetchall()
        resultado = dict(analise)
        resultado["recomendacoes"] = [dict(r) for r in recomendacoes]
        return resultado

    def registrar_retorno(self, recomendacao_id, funcionou, comentario=None):
        """Registra se uma recomendação funcionou (substitui o retorno anterior)."""
        with self.conexao:
            self.conexao.execute(
                """INSERT INTO retorno (recomendacao_id, funcionou, comentario, criado_em)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(recomendacao_id) DO UPDATE SET
                       funcionou = excluded.funcionou,
                       comentario = excluded.comentario,
                       criado_em = excluded.criado_em""",
                (recomendacao_id, int(bool(funcionou)), comentario, agora()),
            )

    # ---------- gabarito do dataset ----------

    def definir_rotulo(self, voicebank_id, codigo_phonemizer, nivel_compat, fonte,
                       observacao=None):
        """Define quão compatível um voicebank é com um phonemizer (0 a 1)."""
        with self.conexao:
            self.conexao.execute(
                """INSERT INTO rotulo
                   (voicebank_id, phonemizer_id, nivel_compat, fonte, observacao, criado_em)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(voicebank_id, phonemizer_id) DO UPDATE SET
                       nivel_compat = excluded.nivel_compat,
                       fonte = excluded.fonte,
                       observacao = excluded.observacao,
                       criado_em = excluded.criado_em""",
                (voicebank_id, self._id_phonemizer(codigo_phonemizer), nivel_compat,
                 fonte, observacao, agora()),
            )

    def exportar_dataset(self, caminho_csv):
        """Exporta uma linha por voicebank: características + phonemizer mais compatível.
        Só entram voicebanks que têm características e pelo menos um rótulo.
        Devolve a quantidade de linhas escritas."""
        linhas = self.conexao.execute(
            """SELECT v.nome AS voicebank, v.idioma, c.total_aliases, c.pct_vcv, c.pct_vc,
                      c.pct_cv, c.pct_fora_do_padrao, c.tem_subbanks, c.default_phonemizer,
                      p.codigo AS phonemizer_correto, r.nivel_compat,
                      r.fonte AS fonte_do_rotulo
               FROM voicebank v
               JOIN caracteristicas c ON c.voicebank_id = v.id
               JOIN rotulo r ON r.id = (
                   SELECT r2.id FROM rotulo r2
                   WHERE r2.voicebank_id = v.id
                   ORDER BY r2.nivel_compat DESC, r2.id
                   LIMIT 1)
               JOIN phonemizer p ON p.id = r.phonemizer_id
               ORDER BY v.id"""
        ).fetchall()
        with open(caminho_csv, "w", newline="", encoding="utf-8") as arquivo:
            if linhas:
                escritor = csv.DictWriter(arquivo, fieldnames=linhas[0].keys())
                escritor.writeheader()
                for linha in linhas:
                    escritor.writerow(dict(linha))
        return len(linhas)
