"""Relatório em PDF de uma análise do VBMatch (usa a biblioteca reportlab)."""
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .servico import IDIOMAS

NOMES_IDIOMAS = {codigo: nome for nome, codigo in IDIOMAS}
NOMES_METODOS = {"regras": "Baseado em regras", "modelo": "Aprendizado de máquina"}
TEXTO_RETORNO = {None: "—", 1: "Funcionou", 0: "Não funcionou"}

COR_CABECALHO = colors.HexColor("#e6e6e6")
COR_LINHA = colors.HexColor("#bbbbbb")
COR_AVISO = colors.HexColor("#8a4b00")

TITULO = ParagraphStyle("titulo", fontName="Helvetica-Bold", fontSize=18, leading=22,
                        spaceAfter=2)
SUBTITULO = ParagraphStyle("subtitulo", fontName="Helvetica", fontSize=9, leading=12,
                           textColor=colors.HexColor("#666666"), spaceAfter=8)
SECAO = ParagraphStyle("secao", fontName="Helvetica-Bold", fontSize=12, leading=15,
                       spaceBefore=16, spaceAfter=6)
CORPO = ParagraphStyle("corpo", fontName="Helvetica", fontSize=10, leading=14)
CELULA = ParagraphStyle("celula", fontName="Helvetica", fontSize=9.5, leading=12)
CELULA_NEGRITO = ParagraphStyle("celula_negrito", parent=CELULA, fontName="Helvetica-Bold")
CELULA_CENTRO = ParagraphStyle("celula_centro", parent=CELULA, alignment=1)
CELULA_CENTRO_NEGRITO = ParagraphStyle("celula_centro_negrito", parent=CELULA_CENTRO,
                                       fontName="Helvetica-Bold")
ITEM = ParagraphStyle("item", parent=CORPO, fontName="Helvetica-Bold", spaceBefore=8,
                      spaceAfter=2)
AVISO = ParagraphStyle("aviso", parent=CORPO, textColor=COR_AVISO, spaceAfter=4)
NOTA = ParagraphStyle("nota", fontName="Helvetica", fontSize=8.5, leading=11,
                      textColor=colors.HexColor("#666666"), spaceBefore=14)


def obter_dados(banco, analise_id):
    """Junta tudo o que o relatório precisa: análise, ranking, voicebank e características."""
    dados = banco.obter_analise(analise_id)
    if dados is None:
        return None
    linha = banco.conexao.execute(
        """SELECT v.caminho, v.idioma, c.total_aliases, c.pct_vcv, c.pct_vc, c.pct_cv,
                  c.pct_fora_do_padrao, c.tem_subbanks, c.default_phonemizer
           FROM analise a
           JOIN voicebank v ON v.id = a.voicebank_id
           LEFT JOIN caracteristicas c ON c.voicebank_id = v.id
           WHERE a.id = ?""",
        (analise_id,),
    ).fetchone()
    dados["caminho"] = linha["caminho"]
    dados["idioma"] = linha["idioma"]
    if linha["total_aliases"] is None:
        dados["caracteristicas"] = None
    else:
        dados["caracteristicas"] = {
            chave: linha[chave] for chave in (
                "total_aliases", "pct_vcv", "pct_vc", "pct_cv", "pct_fora_do_padrao",
                "tem_subbanks", "default_phonemizer")
        }
    return dados


def _num(valor, casas=1):
    return f"{valor:.{casas}f}".replace(".", ",")


def _pct(valor):
    return f"{_num(valor)}%"


def _p(texto, estilo=CELULA):
    return Paragraph(escape(str(texto)), estilo)


