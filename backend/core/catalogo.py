"""Catálogo de phonemizers do OpenUtau.

Os dados ficam em dados/phonemizers.json e vêm da página "Phonemizers" da wiki
oficial do OpenUtau. Para acrescentar ou corrigir um phonemizer, edite o JSON;
não é preciso mexer neste arquivo.
"""
import json
from dataclasses import dataclass
from pathlib import Path

CAMINHO_JSON = Path(__file__).parent / "dados" / "phonemizers.json"

# Idiomas de voicebank cobertos pelo mapeamento: japonês, inglês e português do Brasil
IDIOMAS_MAPEADOS = ("ja", "en", "pt-br")

# Como as estimativas do extrator se traduzem em estruturas do catálogo
ESTRUTURAS_DO_EXTRATOR = {
    "CV": ["CV"],
    "VCV": ["VCV"],
    "CVVC": ["CVVC"],
    "híbrido (VCV + CVVC)": ["VCV", "CVVC"],
    "desconhecido": [],
}


@dataclass(frozen=True)
class Phonemizer:
    id: str
    nome: str
    idioma_banco: str      # idioma do voicebank que ele atende
    idioma_letra: str      # idioma em que o usuário escreve a letra
    estruturas: tuple      # estruturas de voicebank que ele aceita
    origem: str            # "embutido" ou "plugin"
    verificado: bool       # False quando só aparece listado na wiki
    evidencia: str         # resumo do que a wiki diz


def carregar(caminho=CAMINHO_JSON):
    """Lê o JSON e devolve a lista de phonemizers."""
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


def candidatos(phonemizers, idioma_banco=None, estruturas=None, incluir_plugins=False):
    """Filtra os phonemizers que poderiam atender a um voicebank.

    idioma_banco: código do idioma do banco (por exemplo "ja" ou "pt-br").
        Se for None, não filtra por idioma. O phonemizer DEFAULT sempre passa.
    estruturas: lista de estruturas do banco (por exemplo ["VCV"]).
        Se for None, não filtra por estrutura. Basta o phonemizer aceitar uma delas.
    incluir_plugins: inclui os phonemizers distribuídos à parte.
    """
    resultado = []
    for ph in phonemizers:
        if ph.origem == "plugin" and not incluir_plugins:
            continue
        if idioma_banco is not None and ph.idioma_banco not in (idioma_banco, "qualquer"):
            continue
        if estruturas is not None and ph.idioma_banco != "qualquer":
            if not set(estruturas) & set(ph.estruturas):
                continue
        resultado.append(ph)
    return resultado


def por_idioma(phonemizers, idiomas=IDIOMAS_MAPEADOS, incluir_plugins=False):
    """Agrupa o catálogo pelo idioma do voicebank que cada phonemizer atende.

    Devolve um dicionário {idioma: [phonemizers]} com os idiomas pedidos
    (por padrão japonês, inglês e português do Brasil). O DEFAULT, que atende
    qualquer idioma, aparece em todos os grupos.
    """
    return {
        idioma: candidatos(phonemizers, idioma_banco=idioma, incluir_plugins=incluir_plugins)
        for idioma in idiomas
    }
