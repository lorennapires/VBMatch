
"""Lógica central de análise do VBMatch, independente do Tkinter."""

from pathlib import Path

from .extrator import extrair_caracteristicas
from .recomendador import recomendar


# Idiomas contemplados no escopo do projeto.
# Primeiro valor: nome apresentado na interface.
# Segundo valor: código utilizado no catálogo.
IDIOMAS = [
    ("Japonês", "ja"),
    ("Inglês", "en"),
    ("Português do Brasil", "pt-br"),
]


def analisar_e_salvar(
    banco,
    catalogo,
    pasta,
    idioma=None,
    idioma_letra=None,
    limite=8,
    incluir_plugins=False,
):
    """
    Analisa um voicebank, calcula suas características,
    gera recomendações e registra o resultado no histórico.

    Parâmetros:
        banco: conexão com o banco SQLite.
        catalogo: lista de phonemizers disponíveis.
        pasta: caminho da pasta do voicebank.
        idioma: idioma do voicebank (ja, en ou pt-br).
        idioma_letra: idioma utilizado na letra.
        limite: quantidade máxima de recomendações.
        incluir_plugins: permite incluir plugins externos no ranking.

    Retorna:
        (analise_id, caracteristicas, resultado)

    Levanta:
        FileNotFoundError: quando nenhum oto.ini é encontrado.
        ValueError: quando os parâmetros são inválidos.
    """

    pasta = Path(pasta).expanduser()

    if not pasta.exists():
        raise FileNotFoundError(
            f"A pasta do voicebank não foi encontrada: {pasta}"
        )

    if not pasta.is_dir():
        raise ValueError(
            "O caminho informado não é uma pasta válida."
        )

    idiomas_validos = {codigo for _, codigo in IDIOMAS}

    if idioma is not None and idioma not in idiomas_validos:
        raise ValueError(
            f"Idioma não suportado: {idioma}. "
            "Utilize ja, en ou pt-br."
        )

    if idioma_letra is not None and idioma_letra not in idiomas_validos:
        raise ValueError(
            f"Idioma da letra não suportado: {idioma_letra}. "
            "Utilize ja, en ou pt-br."
        )

    if not isinstance(limite, int) or limite < 1:
        raise ValueError(
            "O limite de recomendações deve ser um inteiro positivo."
        )

    if not catalogo:
        raise ValueError(
            "O catálogo de phonemizers está vazio."
        )

    # 1. Extração dos aliases e características do voicebank.
    caracteristicas = extrair_caracteristicas(pasta)

    # 2. Identificação da estrutura e geração do ranking.
    resultado = recomendar(
        caracteristicas,
        catalogo,
        idioma_banco=idioma,
        idioma_letra=idioma_letra,
        incluir_plugins=incluir_plugins,
        limite=limite,
    )

    # 3. Cadastro ou atualização do voicebank.
    voicebank_id = banco.salvar_voicebank(
        nome=caracteristicas["voicebank"],
        caminho=pasta,
        idioma=idioma,
        tipo_declarado=caracteristicas.get("estrutura_declarada"),
    )

    # 4. Armazenamento das características extraídas.
    banco.salvar_caracteristicas(
        voicebank_id,
        caracteristicas,
    )

    # 5. Registro da análise e das recomendações no histórico.
    analise_id = banco.registrar_analise(
        voicebank_id,
        "regras",
        resultado["estrutura"],
        resultado["recomendacoes"],
    )

    return (
        analise_id,
        caracteristicas,
        resultado,
    )
