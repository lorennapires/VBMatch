"""Extração de características estruturais de um voicebank UTAU."""
import re
from pathlib import Path

from .kana import kana_para_romaji

VOGAIS = set("aeiou")

# Sufixos de altura como "_C4" ou "_G#3", comuns em bancos com várias alturas
SUFIXO_ALTURA = re.compile(r"_[A-G][#b]?[0-9]$")

# Hiragana e katakana: se um arquivo lido como Shift-JIS não tem nenhum, o
# "japonês" decodificado é quase certamente texto cp1252 (acentos) mal lido.
KANA = re.compile(r"[\u3040-\u30ff]")


def ler_texto(caminho):
    """Lê um arquivo de texto testando as codificações mais comuns em oto.ini."""
    dados = Path(caminho).read_bytes()
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    try:
        texto = dados.decode("shift_jis")
        if texto.isascii() or KANA.search(texto):
            return texto
    except UnicodeDecodeError:
        pass
    try:
        return dados.decode("cp1252")
    except UnicodeDecodeError:
        return dados.decode("latin-1")


def extrair_aliases(caminho_oto):
    """Cada linha do oto.ini tem o formato:
    arquivo.wav=alias,offset,consoante,cutoff,preutterance,overlap
    Se o alias estiver vazio, o UTAU usa o nome do arquivo."""
    aliases = []
    for linha in ler_texto(caminho_oto).splitlines():
        if "=" not in linha:
            continue
        arquivo, _, resto = linha.partition("=")
        alias = resto.split(",")[0].strip()
        if not alias:
            alias = Path(arquivo.strip()).stem
        aliases.append(alias)
    return aliases


def normalizar(alias):
    """Tira o sufixo de altura e converte kana para romaji.
    Devolve None se o alias tiver caracteres não reconhecidos."""
    alias = SUFIXO_ALTURA.sub("", alias).strip()
    partes = []
    for token in alias.split():
        romaji = kana_para_romaji(token)
        if romaji is None:
            return None
        partes.append(romaji.lower())
    return " ".join(partes)


def classificar(alias):
    """Devolve 'cv', 'vcv', 'vc' ou 'fora_do_padrao'."""
    texto = normalizar(alias)
    if not texto:
        return "fora_do_padrao"

    sem_simbolos = texto.replace(" ", "").replace("-", "")
    if not sem_simbolos.isalpha():
        return "fora_do_padrao"

    partes = texto.split()
    if len(partes) == 1:
        if texto[-1] in VOGAIS or texto == "n":
            return "cv"
        return "fora_do_padrao"

    if len(partes) == 2:
        primeira, segunda = partes
        if primeira == "-" or primeira[-1] in VOGAIS:
            return "vcv" if segunda[-1] in VOGAIS else "vc"

    return "fora_do_padrao"


def ler_character_yaml(pasta):
    """Lê só o que interessa do character.yaml, sem depender de bibliotecas:
    o phonemizer padrão (default_phonemizer) e a presença de subbanks."""
    arquivo = Path(pasta) / "character.yaml"
    if not arquivo.exists():
        return None, False
    texto = ler_texto(arquivo)
    padrao = re.search(r"^default_phonemizer:[ \t]*['\"]?([^\s'\"#]+)", texto, re.M)
    tem_subbanks = bool(re.search(r"^subbanks:", texto, re.M))
    return (padrao.group(1) if padrao else None), tem_subbanks


def extrair_caracteristicas(pasta):
    pasta = Path(pasta)
    arquivos_oto = sorted(pasta.rglob("oto.ini"))
    if not arquivos_oto:
        raise FileNotFoundError(f"Nenhum oto.ini encontrado em {pasta}")

    # Aliases únicos, para bancos com várias alturas não inflarem a contagem
    aliases = set()
    for oto in arquivos_oto:
        aliases.update(extrair_aliases(oto))

    contagem = {"cv": 0, "vcv": 0, "vc": 0, "fora_do_padrao": 0}
    for alias in aliases:
        contagem[classificar(alias)] += 1

    total = len(aliases)

    def pct(valor):
        return round(100 * valor / total, 1) if total else 0.0

    padrao, tem_subbanks = ler_character_yaml(pasta)

    return {
        "voicebank": pasta.name,
        "total_aliases": total,
        "pct_vcv": pct(contagem["vcv"]),
        "pct_vc": pct(contagem["vc"]),
        "pct_cv": pct(contagem["cv"]),
        "pct_fora_do_padrao": pct(contagem["fora_do_padrao"]),
        "tem_subbanks": tem_subbanks,
        "default_phonemizer": padrao,
    }
