
"""Extração de características estruturais de voicebanks UTAU/OpenUtau.

Mantém os campos consumidos pelo banco atual e acrescenta metadados
informativos sem confundir phonemizer declarado com estrutura comprovada.
"""
import re
import unicodedata
from pathlib import Path

from .kana import kana_para_romaji

VOGAIS = set("aeiou")
SUFIXO_ALTURA = re.compile(r"_[A-G][#b]?[0-9]$", re.IGNORECASE)
CODIFICACOES = ("utf-8-sig", "shift_jis", "cp932", "cp1252")

ESTRUTURAS_POR_PHONEMIZER = {
    "portuguesebrazilvccxplugin": "VCCX",
    "vccx": "VCCX",
    "vccv": "VCCV",
    "cvvc": "CVVC",
    "vcv": "VCV",
    "cvc": "CVC",
    "cv": "CV",
}

ESTRUTURAS_POR_PASTA = {
    "CV", "VCV", "CVVC", "CVC", "VCCX", "VCCV"
}


def ler_texto(caminho):
    """Lê texto tentando codificações comuns em voicebanks japoneses."""
    dados = Path(caminho).read_bytes()

    for codificacao in CODIFICACOES:
        try:
            return dados.decode(codificacao)
        except (UnicodeDecodeError, LookupError):
            continue

    return dados.decode("latin-1", errors="replace")


def extrair_aliases(caminho_oto):
    """Extrai o alias à direita do sinal '=' de cada linha válida."""
    aliases = []

    for linha in ler_texto(caminho_oto).splitlines():
        linha = linha.strip()

        if not linha or linha.startswith(";") or "=" not in linha:
            continue

        arquivo, _, resto = linha.partition("=")
        alias = resto.split(",", 1)[0].strip()

        if not alias:
            alias = Path(arquivo.strip()).stem

        if alias:
            aliases.append(alias)

    return aliases


def _normalizar_token(token):
    token = unicodedata.normalize("NFKC", token.strip())

    # Alguns voicebanks japoneses prefixam aliases auxiliares com x/X.
    token = re.sub(r"^[xX](?=[ぁ-ゖァ-ヺ])", "", token)

    convertido = kana_para_romaji(token)

    if convertido is None:
        # Para EN/PT-BR, normaliza acentos apenas para análise.
        if token.isascii() or all(
            "LATIN" in unicodedata.name(c, "")
            for c in token if c.isalpha()
        ):
            convertido = unicodedata.normalize("NFKD", token)

            convertido = "".join(
                c for c in convertido
                if not unicodedata.combining(c)
            )
        else:
            return None

    return convertido.lower()


def normalizar(alias):
    """Normaliza alias para análise sem alterar o texto original."""
    alias = unicodedata.normalize("NFKC", str(alias or ""))
    alias = SUFIXO_ALTURA.sub("", alias).strip()

    if not alias:
        return None

    partes = []

    for token in alias.split():
        normalizado = _normalizar_token(token)

        if normalizado is None:
            return None

        partes.append(normalizado)

    return " ".join(partes)


def _som(token):
    token = token.lower()

    if token == "-":
        return "-"

    if not token or not token.isalpha():
        return ""

    return token


def eh_auxiliar(alias):
    """Reconhece marcadores explícitos de respiração e efeitos."""
    texto = unicodedata.normalize(
        "NFKC", str(alias or "")
    ).strip().lower()

    marcadores = (
        "息", "breath", "inhale", "exhale", "br", "asp"
    )

    return any(m in texto for m in marcadores) and not any(
        c in texto
        for c in "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
    )


