-- Font caricato dall'utente (#98): il file sta in data/fonts/<utente>/, qui il nome da mostrare,
-- il formato e se è variabile. font_v cambia a ogni file nuovo, così il browser non tiene quello vecchio.
ALTER TABLE users ADD COLUMN font_name TEXT NOT NULL DEFAULT '';
ALTER TABLE users ADD COLUMN font_type TEXT NOT NULL DEFAULT '';
ALTER TABLE users ADD COLUMN font_variable INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN font_v INTEGER NOT NULL DEFAULT 0;
