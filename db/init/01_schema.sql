-- Схема базы знаний веб-агента. Выполняется автоматически при первом
-- запуске контейнера БД (docker-compose монтирует папку db/init).

-- 1) Включаем расширение pgvector: типы и операторы для векторов.
CREATE EXTENSION IF NOT EXISTS vector;

-- 2) Таблица чанков. Один ряд = один кусок документа (~800 токенов)
--    вместе с его эмбеддингом и метаданными для ссылки на источник.
CREATE TABLE IF NOT EXISTS doc_chunks (
    id          BIGSERIAL    PRIMARY KEY,
    source_file TEXT         NOT NULL,      -- имя исходного файла
    chunk_index INTEGER      NOT NULL,      -- номер чанка внутри файла (0, 1, 2, ...)
    section     TEXT,                       -- заголовок раздела (напр. «Расчёт №4»), если найден
    content     TEXT         NOT NULL,      -- исходный текст чанка (именно его цитируем)
    token_count INTEGER,                    -- сколько токенов в чанке (справочно)
    embedding   vector(1536) NOT NULL,      -- эмбеддинг (OpenAI text-embedding-3-small = 1536)
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    UNIQUE (source_file, chunk_index)       -- защита от дублей при повторной индексации
);

-- 3) Индекс для быстрого поиска ближайших по КОСИНУСНОЙ близости.
--    HNSW хорошо подходит для небольших и средних объёмов и быстрых запросов.
CREATE INDEX IF NOT EXISTS doc_chunks_embedding_idx
    ON doc_chunks USING hnsw (embedding vector_cosine_ops);

-- ПРИМЕЧАНИЕ: размерность vector(1536) привязана к модели эмбеддингов.
-- Если сменить провайдера/модель (напр. на Voyage), нужно изменить и это число,
-- и EMBEDDING_DIM в .env, и переиндексировать документы.
