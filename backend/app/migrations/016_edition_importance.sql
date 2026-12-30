-- Edizioni con le notizie più importanti (#91). sort: come si scelgono le notizie, «important»
-- (quante fonti ne parlano, per te, per quanto tempo) o «recent» (prima quelle per te, poi le ultime).
ALTER TABLE edition_configs ADD COLUMN sort TEXT NOT NULL DEFAULT 'important' CHECK (sort IN ('important', 'recent'));
-- Quante fonti dell'utente ne parlavano quando l'uscita è stata composta («su 5 fonti»).
ALTER TABLE edition_items ADD COLUMN sources INTEGER NOT NULL DEFAULT 1;