def _data(texto_iso):
    try:
        return datetime.fromisoformat(texto_iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return texto_iso or ""


def _estilo_tabela(com_cabecalho):
    comandos = [
        ("GRID", (0, 0), (-1, -1), 0.5, COR_LINHA),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    if com_cabecalho:
        comandos.append(("BACKGROUND", (0, 0), (-1, 0), COR_CABECALHO))
    else:
        comandos.append(("BACKGROUND", (0, 0), (0, -1), COR_CABECALHO))
    return TableStyle(comandos)


def _rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2 * cm, 1.2 * cm, "VBMatch")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def gerar_pdf(caminho_pdf, dados, avisos=(), motivo=None):
    """Grava o relatório em caminho_pdf.

    dados: dicionário devolvido por obter_dados().
    avisos: avisos do recomendador (eles não ficam salvos no banco).
    motivo: explicação da estrutura estimada, se houver."""
    documento = SimpleDocTemplate(
        str(caminho_pdf), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title=f"Relatório VBMatch - {dados['voicebank']}", author="VBMatch")
    conteudo = [
        Paragraph("Relatório de análise do voicebank", TITULO),
        Paragraph(f"Gerado pelo VBMatch em {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                  SUBTITULO),
    ]

    # Identificação da análise
    estrutura = dados["estrutura_estimada"] or "desconhecida"
    if motivo:
        estrutura = f"{estrutura} ({motivo})"
    idioma = NOMES_IDIOMAS.get(dados.get("idioma"), "Não informado")
    informacoes = [
        ("Voicebank", dados["voicebank"]),
        ("Pasta", dados.get("caminho", "")),
        ("Idioma do voicebank", idioma),
        ("Análise feita em", _data(dados["executada_em"])),
        ("Método", NOMES_METODOS.get(dados["metodo"], dados["metodo"])),
        ("Estrutura estimada", estrutura),
    ]
    tabela_info = Table([[_p(rotulo, CELULA_NEGRITO), _p(valor)] for rotulo, valor in informacoes],
                        colWidths=[4.2 * cm, 12.8 * cm])
    tabela_info.setStyle(_estilo_tabela(com_cabecalho=False))
    conteudo.append(tabela_info)

    # Características
    c = dados.get("caracteristicas")
    conteudo.append(Paragraph("Características extraídas", SECAO))
    if c is None:
        conteudo.append(Paragraph("Não há características registradas para este voicebank.",
                                  CORPO))
    else:
        linhas = [
            ("Total de aliases", str(c["total_aliases"])),
            ("Aliases VCV", _pct(c["pct_vcv"])),
            ("Aliases VC", _pct(c["pct_vc"])),
            ("Aliases CV", _pct(c["pct_cv"])),
            ("Aliases fora do padrão", _pct(c["pct_fora_do_padrao"])),
            ("Possui subbanks", "Sim" if c["tem_subbanks"] else "Não"),
            ("Phonemizer padrão declarado", c["default_phonemizer"] or "Não declarado"),
        ]
        tabela_c = Table([[_p(r, CELULA_NEGRITO), _p(v)] for r, v in linhas],
                         colWidths=[6 * cm, 11 * cm])
        tabela_c.setStyle(_estilo_tabela(com_cabecalho=False))
        conteudo.append(tabela_c)

    # Ranking
    recomendacoes = dados["recomendacoes"]
    conteudo.append(Paragraph("Ranking de phonemizers", SECAO))
    if not recomendacoes:
        conteudo.append(Paragraph("Nenhum phonemizer pôde ser recomendado para este banco.",
                                  CORPO))
    else:
        cabecalho = [_p("Posição", CELULA_CENTRO_NEGRITO), _p("Phonemizer", CELULA_NEGRITO),
                     _p("Pontuação (0 a 1)", CELULA_CENTRO_NEGRITO),
                     _p("Seu retorno", CELULA_CENTRO_NEGRITO)]
        linhas = [cabecalho]
        for rec in recomendacoes:
            linhas.append([
                _p(rec["posicao"], CELULA_CENTRO), _p(rec["nome"]),
                _p(_num(rec["score"], 2), CELULA_CENTRO),
                _p(TEXTO_RETORNO[rec["funcionou"]], CELULA_CENTRO)])
        tabela_r = Table(linhas, colWidths=[1.8 * cm, 8.2 * cm, 3.2 * cm, 3.8 * cm],
                         repeatRows=1)
        tabela_r.setStyle(_estilo_tabela(com_cabecalho=True))
        conteudo.append(tabela_r)

        conteudo.append(Paragraph("Justificativas", SECAO))
        for rec in recomendacoes:
            conteudo.append(Paragraph(
                escape(f"{rec['posicao']}. {rec['nome']} (pontuação {_num(rec['score'], 2)})"),
                ITEM))
            conteudo.append(Paragraph(escape(rec["explicacao"] or ""), CORPO))

    # Avisos
    if avisos:
        conteudo.append(Paragraph("Avisos", SECAO))
        for aviso in avisos:
            conteudo.append(Paragraph(escape(aviso), AVISO))

    conteudo.append(Spacer(1, 4))
    conteudo.append(Paragraph(
        "A pontuação indica a compatibilidade em uma escala de 0 a 1 e não é uma "
        "probabilidade. A análise usa apenas a estrutura dos aliases do oto.ini e não "
        "avalia o áudio do voicebank.", NOTA))

    documento.build(conteudo, onFirstPage=_rodape, onLaterPages=_rodape)
