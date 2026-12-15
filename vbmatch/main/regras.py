"""Baseline por regras: estima a estrutura do voicebank a partir das porcentagens.

Os limiares abaixo são um ponto de partida e serão calibrados com o dataset.
Esta etapa devolve a ESTRUTURA (CV, VCV, CVVC, híbrido); a escolha do phonemizer
depende também do idioma e da lista de phonemizers, que ainda será montada.
"""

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
