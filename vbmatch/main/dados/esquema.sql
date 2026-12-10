-- Esquema do banco de dados do VBMatch (SQLite).
-- Tabelas: voicebank, caracteristicas, phonemizer, phonemizer_estrutura,
--          rotulo, experimento, analise, recomendacao, retorno.

PRAGMA foreign_keys = ON;

-- Cada voicebank analisado ou cadastrado no dataset
CREATE TABLE IF NOT EXISTS voicebank (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    nome           TEXT NOT NULL,
    caminho        TEXT NOT NULL UNIQUE,
    idioma         TEXT,
    tipo_declarado TEXT,
    origem         TEXT,
    licenca        TEXT,
    criado_em      TEXT NOT NULL
);

-- Características extraídas do voicebank (uma linha por voicebank)
CREATE TABLE IF NOT EXISTS caracteristicas (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    voicebank_id       INTEGER NOT NULL UNIQUE
                       REFERENCES voicebank(id) ON DELETE CASCADE,
    total_aliases      INTEGER NOT NULL,
    pct_vcv            REAL NOT NULL,
    pct_vc             REAL NOT NULL,
    pct_cv             REAL NOT NULL,
    pct_fora_do_padrao REAL NOT NULL,
    tem_subbanks       INTEGER NOT NULL DEFAULT 0 CHECK (tem_subbanks IN (0, 1)),
    default_phonemizer TEXT,
    extraido_em        TEXT NOT NULL
);

-- Catálogo de phonemizers (carregado de dados/phonemizers.json)
CREATE TABLE IF NOT EXISTS phonemizer (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo       TEXT NOT NULL UNIQUE,
    nome         TEXT NOT NULL,
    idioma_banco TEXT NOT NULL,
    idioma_letra TEXT NOT NULL,
    origem       TEXT NOT NULL CHECK (origem IN ('embutido', 'plugin')),
    verificado   INTEGER NOT NULL CHECK (verificado IN (0, 1)),
    evidencia    TEXT
);

-- Estruturas de voicebank que cada phonemizer aceita
CREATE TABLE IF NOT EXISTS phonemizer_estrutura (
    phonemizer_id INTEGER NOT NULL
                  REFERENCES phonemizer(id) ON DELETE CASCADE,
    estrutura     TEXT NOT NULL,
    PRIMARY KEY (phonemizer_id, estrutura)
);

-- Gabarito do dataset: nível de compatibilidade de um voicebank com um phonemizer
-- (0 = incompatível, 1 = totalmente compatível)
CREATE TABLE IF NOT EXISTS rotulo (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    voicebank_id  INTEGER NOT NULL
                  REFERENCES voicebank(id) ON DELETE CASCADE,
    phonemizer_id INTEGER NOT NULL
                  REFERENCES phonemizer(id) ON DELETE CASCADE,
    nivel_compat  REAL NOT NULL CHECK (nivel_compat BETWEEN 0 AND 1),
    fonte         TEXT NOT NULL,
    observacao    TEXT,
    criado_em     TEXT NOT NULL,
    UNIQUE (voicebank_id, phonemizer_id)
);

-- Experimentos de aprendizado de máquina (modelo, formulação e resultado)
CREATE TABLE IF NOT EXISTS experimento (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    algoritmo         TEXT NOT NULL,
    formulacao        TEXT NOT NULL,
    conjunto_features TEXT,
    metrica           TEXT,
    resultado         REAL,
    criado_em         TEXT NOT NULL
);

-- Uma execução de análise sobre um voicebank (o histórico do usuário)
CREATE TABLE IF NOT EXISTS analise (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    voicebank_id       INTEGER NOT NULL
                       REFERENCES voicebank(id) ON DELETE CASCADE,
    metodo             TEXT NOT NULL CHECK (metodo IN ('regras', 'modelo')),
    experimento_id     INTEGER REFERENCES experimento(id),
    estrutura_estimada TEXT,
    executada_em       TEXT NOT NULL
);

-- Ranking gerado por uma análise
CREATE TABLE IF NOT EXISTS recomendacao (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    analise_id    INTEGER NOT NULL
                  REFERENCES analise(id) ON DELETE CASCADE,
    phonemizer_id INTEGER NOT NULL REFERENCES phonemizer(id),
    score         REAL NOT NULL,
    posicao       INTEGER NOT NULL CHECK (posicao >= 1),
    explicacao    TEXT,
    UNIQUE (analise_id, posicao)
);

-- Retorno do usuário: a recomendação funcionou ou não
CREATE TABLE IF NOT EXISTS retorno (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    recomendacao_id INTEGER NOT NULL UNIQUE
                   REFERENCES recomendacao(id) ON DELETE CASCADE,
    funcionou      INTEGER NOT NULL CHECK (funcionou IN (0, 1)),
    comentario     TEXT,
    criado_em      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_analise_voicebank ON analise(voicebank_id);
CREATE INDEX IF NOT EXISTS idx_rotulo_voicebank ON rotulo(voicebank_id);
