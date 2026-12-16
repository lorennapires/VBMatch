
"""Regras para identificação estrutural de voicebanks."""

LIMIAR_FORA_DO_PADRAO = 50.0
LIMIAR_PRESENTE = 10.0


def estimar_estrutura(caracteristicas):
    declarada = caracteristicas.get("estrutura_declarada")

    # Uma declaração explícita tem prioridade sobre a inferência.
    if declarada:
        return {
            "estrutura": declarada,
            "motivo": (
                f"Estrutura {declarada} declarada pelo voicebank; "
                "a compatibilidade dos aliases ainda precisa ser validada."
            ),
            "origem": "declarada",
        }

    vcv = caracteristicas["pct_vcv"]
    vc = caracteristicas["pct_vc"]
    cv = caracteristicas["pct_cv"]
    fora = caracteristicas["pct_fora_do_padrao"]

    if fora > LIMIAR_FORA_DO_PADRAO:
        return {
            "estrutura": "desconhecido",
            "motivo": (
                f"{fora}% dos aliases estão fora dos padrões "
                "reconhecidos pelo extrator."
            ),
            "origem": "inferida",
        }

    tem_vcv = vcv >= LIMIAR_PRESENTE
    tem_vc = vc >= LIMIAR_PRESENTE
    tem_cv = cv >= LIMIAR_PRESENTE

    if tem_vcv and tem_vc:
        estrutura = "híbrido (VCV + CVVC)"
        motivo = f"{vcv}% VCV e {vc}% VC"

    elif tem_vcv:
        estrutura = "VCV"
        motivo = f"{vcv}% de aliases VCV"

    elif tem_vc:
        estrutura = "CVVC"
        motivo = f"{vc}% de aliases VC junto de aliases CV"

    elif tem_cv:
        estrutura = "CV"
        motivo = f"{cv}% de aliases CV"

    else:
        estrutura = "desconhecido"
        motivo = "Nenhum padrão chegou ao limiar mínimo."

    return {
        "estrutura": estrutura,
        "motivo": motivo,
        "origem": "inferida",
    }
