"""Recomendador baseado em regras.

Etapa 1: estimar a estrutura do voicebank (CV, VCV, CVVC ou híbrido) a partir das
porcentagens de cada padrão de alias.
Etapa 2: selecionar, no catálogo, os phonemizers compatíveis com essa estrutura e
com o idioma do voicebank.

Critérios de compatibilidade
----------------------------
Um phonemizer é compatível com um voicebank quando atende a todos os critérios:

1. Idioma: o idioma do banco que o phonemizer atende é o mesmo do voicebank, ou é
   "qualquer" (caso do DEFAULT). Se o idioma do voicebank não for informado, esse
   critério não filtra nada.
2. Estrutura: o phonemizer aceita pelo menos uma das estruturas estimadas para o
   voicebank (ver ESTRUTURAS_DO_EXTRATOR em catalogo.py). O DEFAULT não depende de
   estrutura, pois o usuário digita os aliases diretamente. Quando a estrutura é
   "desconhecido", só o DEFAULT é compatível.
3. Verificação: phonemizers distribuídos como plugin, cujos dados não foram
   verificados, não são recomendados.

Os limiares abaixo são um ponto de partida e serão calibrados com o dataset.
A ordenação por pontuação e as justificativas fazem parte da etapa seguinte.
"""
from .catalogo import ESTRUTURAS_DO_EXTRATOR, candidatos

LIMIAR_FORA_DO_PADRAO = 50.0  # acima disso, o banco não é reconhecido
LIMIAR_PRESENTE = 10.0        # porcentagem mínima para um padrão "contar"


def estimar_estrutura(caracteristicas):
    vcv = caracteristicas["pct_vcv"]
    vc = caracteristicas["pct_vc"]
    cv = caracteristicas["pct_cv"]
    fora = caracteristicas["pct_fora_do_padrao"]

    if fora > LIMIAR_FORA_DO_PADRAO:
        return {"estrutura": "desconhecido",
                "motivo": f"{fora}% dos aliases estão fora do padrão reconhecido"}

    tem_vcv = vcv >= LIMIAR_PRESENTE
    tem_vc = vc >= LIMIAR_PRESENTE
    tem_cv = cv >= LIMIAR_PRESENTE

    if tem_vcv and tem_vc:
        return {"estrutura": "híbrido (VCV + CVVC)",
                "motivo": f"{vcv}% de aliases VCV e {vc}% de aliases VC"}
    if tem_vcv:
        return {"estrutura": "VCV", "motivo": f"{vcv}% de aliases VCV"}
    if tem_vc:
        return {"estrutura": "CVVC", "motivo": f"{vc}% de aliases VC junto de aliases CV"}
    if tem_cv:
        return {"estrutura": "CV", "motivo": f"{cv}% de aliases CV e quase nenhuma transição"}

    return {"estrutura": "desconhecido", "motivo": "nenhum padrão chegou ao limiar mínimo"}


def recomendar(caracteristicas, phonemizers, idioma=None):
    """Seleciona os phonemizers compatíveis com um voicebank.

    caracteristicas: dicionário devolvido por extrair_caracteristicas.
    phonemizers: lista do catálogo (catalogo.carregar()).
    idioma: código do idioma do voicebank (por exemplo "ja"); None não filtra por idioma.

    Devolve {"estimativa": {...}, "idioma": ..., "compativeis": [...]}, em que
    "compativeis" segue a ordem do catálogo.
    """
    estimativa = estimar_estrutura(caracteristicas)
    estruturas = ESTRUTURAS_DO_EXTRATOR[estimativa["estrutura"]]
    compativeis = candidatos(phonemizers, idioma_banco=idioma, estruturas=estruturas)
    return {
        "estimativa": estimativa,
        "idioma": idioma,
        "compativeis": [
            {
                "codigo": ph.id,
                "nome": ph.nome,
                "idioma_banco": ph.idioma_banco,
                "estruturas": list(ph.estruturas),
            }
            for ph in compativeis
        ],
    }
