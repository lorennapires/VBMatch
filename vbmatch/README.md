# VBMatch

Análise estrutural de voicebanks UTAU e modelagem de compatibilidade para recomendação de phonemizers com aprendizado de máquina. Aplicativo desktop em Python.

## Passos de construção

1. Estrutura do projeto e catálogo de phonemizers (feito)
2. Banco de dados SQLite: voicebanks, características, rótulos, histórico e retorno (feito)
3. Recomendador por regras: ranking de phonemizers com pontuação e justificativas (feito)
4. Janela desktop (Tkinter): escolher a pasta, analisar e ver o ranking (feito)
5. Histórico e retorno do usuário dentro da janela (feito)
6. Relatório de cobertura: aliases que faltam para cada phonemizer
7. Módulo de aprendizado de máquina: treino com o dataset e comparação com as regras
8. Empacotamento e testes finais

O cronograma por datas está no documento do projeto.

## Como usar (estado atual)

Para abrir a janela:

```
python -m vbmatch
```

No Windows e no macOS o Tkinter já vem com o Python. No Linux, instale com `sudo apt install python3-tk`.

Na janela, escolha a pasta do voicebank, o idioma e clique em Analisar. Toda análise fica salva no histórico, e dá para marcar se cada recomendação funcionou ou não.

Pela linha de comando:

```
python -m vbmatch iniciar-banco
python -m vbmatch analisar caminho/da/pasta_do_voicebank --idioma ja
python -m vbmatch analisar caminho/da/pasta_do_voicebank --idioma ja --idioma-letra en
python -m vbmatch analisar caminho/da/pasta_do_voicebank --idioma ja --salvar
python -m vbmatch analisar caminho/da/pasta_do_voicebank --idioma ja --json
```

Idiomas usados no catálogo: `ja`, `en`, `pt-br`, `ko`, `zh`, `fil`, `fr`, `es`, `it`, `de`, `vi`.

O banco fica em `~/.vbmatch/vbmatch.db` (use `--banco caminho.db` para trocar). Testes: `python -m unittest discover tests`

## Estrutura

- `vbmatch/kana.py`: converte hiragana e katakana para romaji.
- `vbmatch/extrator.py`: lê o `oto.ini` e calcula as características.
- `vbmatch/regras.py`: estima a estrutura do banco (CV, VCV, CVVC ou híbrido).
- `vbmatch/catalogo.py`: carrega e filtra o catálogo de phonemizers.
- `vbmatch/recomendador.py`: gera o ranking, a pontuação e as justificativas.
- `vbmatch/banco.py`: acesso ao banco de dados SQLite.
- `vbmatch/dados/phonemizers.json`: o catálogo (35 phonemizers, tirados da wiki do OpenUtau).
- `vbmatch/dados/esquema.sql`: o esquema do banco (9 tabelas).
- `vbmatch/interface/servico.py`: analisa, grava no banco e devolve o resultado (sem Tkinter, fácil de testar).
- `vbmatch/interface/painel.py`: painel com o ranking, a justificativa e os botões de retorno.
- `vbmatch/interface/janela.py`: janela principal, com as abas Análise e Histórico.
- `vbmatch/cli.py`: linha de comando (sem argumentos, abre a janela).
- `tests/`: testes automáticos.

## Critério de compatibilidade (versão inicial)

1. Filtros: só entram phonemizers do idioma do banco e da letra (se informados). Plugins ficam de fora.
2. Estrutura: o phonemizer precisa aceitar pelo menos uma das estruturas estimadas para o banco.
3. Pontuação de 0 a 1: 0,75 pela parte das estruturas do banco que ele aceita, mais 0,25 por ser específico (aceitar poucas estruturas além das do banco). A pontuação cai até 50% quando há muitos aliases fora do padrão.

A pontuação não é probabilidade. Os pesos são um ponto de partida e serão calibrados com o dataset.

## Ainda não verificado

- O catálogo foi montado a partir da página "Phonemizers" da wiki do OpenUtau (editada em 2 de abril de 2026). As estruturas de cada phonemizer são a minha leitura do texto e precisam de revisão. A data de consulta registrada nos arquivos anteriores (25/10/2026) está errada.
- Nomes das chaves do `character.yaml` (`default_phonemizer`, `subbanks`): conferir na documentação do OpenUtau.
- Formato dos aliases dos bancos em português (BRAPA): o extrator ainda não reconhece o formato CVC, então esses bancos caem no aviso do recomendador.
- Limiares das regras e pesos da pontuação: valores iniciais, a calibrar com o dataset.
- O extrator só foi testado com voicebanks fictícios.
- A janela foi testada em uma tela virtual no Linux; ainda não foi aberta no Windows nem no macOS.
