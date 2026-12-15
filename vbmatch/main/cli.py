"""Linha de comando do VBMatch."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .banco import CAMINHO_PADRAO, Banco
from .catalogo import carregar
from .extrator import extrair_caracteristicas
from .recomendador import recomendar

COLUNAS_CSV = [
    "voicebank", "total_aliases", "pct_vcv", "pct_vc", "pct_cv",
    "pct_fora_do_padrao", "tem_subbanks", "default_phonemizer",
]


def salvar_csv(caminho, caracteristicas):
    caminho = Path(caminho)
    novo = not caminho.exists()
    with caminho.open("a", newline="", encoding="utf-8") as arq:
        escritor = csv.DictWriter(arq, fieldnames=COLUNAS_CSV)
        if novo:
            escritor.writeheader()
        escritor.writerow({c: caracteristicas.get(c) for c in COLUNAS_CSV})


def formatar_texto(caracteristicas, resultado):
    linhas = [
        f"Voicebank: {caracteristicas['voicebank']}",
        f"Aliases analisados: {caracteristicas['total_aliases']}",
        f"Estrutura estimada: {resultado['estrutura']} ({resultado['motivo']})",
        "",
    ]
    if resultado["recomendacoes"]:
        linhas.append("Ranking de phonemizers (pontuação de 0 a 1):")
        for posicao, rec in enumerate(resultado["recomendacoes"], start=1):
            linhas.append(f"{posicao}. {rec['nome']}: {rec['score']:.2f}")
            linhas.append(f"   {rec['explicacao']}")
    for aviso in resultado["avisos"]:
        linhas.append("")
        linhas.append(f"Aviso: {aviso}")
    return "\n".join(linhas)


def cmd_iniciar_banco(args):
    with Banco(args.banco) as banco:
        banco.sincronizar_catalogo(carregar())
        total = banco.conexao.execute("SELECT COUNT(*) FROM phonemizer").fetchone()[0]
    print(f"Banco pronto em {args.banco}. Phonemizers no catálogo: {total}.")
    return 0


def cmd_analisar(args):
    try:
        caracteristicas = extrair_caracteristicas(args.pasta)
    except FileNotFoundError as erro:
        print(erro, file=sys.stderr)
        return 1

    catalogo = carregar()
    resultado = recomendar(caracteristicas, catalogo, idioma_banco=args.idioma,
                           idioma_letra=args.idioma_letra, limite=args.limite)

    if args.json:
        print(json.dumps({"caracteristicas": caracteristicas, **resultado},
                         indent=2, ensure_ascii=False))
    else:
        print(formatar_texto(caracteristicas, resultado))

    if args.csv:
        salvar_csv(args.csv, caracteristicas)

    if args.salvar:
        with Banco(args.banco) as banco:
            banco.sincronizar_catalogo(catalogo)
            voicebank_id = banco.salvar_voicebank(caracteristicas["voicebank"], args.pasta,
                                                  idioma=args.idioma)
            banco.salvar_caracteristicas(voicebank_id, caracteristicas)
            analise_id = banco.registrar_analise(voicebank_id, "regras",
                                                 resultado["estrutura"],
                                                 resultado["recomendacoes"])
        print(f"\nSalvo no banco (voicebank {voicebank_id}, análise {analise_id}).")
    return 0


def cmd_janela(args):
    from .interface.janela import abrir  # importa aqui para o terminal não exigir o Tkinter
    abrir(args.banco)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="vbmatch")
    sub = parser.add_subparsers(dest="comando")

    janela = sub.add_parser("janela", help="abre a janela do VBMatch (padrão)")
    janela.add_argument("--banco", default=str(CAMINHO_PADRAO), help="caminho do arquivo .db")
    janela.set_defaults(funcao=cmd_janela)

    iniciar = sub.add_parser("iniciar-banco", help="cria o banco e carrega o catálogo")
    iniciar.add_argument("--banco", default=str(CAMINHO_PADRAO), help="caminho do arquivo .db")
    iniciar.set_defaults(funcao=cmd_iniciar_banco)

    analisar = sub.add_parser("analisar", help="analisa a pasta de um voicebank")
    analisar.add_argument("pasta", help="pasta do voicebank")
    analisar.add_argument("--idioma", help="idioma do voicebank (ja, pt-br, en, ko...)")
    analisar.add_argument("--idioma-letra", dest="idioma_letra",
                          help="idioma da letra (padrão: o mesmo do voicebank)")
    analisar.add_argument("--limite", type=int, default=5, help="tamanho do ranking")
    analisar.add_argument("--json", action="store_true", help="mostra o resultado em JSON")
    analisar.add_argument("--csv", help="acrescenta o resultado a um arquivo CSV")
    analisar.add_argument("--salvar", action="store_true",
                          help="grava voicebank, características e análise no banco")
    analisar.add_argument("--banco", default=str(CAMINHO_PADRAO), help="caminho do arquivo .db")
    analisar.set_defaults(funcao=cmd_analisar)

    args = parser.parse_args(argv)
    if args.comando is None:
        args = parser.parse_args(["janela"])
    return args.funcao(args)
