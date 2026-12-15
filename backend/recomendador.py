"""Recomendador por regras: gera o ranking de phonemizers para um voicebank.

Critério de compatibilidade (versão inicial, a calibrar com o dataset):

1. Filtros. Só entram phonemizers do idioma do banco e da letra (quando
   informados). Plugins ficam de fora, a menos que sejam pedidos.
2. Estrutura. O extrator estima a estrutura do banco (CV, VCV, CVVC ou híbrido).
   O phonemizer precisa aceitar pelo menos uma dessas estruturas.
3. Pontuação, de 0 a 1:
     base = 0,75 x (estruturas do banco que ele aceita / estruturas do banco)
          + 0,25 x (estruturas do banco que ele aceita / estruturas que ele aceita)
   O primeiro termo mede se ele atende o banco; o segundo favorece phonemizers
   mais específicos. A base é reduzida em até 50% quando muitos aliases estão
   fora do padrão reconhecido (a estimativa fica menos confiável).

A pontuação NÃO é probabilidade.
"""
from .catalogo import ESTRUTURAS_DO_EXTRATOR
from .regras import estimar_estrutura

PESO_ESTRUTURA = 0.75
PESO_ESPECIFICIDADE = 0.25
PENALIDADE_FORA_DO_PADRAO = 0.5
PONTUACAO_SEM_CONFIRMACAO = 0.2
LIMIAR_AVISO_FORA_DO_PADRAO = 20.0


def _pontuar(estruturas_banco, phonemizer, pct_fora):
    banco = set(estruturas_banco)
    aceitas = set(phonemizer.estruturas)
    comuns = banco & aceitas
    if not comuns:
        return 0.0, comuns
    cobertura = len(comuns) / len(banco)
    especificidade = len(comuns) / len(aceitas)
    base = PESO_ESTRUTURA * cobertura + PESO_ESPECIFICIDADE * especificidade
    fator = 1 - PENALIDADE_FORA_DO_PADRAO * min(pct_fora, 100.0) / 100
    return round(base * fator, 2), comuns


def _explicar(phonemizer, estrutura, motivo, estruturas_banco, comuns):
    aceitas = ", ".join(phonemizer.estruturas)
    if comuns == set(estruturas_banco):
        texto = f"Aceita {aceitas}, e o banco foi estimado como {estrutura} ({motivo})."
    else:
        faltam = ", ".join(sorted(set(estruturas_banco) - comuns))
        texto = (f"Aceita {aceitas}, mas o banco também tem aliases {faltam} "
                 f"({motivo}).")
    if len(phonemizer.estruturas) > len(comuns):
        texto += " Aceita outras estruturas além das do banco, então é menos específico."
    return f"{texto} Segundo a wiki do OpenUtau: {phonemizer.evidencia}"


def recomendar(caracteristicas, phonemizers, idioma_banco=None, idioma_letra=None,
               incluir_plugins=False, limite=5):
    """Devolve a estrutura estimada, o ranking e os avisos.

    caracteristicas: dicionário do extrator.
    phonemizers: lista do catálogo (catalogo.carregar()).
    idioma_banco: idioma do voicebank (por exemplo "ja"). Opcional.
    idioma_letra: idioma da letra. Se for None, usa o idioma do banco.
    """
    estimativa = estimar_estrutura(caracteristicas)
    estrutura, motivo = estimativa["estrutura"], estimativa["motivo"]
    estruturas_banco = ESTRUTURAS_DO_EXTRATOR.get(estrutura, [])
    pct_fora = caracteristicas["pct_fora_do_padrao"]

    if idioma_letra is None:
        idioma_letra = idioma_banco

    # 1. Filtros por plugin e idioma
    elegiveis = []
    for ph in phonemizers:
        if ph.origem == "plugin" and not incluir_plugins:
            continue
        if idioma_banco is not None and ph.idioma_banco not in (idioma_banco, "qualquer"):
            continue
        if idioma_letra is not None and ph.idioma_letra not in (idioma_letra, "qualquer"):
            continue
        elegiveis.append(ph)

    # 2. e 3. Estrutura e pontuação
    pontuados = []
    if estruturas_banco:
        for ph in elegiveis:
            pontuacao, comuns = _pontuar(estruturas_banco, ph, pct_fora)
            if pontuacao > 0:
                pontuados.append({
                    "codigo": ph.id, "nome": ph.nome, "score": pontuacao,
                    "explicacao": _explicar(ph, estrutura, motivo, estruturas_banco, comuns),
                })

    avisos = []
    if idioma_banco is None:
        avisos.append("Idioma não informado: o ranking mistura phonemizers de todos os idiomas.")

    # Sem nenhum phonemizer compatível: mostra os do idioma, sem confirmação
    if not pontuados and idioma_banco is not None:
        candidatos_idioma = [ph for ph in elegiveis if ph.id != "default"]
        for ph in candidatos_idioma:
            pontuados.append({
                "codigo": ph.id, "nome": ph.nome, "score": PONTUACAO_SEM_CONFIRMACAO,
                "explicacao": (f"É um phonemizer do idioma informado, mas a estrutura do "
                               f"banco não foi confirmada ({motivo}). "
                               f"Segundo a wiki do OpenUtau: {ph.evidencia}"),
            })
        if pontuados:
            avisos.append("A estrutura estimada não bate com nenhum phonemizer do idioma. "
                          "Confira o formato dos aliases: o extrator ainda não reconhece "
                          "o formato CVC dos bancos BRAPA.")

    if not pontuados:
        avisos.append("Não foi possível recomendar um phonemizer para este banco.")

    if pct_fora > LIMIAR_AVISO_FORA_DO_PADRAO:
        avisos.append(f"{pct_fora}% dos aliases estão fora do padrão reconhecido, "
                      "então a estimativa pode estar errada.")
    padrao = caracteristicas.get("default_phonemizer")
    if padrao:
        avisos.append(f"O autor declarou o phonemizer padrão {padrao} no character.yaml. "
                      "Confira se ele está no ranking.")

    pontuados.sort(key=lambda item: (-item["score"], item["nome"]))
    return {"estrutura": estrutura, "motivo": motivo,
            "recomendacoes": pontuados[:limite], "avisos": avisos}
