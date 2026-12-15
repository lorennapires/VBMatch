"""Conversão de hiragana e katakana para romaji.

Usada só para descobrir o padrão dos aliases (CV, VCV, VC). A grafia exata do
romaji não importa; o que importa é saber se o som termina em vogal.
"""

_SILABAS = (
    "あ:a い:i う:u え:e お:o か:ka き:ki く:ku け:ke こ:ko "
    "さ:sa し:shi す:su せ:se そ:so た:ta ち:chi つ:tsu て:te と:to "
    "な:na に:ni ぬ:nu ね:ne の:no は:ha ひ:hi ふ:fu へ:he ほ:ho "
    "ま:ma み:mi む:mu め:me も:mo や:ya ゆ:yu よ:yo "
    "ら:ra り:ri る:ru れ:re ろ:ro わ:wa を:o ん:n "
    "が:ga ぎ:gi ぐ:gu げ:ge ご:go ざ:za じ:ji ず:zu ぜ:ze ぞ:zo "
    "だ:da ぢ:ji づ:zu で:de ど:do ば:ba び:bi ぶ:bu べ:be ぼ:bo "
    "ぱ:pa ぴ:pi ぷ:pu ぺ:pe ぽ:po ゔ:vu"
)
SILABAS = dict(par.split(":") for par in _SILABAS.split())

VOGAIS_PEQUENAS = {"ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o"}
YOON_VOGAL = {"ゃ": "a", "ゅ": "u", "ょ": "o"}
YOON_PREFIXO = {
    "き": "ky", "ぎ": "gy", "し": "sh", "じ": "j", "ち": "ch", "ぢ": "j",
    "に": "ny", "ひ": "hy", "び": "by", "ぴ": "py", "み": "my", "り": "ry",
}


def _katakana_para_hiragana(texto):
    saida = []
    for ch in texto:
        codigo = ord(ch)
        if 0x30A1 <= codigo <= 0x30F6:
            saida.append(chr(codigo - 0x60))
        else:
            saida.append(ch)
    return "".join(saida)


def kana_para_romaji(token):
    """Converte um token escrito em kana para romaji.

    Tokens já em ASCII voltam como estão. Devolve None se houver qualquer
    caractere que a tabela não reconheça (kanji, símbolos, 'っ', 'ー' etc.).
    """
    if token.isascii():
        return token

    texto = _katakana_para_hiragana(token)
    saida = []
    i = 0
    while i < len(texto):
        ch = texto[i]
        proximo = texto[i + 1] if i + 1 < len(texto) else ""
        if ch in YOON_PREFIXO and proximo in YOON_VOGAL:
            saida.append(YOON_PREFIXO[ch] + YOON_VOGAL[proximo])
            i += 2
        elif ch in SILABAS:
            saida.append(SILABAS[ch])
            i += 1
        elif ch in VOGAIS_PEQUENAS:
            saida.append(VOGAIS_PEQUENAS[ch])
            i += 1
        else:
            return None
    return "".join(saida)
