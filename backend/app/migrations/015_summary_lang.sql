-- Riassunti nella lingua di chi legge (#146): uno per articolo e per lingua. Quelli già scritti
-- sono in italiano.
CREATE TABLE article_summaries_new (
  article_id INTEGER NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
  lang       TEXT    NOT NULL DEFAULT 'it',
  points     TEXT    NOT NULL,
  model      TEXT    NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL,
  PRIMARY KEY (article_id, lang)
) WITHOUT ROWID;
INSERT INTO article_summaries_new (article_id, lang, points, model, created_at)
  SELECT article_id, 'it', points, model, created_at FROM article_summaries;
DROP TABLE article_summaries;
ALTER TABLE article_summaries_new RENAME TO article_summaries;