def classificar(alias):
    """Classifica CV, VCV e VC.

    Formatos não cobertos ficam fora do padrão até receberem
    regras específicas de reconhecimento.
    """
    if eh_auxiliar(alias):
        return "fora_do_padrao"

    texto = normalizar(alias)

    if not texto:
        return "fora_do_padrao"

    partes = texto.split()

    if len(partes) == 1:
        token = _som(partes[0])

        if not token:
            return "fora_do_padrao"

        if token == "n" or (
            token[-1] in VOGAIS
            and any(c not in VOGAIS for c in token[:-1])
        ):
            return "cv"

        return "fora_do_padrao"

    if len(partes) == 2:
        primeira, segunda = map(_som, partes)

        if not primeira or not segunda:
            return "fora_do_padrao"

        if primeira == "-" or primeira[-1] in VOGAIS:
            return "vcv" if segunda[-1] in VOGAIS else "vc"

    return "fora_do_padrao"


def ler_character_yaml(pasta):
    """Retorna (default_phonemizer, tem_subbanks)."""
    arquivo = Path(pasta) / "character.yaml"

    if not arquivo.exists():
        return None, False

    texto = ler_texto(arquivo)

    padrao = re.search(
        r"^\s*default_phonemizer\s*:\s*(?:[\"']([^\"']+)[\"']|([^\s#]+))",
        texto,
        re.M
    )

    tem_subbanks = bool(
        re.search(r"^\s*subbanks\s*:", texto, re.M)
    )

    phonemizer = (
        (padrao.group(1) or padrao.group(2)).strip()
        if padrao else None
    )

    return phonemizer, tem_subbanks


def identificar_estruturas_declaradas(pasta, phonemizer=None):
    """Obtém indícios explícitos sem tratá-los como validação."""

    encontradas = set()

    if phonemizer:
        chave = re.sub(
            r"[^a-z0-9]", "", phonemizer.lower()
        )

        for nome, estrutura in ESTRUTURAS_POR_PHONEMIZER.items():
            chave_nome = re.sub(
                r"[^a-z0-9]", "", nome.lower()
            )

            if chave == chave_nome or chave.endswith(chave_nome):
                encontradas.add(estrutura)

    for oto in Path(pasta).rglob("oto.ini"):
        for parte in oto.parent.parts:
            nome = unicodedata.normalize(
                "NFKC", parte
            ).upper()

            if nome in ESTRUTURAS_POR_PASTA:
                encontradas.add(nome)

    return sorted(encontradas)


def extrair_caracteristicas(pasta):
    pasta = Path(pasta).expanduser().resolve()

    if not pasta.is_dir():
        raise NotADirectoryError(
            f"A pasta do voicebank não existe: {pasta}"
        )

    arquivos_oto = sorted(pasta.rglob("oto.ini"))

    if not arquivos_oto:
        raise FileNotFoundError(
            f"Nenhum oto.ini encontrado em {pasta}"
        )

    aliases = set()

    for oto in arquivos_oto:
        aliases.update(extrair_aliases(oto))

    contagem = {
        "cv": 0,
        "vcv": 0,
        "vc": 0,
        "fora_do_padrao": 0
    }

    for alias in aliases:
        contagem[classificar(alias)] += 1

    total = len(aliases)

    def pct(valor):
        return round(100 * valor / total, 1) if total else 0.0

    padrao, tem_subbanks = ler_character_yaml(pasta)

    estruturas_declaradas = identificar_estruturas_declaradas(
        pasta, padrao
    )

    estrutura_declarada = (
        estruturas_declaradas[0]
        if len(estruturas_declaradas) == 1
        else None
    )

    return {
        "voicebank": pasta.name,
        "total_aliases": total,
        "pct_vcv": pct(contagem["vcv"]),
        "pct_vc": pct(contagem["vc"]),
        "pct_cv": pct(contagem["cv"]),
        "pct_fora_do_padrao": pct(contagem["fora_do_padrao"]),
        "tem_subbanks": tem_subbanks,
        "default_phonemizer": padrao,
        "estrutura_declarada": estrutura_declarada,
        "estruturas_em_subpastas": estruturas_declaradas,
        "quantidade_arquivos_oto": len(arquivos_oto),
    }