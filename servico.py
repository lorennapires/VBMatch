"""Lógica da interface que não depende do Tkinter (fácil de testar)."""
from ..extrator import extrair_caracteristicas
from ..recomendador import recomendar

# Nome mostrado na janela e código usado no catálogo
IDIOMAS = [
    ("Japonês", "ja"),
    ("Português do Brasil", "pt-br"),
    ("Inglês", "en"),
    ("Coreano", "ko"),
    ("Chinês", "zh"),
    ("Filipino", "fil"),
    ("Francês", "fr"),
    ("Espanhol", "es"),
    ("Italiano", "it"),
    ("Alemão", "de"),
    ("Vietnamita", "vi"),
]


def analisar_e_salvar(banco, catalogo, pasta, idioma=None, idioma_letra=None, limite=8):
    """Analisa a pasta de um voicebank, grava tudo no banco e devolve
    (id da análise, características, resultado do recomendador).

    Levanta FileNotFoundError se a pasta não tiver nenhum oto.ini."""
    caracteristicas = extrair_caracteristicas(pasta)
    resultado = recomendar(caracteristicas, catalogo, idioma_banco=idioma,
                           idioma_letra=idioma_letra, limite=limite)

    voicebank_id = banco.salvar_voicebank(caracteristicas["voicebank"], pasta, idioma=idioma)
    banco.salvar_caracteristicas(voicebank_id, caracteristicas)
    analise_id = banco.registrar_analise(voicebank_id, "regras", resultado["estrutura"],
                                         resultado["recomendacoes"])
    return analise_id, caracteristicas, resultado
