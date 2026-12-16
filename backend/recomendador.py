
"""Recomendador por regras para voicebanks UTAU/OpenUtau."""

import re
import unicodedata

from .catalogo import ESTRUTURAS_DO_EXTRATOR
from .regras import estimar_estrutura

PESO_ESTRUTURA = 0.75
PESO_ESPECIFICIDADE = 0.25
PENALIDADE_FORA_DO_PADRAO = 0.5
LIMIAR_AVISO_FORA_DO_PADRAO = 20.0


def _normalizar_nome(texto):
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def _phonemizer_declarado(nome, phonemizers):
    if not nome:
        return None

    alvo = _normalizar_nome(nome)

    # Correspondências conhecidas entre character.yaml e catálogo.
    equivalencias = {
        "openutaupluginbuiltinjapanesepresamphonemizer": "ja-presamp",
        "japanesepresamphonemizer": "ja-presamp",
        "portuguesebrazilvccxplugin": "pt-br-vccx",
    }

    codigo = equivalencias.get(alvo)

    if codigo:
        for ph in phonemizers:
            if ph.id == codigo:
                return ph

    for ph in phonemizers:
        if alvo in (
            _normalizar_nome(ph.id),
            _normalizar_nome(ph.nome)
        ):
            return ph

    return None


def _pontuar(estruturas_banco, phonemizer, pct_fora):
    banco = set(estruturas_banco)
    aceitas = set(phonemizer.estruturas)
    comuns = banco & aceitas

    if not comuns:
        return 0.0, comuns

    cobertura = len(comuns) / len(banco)
    especificidade = len(comuns) / len(aceitas)

    base = (
        PESO_ESTRUTURA * cobertura
        + PESO_ESPECIFICIDADE * especificidade
    )

    fator = 1 - (
        PENALIDADE_FORA_DO_PADRAO
        * min(pct_fora, 100.0) / 100
    )

    return round(base * fator, 2), comuns


def _explicar(
    phonemizer,
    estrutura,
    motivo,
    estruturas_banco,
    comuns
):
    aceitas = ", ".join(phonemizer.estruturas)

    if comuns == set(estruturas_banco):
        texto = (
            f"Aceita {aceitas}, e a estrutura do banco "
            f"foi identificada como {estrutura} ({motivo})."
        )
    else:
        faltam = ", ".join(
            sorted(set(estruturas_banco) - comuns)
        )

        texto = (
            f"Aceita {aceitas}, mas não cobre todas as "
            f"estruturas identificadas. Estruturas não cobertas: {faltam}."
        )

    texto += f" Evidência: {phonemizer.evidencia}"

    if not phonemizer.verificado:
        texto += " Este plugin ainda precisa de validação prática."

    return texto


def recomendar(
    caracteristicas,
    phonemizers,
    idioma_banco=None,
    idioma_letra=None,
    incluir_plugins=True,
    limite=8
):
    estimativa = estimar_estrutura(caracteristicas)

    estrutura = estimativa["estrutura"]
    motivo = estimativa["motivo"]
    origem_estrutura = estimativa.get("origem", "inferida")

    estruturas_banco = ESTRUTURAS_DO_EXTRATOR.get(
        estrutura, []
    )

    pct_fora = caracteristicas.get(
        "pct_fora_do_padrao", 100.0
    )

    if idioma_letra is None:
        idioma_letra = idioma_banco

    elegiveis = []

    for ph in phonemizers:
        if ph.origem == "plugin" and not incluir_plugins:
            continue

        if idioma_banco is not None:
            if ph.idioma_banco not in (
                idioma_banco, "qualquer"
            ):
                continue

        if idioma_letra is not None:
            if ph.idioma_letra not in (
                idioma_letra, "qualquer"
            ):
                continue

        elegiveis.append(ph)

    padrao = caracteristicas.get("default_phonemizer")
    declarado = _phonemizer_declarado(
        padrao, elegiveis
    )

    pontuados = []
    codigos_incluidos = set()

    # Primeiro: compatibilidade estrutural calculável.
    if estruturas_banco:
        for ph in elegiveis:
            pontuacao, comuns = _pontuar(
                estruturas_banco, ph, pct_fora
            )

            if pontuacao <= 0:
                continue

            pontuados.append({
                "codigo": ph.id,
                "nome": ph.nome,
                "score": pontuacao,
                "explicacao": _explicar(
                    ph,
                    estrutura,
                    motivo,
                    estruturas_banco,
                    comuns
                ),
            })

            codigos_incluidos.add(ph.id)

    # Segundo: phonemizer declarado pelo autor.
    if declarado and declarado.id not in codigos_incluidos:
        pontuados.append({
            "codigo": declarado.id,
            "nome": declarado.nome,
            "score": 0.0,
            "explicacao": (
                "PONTUAÇÃO NÃO CALCULADA. "
                f"O autor declarou este phonemizer: {padrao}. "
                "A declaração é uma evidência de configuração, "
                "mas não comprova a compatibilidade dos aliases. "
                f"Estrutura identificada: {estrutura}. "
                f"Evidência: {declarado.evidencia}"
            ),
        })

        codigos_incluidos.add(declarado.id)

    # Terceiro: apresentar candidatos do idioma quando
    # ainda não há evidência estrutural suficiente.
    if not estruturas_banco:
        for ph in elegiveis:
            if ph.id == "default":
                continue

            if ph.id in codigos_incluidos:
                continue

            pontuados.append({
                "codigo": ph.id,
                "nome": ph.nome,
                "score": 0.0,
                "explicacao": (
                    "PONTUAÇÃO NÃO CALCULADA. "
                    f"Phonemizer candidato para o idioma selecionado. "
                    f"A estrutura do banco não foi confirmada: {motivo}. "
                    f"Evidência: {ph.evidencia}"
                ),
            })

            codigos_incluidos.add(ph.id)

    avisos = []

    if idioma_banco is None:
        avisos.append(
            "Idioma não informado. Não é possível filtrar "
            "corretamente os phonemizers."
        )

    if padrao and declarado is None:
        avisos.append(
            f"O voicebank declarou {padrao}, mas esse phonemizer "
            "não foi encontrado no catálogo."
        )

    if origem_estrutura == "declarada":
        avisos.append(
            f"A estrutura {estrutura} foi declarada. "
            "A análise dos aliases ainda precisa confirmar "
            "a compatibilidade."
        )

    if pct_fora > LIMIAR_AVISO_FORA_DO_PADRAO:
        avisos.append(
            f"{pct_fora}% dos aliases estão fora dos padrões "
            "reconhecidos. A estimativa estrutural pode estar incompleta."
        )

    if not pontuados:
        avisos.append(
            "Nenhum candidato foi encontrado para a combinação "
            "de idiomas selecionada. Verifique o catálogo."
        )

    # Candidatos com compatibilidade calculada aparecem primeiro.
    pontuados.sort(
        key=lambda item: (
            item["score"] == 0.0,
            -item["score"],
            item["nome"]
        )
    )

    return {
        "estrutura": estrutura,
        "motivo": motivo,
        "origem_estrutura": origem_estrutura,
        "recomendacoes": pontuados[:limite],
        "avisos": avisos,
    }
