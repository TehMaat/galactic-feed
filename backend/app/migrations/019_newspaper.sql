-- Edizione come giornale (#92). layout: come si legge, «list» (elenco di card) o «paper» (giornale).
ALTER TABLE edition_configs ADD COLUMN layout TEXT NOT NULL DEFAULT 'list' CHECK (layout IN ('list', 'paper'));

-- I pezzi scritti dall'AI unendo gli articoli di più fonti. Senza un pezzo, nel giornale si usa il
-- sommario dell'articolo principale. edition_id NULL: scritto in anticipo, prima che l'uscita esca.
CREATE TABLE edition_stories (
  id         INTEGER PRIMARY KEY,
  config_id  INTEGER NOT NULL REFERENCES edition_configs(id) ON DELETE CASCADE,
  edition_id INTEGER REFERENCES editions(id) ON DELETE CASCADE,
  article_id INTEGER NOT NULL REFERENCES articles(id) ON DELETE CASCADE,  -- l'articolo principale
  size       TEXT    NOT NULL CHECK (size IN ('lead', 'story', 'brief')),
  title      TEXT    NOT NULL,
  body       TEXT    NOT NULL,              -- JSON: i paragrafi
  differs    TEXT    NOT NULL DEFAULT '',   -- dove le fonti dicono cose diverse
  sources    TEXT    NOT NULL DEFAULT '[]', -- JSON: gli articoli usati
  image_url  TEXT    NOT NULL DEFAULT '',   -- la più grande tra quelle degli articoli
  created_at INTEGER NOT NULL
);
CREATE INDEX edition_stories_edition ON edition_stories(edition_id);
CREATE INDEX edition_stories_config ON edition_stories(config_id);
CREATE INDEX edition_stories_article ON edition_stories(article_id);
