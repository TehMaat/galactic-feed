-- App Android (#99): i telefoni che controllano le notifiche da soli, e l'accesso OIDC nel browser del telefono.

-- Un telefono con le notifiche accese. Il token vale solo per chiedere le sue notifiche.
CREATE TABLE app_devices (
  id           INTEGER PRIMARY KEY,
  user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash   TEXT    NOT NULL UNIQUE,
  user_agent   TEXT    NOT NULL DEFAULT '',
  created_at   INTEGER NOT NULL,
  last_seen_at INTEGER NOT NULL
);
CREATE INDEX app_devices_user ON app_devices(user_id);

-- Le notifiche che il telefono non ha ancora ritirato. AUTOINCREMENT: un numero ritirato non torna mai.
CREATE TABLE app_queue (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  device_id  INTEGER NOT NULL REFERENCES app_devices(id) ON DELETE CASCADE,
  data       TEXT    NOT NULL,             -- la notifica, come per il service worker
  articles   TEXT    NOT NULL DEFAULT '',  -- le notizie di cui parla (JSON): il testo si rifà al ritiro
  created_at INTEGER NOT NULL
);
CREATE INDEX app_queue_device ON app_queue(device_id);

-- Accesso dal browser del telefono: la sfida dell'app, e il codice monouso con cui l'app apre la sessione.
ALTER TABLE oidc_states ADD COLUMN app_challenge TEXT NOT NULL DEFAULT '';
CREATE TABLE oidc_app_codes (
  code_hash  TEXT    PRIMARY KEY,
  challenge  TEXT    NOT NULL,
  user_id    INTEGER REFERENCES users(id) ON DELETE CASCADE,  -- chi entra; NULL quando si collega un account
  identity   TEXT    NOT NULL DEFAULT '',                     -- l'account del provider da collegare (JSON)
  remember   INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
) WITHOUT ROWID;
