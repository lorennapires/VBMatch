"""Linha de comando do VBMatch."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .banco import CAMINHO_PADRAO, Banco
from .catalogo import IDIOMAS_MAPEADOS, carregar, por_idioma
from .extrator import extrair_caracteristicas
from .regras import recomendar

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


def cmd_iniciar_banco(args):
    with Banco(args.banco) as banco:
        banco.sincronizar_catalogo(carregar())
        total = banco.conexao.execute("SELECT COUNT(*) FROM phonemizer").fetchone()[0]
    print(f"Banco pronto em {args.banco}. Phonemizers no catálogo: {total}.")
    return 0


def cmd_catalogo(args):
    idiomas = [args.idioma] if args.idioma else list(IDIOMAS_MAPEADOS)
    mapa = por_idioma(carregar(), idiomas, incluir_plugins=args.incluir_plugins)
    for idioma, lista in mapa.items():
        print(f"{idioma} ({len(lista)} phonemizers)")
        for ph in lista:
            estruturas = ", ".join(ph.estruturas) if ph.estruturas else "estruturas não verificadas"
            print(f"  {ph.id:<20} {ph.nome} [{estruturas}]")
    return 0


def cmd_analisar(args):
    try:
        caracteristicas = extrair_caracteristicas(args.pasta)
    except FileNotFoundError as erro:
        print(erro, file=sys.stderr)
        return 1

    recomendacao = recomendar(caracteristicas, carregar(), args.idioma)
    resultado = {"caracteristicas": caracteristicas,
                 "estimativa_por_regras": recomendacao["estimativa"],
                 "idioma": recomendacao["idioma"],
                 "phonemizers_compativeis": recomendacao["compativeis"]}
    print(json.dumps(resultado, indent=2, ensure_ascii=False))

    if args.csv:
        salvar_csv(args.csv, caracteristicas)

    if args.salvar:
        with Banco(args.banco) as banco:
            voicebank_id = banco.salvar_voicebank(caracteristicas["voicebank"], args.pasta,
                                                  idioma=args.idioma)
            banco.salvar_caracteristicas(voicebank_id, caracteristicas)
        print(f"Salvo no banco (voicebank id {voicebank_id}).")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="vbmatch")
    sub = parser.add_subparsers(dest="comando", required=True)

    iniciar = sub.add_parser("iniciar-banco", help="cria o banco e carrega o catálogo")
    iniciar.add_argument("--banco", default=str(CAMINHO_PADRAO), help="caminho do arquivo .db")
    iniciar.set_defaults(funcao=cmd_iniciar_banco)

    catalogo = sub.add_parser("catalogo", help="lista os phonemizers por idioma")
    catalogo.add_argument("--idioma", help="mostra só um idioma (ja, en, pt-br...)")
    catalogo.add_argument("--incluir-plugins", action="store_true",
                          help="inclui os phonemizers distribuídos como plugin")
    catalogo.set_defaults(funcao=cmd_catalogo)

    analisar = sub.add_parser("analisar", help="analisa a pasta de um voicebank")
    analisar.add_argument("pasta", help="pasta do voicebank")
    analisar.add_argument("--idioma", help="idioma do voicebank (ja, en, pt-br...)")
    analisar.add_argument("--csv", help="acrescenta o resultado a um arquivo CSV")
    analisar.add_argument("--salvar", action="store_true",
                          help="grava o voicebank e as características no banco")
    analisar.add_argument("--banco", default=str(CAMINHO_PADRAO), help="caminho do arquivo .db")
    analisar.set_defaults(funcao=cmd_analisar)

    args = parser.parse_args(argv)
    return args.funcao(args)
