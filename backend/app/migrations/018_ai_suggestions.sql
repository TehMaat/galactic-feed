-- Consigli di fonti con l'AI (#47).

-- Consigli già verificati, tenuti 24 ore: la stessa domanda non costa due volte. Non dicono chi l'ha fatta.
CREATE TABLE ai_suggestion_cache (
  key        TEXT PRIMARY KEY,
  results    TEXT NOT NULL,
  created_at INTEGER NOT NULL
);

-- «Non mi interessa»: per quell'utente quel feed non si propone più.
CREATE TABLE dismissed_suggestions (
  user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  url        TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (user_id, url)
) WITHOUT ROWID;
