"""Normalização de kana japonês para uma forma latina simplificada.

A conversão serve à identificação estrutural dos aliases, não à fonemização.
Não tenta converter kanji nem símbolos próprios de aliases.
"""
import unicodedata

_SILABAS = dict(par.split(":") for par in (
    "あ:a い:i う:u え:e お:o か:ka き:ki く:ku け:ke こ:ko "
    "さ:sa し:shi す:su せ:se そ:so た:ta ち:chi つ:tsu て:te と:to "
    "な:na に:ni ぬ:nu ね:ne の:no は:ha ひ:hi ふ:fu へ:he ほ:ho "
    "ま:ma み:mi む:mu め:me も:mo や:ya ゆ:yu よ:yo "
    "ら:ra り:ri る:ru れ:re ろ:ro わ:wa を:o ん:n "
    "が:ga ぎ:gi ぐ:gu げ:ge ご:go ざ:za じ:ji ず:zu ぜ:ze ぞ:zo "
    "だ:da ぢ:ji づ:zu で:de ど:do ば:ba び:bi ぶ:bu べ:be ぼ:bo "
    "ぱ:pa ぴ:pi ぷ:pu ぺ:pe ぽ:po ゔ:vu"
).split())

_PEQUENAS = {"ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o"}
_YOON_VOGAL = {"ゃ": "a", "ゅ": "u", "ょ": "o"}
_YOON_PREFIXO = {
    "き": "ky", "ぎ": "gy", "し": "sh", "じ": "j", "ち": "ch", "ぢ": "j",
    "に": "ny", "ひ": "hy", "び": "by", "ぴ": "py", "み": "my", "り": "ry",
}


def _normalizar_katakana(texto):
    # NFKC também converte katakana de meia largura para a forma padrão.
    texto = unicodedata.normalize("NFKC", texto)
    saida = []
    for ch in texto:
        codigo = ord(ch)
        if 0x30A1 <= codigo <= 0x30F6:
            saida.append(chr(codigo - 0x60))
        else:
            saida.append(ch)
    return "".join(saida)


def kana_para_romaji(token):
    """Converte hiragana/katakana comum; retorna None para símbolos/kanji.

    Trata yoon, sokuon (っ) e prolongamento (ー). A saída é aproximada e
    utilizada somente para classificar a estrutura do alias.
    """
    if token.isascii():
        return token
    texto = _normalizar_katakana(token)
    saida = []
    i = 0
    while i < len(texto):
        ch = texto[i]
        proximo = texto[i + 1] if i + 1 < len(texto) else ""
        if ch == "っ":
            # Duplica a primeira consoante da próxima sílaba quando possível.
            if proximo in _SILABAS:
                proxima = _SILABAS[proximo]
            elif proximo in _YOON_PREFIXO:
                proxima = _YOON_PREFIXO[proximo]
            else:
                return None
            if not proxima or proxima[0] in "aeiou":
                return None
            saida.append(proxima[0])
            i += 1
        elif ch == "ー":
            anterior = "".join(saida)
            vogal = next((c for c in reversed(anterior) if c in "aeiou"), None)
            if vogal is None:
                return None
            saida.append(vogal)
            i += 1
        elif ch in _YOON_PREFIXO and proximo in _YOON_VOGAL:
            saida.append(_YOON_PREFIXO[ch] + _YOON_VOGAL[proximo])
            i += 2
        elif ch in _SILABAS:
            saida.append(_SILABAS[ch])
            i += 1
        elif ch in _PEQUENAS:
            saida.append(_PEQUENAS[ch])
            i += 1
        else:
            return None
    return "".join(saida)
