
"""Catálogo de phonemizers do OpenUtau e plugins externos."""

import json
from dataclasses import dataclass
from pathlib import Path

CAMINHO_JSON = Path(__file__).parent / "data" / "phonemizers.json"

ESTRUTURAS_DO_EXTRATOR = {
    "CV": ["CV"],
    "VCV": ["VCV"],
    "CVVC": ["CVVC"],
    "CVC": ["CVC"],
    "VCCX": ["VCCX"],
    "híbrido (VCV + CVVC)": ["VCV", "CVVC"],
    "desconhecido": [],
    "múltiplas": [],
}


@dataclass(frozen=True)
class Phonemizer:
    id: str
    nome: str
    idioma_banco: str
    idioma_letra: str
    estruturas: tuple
    origem: str
    verificado: bool
    evidencia: str


def carregar(caminho=CAMINHO_JSON):
    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    return [
        Phonemizer(
            id=item["id"],
            nome=item["nome"],
            idioma_banco=item["idioma_banco"],
            idioma_letra=item["idioma_letra"],
            estruturas=tuple(item["estruturas"]),
            origem=item["origem"],
            verificado=item["verificado"],
            evidencia=item["evidencia"],
        )
        for item in dados["phonemizers"]
    ]


def candidatos(
    phonemizers,
    idioma_banco=None,
    estruturas=None,
    incluir_plugins=True
):
    resultado = []

    for ph in phonemizers:
        if ph.origem == "plugin" and not incluir_plugins:
            continue

        if idioma_banco is not None:
            if ph.idioma_banco not in (idioma_banco, "qualquer"):
                continue

        if estruturas is not None and ph.idioma_banco != "qualquer":
            if not set(estruturas) & set(ph.estruturas):
                continue

        resultado.append(ph)

    return resultado
