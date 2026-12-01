-- Nazione delle fonti più affidabile (#137).
-- feed_language: la lingua dichiarata dal feed così com'è («en-US»), NULL finché il feed non viene
-- letto con questa versione. site_language: quella dichiarata dalla pagina del sito (<html lang>,
-- og:locale), letta insieme all'icona.
ALTER TABLE feeds ADD COLUMN feed_language TEXT;
ALTER TABLE feeds ADD COLUMN site_language TEXT;

-- Le pagine dei siti si rileggono presto (con le icone), così la nazione si ricalcola; le nazioni
-- scelte a mano stanno in altre colonne e non cambiano.
UPDATE feeds SET icon_checked_at = NULL;
