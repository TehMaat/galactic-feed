# Galactic Feed · architettura

[English](../en/architecture.md)

Descrive come è fatto il codice. La proposta di partenza è stata approvata il 31/10/2026; i requisiti iniziali sono in [storia/ANALISI.md](../storia/ANALISI.md). Come avviare, provare e pubblicare è in [Sviluppo](development.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/architecture.it-dark.svg">
  <img alt="Dispositivi, reverse proxy, container di Galactic Feed con API e PWA, scheduler, fetcher, filtri, Edizioni, Web Push e SQLite, e i servizi su Internet" src="../img/diagrams/architecture.it-light.svg">
</picture>

## Struttura del repository

| Percorso | Cosa contiene |
|---|---|
| `backend/app/main.py` | Avvio: API, PWA, scheduler |
| `backend/app/healthcheck.py` | Controllo di salute usato dal container (`python -m app.healthcheck`) |
| `backend/app/config.py` | Variabili d'ambiente (`PUBLIC_URL`, `TZ`, …) e versione (dal file `VERSION`) |
| `backend/app/instance.py` | Impostazioni dell'istanza scelte dall'amministratore (GUI → variabile d'ambiente → predefinito) |
| `backend/app/secretbox.py` | Segreti cifrati nel database (chiave dell'AI, client secret OIDC) con `data/secret.key` |
| `backend/app/oidc.py` | Accesso con un provider OpenID Connect: configurazione, discovery, verifica dei token |
| `backend/app/emergency.py` | Accesso d'emergenza: riaccende il login con password (`python -m app.emergency`) |
| `backend/app/db.py`, `migrations/` | SQLite, schema versionato con file `.sql` numerati |
| `backend/app/security.py` | Password argon2, sessioni, protezione CSRF |
| `backend/app/api/` | Un file per area: auth, admin, folders, sources, opml, articles, interests, images… |
| `backend/app/feeds/` | discovery, fetcher, parser, youtube, extract (testo completo), icons, geo (nazione e lingua), sanitize, scheduler |
| `backend/app/reading/` | matching (interessi e silenziati), presets (gruppi pronti), tagging (tag proposti), dedupe (doppioni), query, edition e schedule (Edizioni) |
| `backend/app/ai/` | Configurazione, fornitori (Ollama/OpenAI, Anthropic), filtro AI, riassunti |
| `backend/app/push/` | Web Push (VAPID, cifratura), segnali a Firebase per l'app Android e regole delle notifiche |
| `backend/app/i18n/` | Lingua dei testi del server (errori, notifiche, nomi predefiniti): `tk()`, `t()`, `tr()` ed `en.py` con le traduzioni inglesi |
| `backend/app/hooks.py` | Agganci tra le parti: nuovi articoli, Edizione pronta |
| `backend/tests/` | pytest, con feed e siti finti: nessuna chiamata a Internet |
| `frontend/src/styles/` | `base.css` e `app.css` presi dal mockup |
| `frontend/src/lib/` | Client API, stato, copertine generative, coda offline; `i18n.svelte.js` e `i18n/en.js` per le traduzioni |
| `frontend/src/views/` | Oggi, Fonti, Interessi, Salvati, Impostazioni, Amministrazione, Accesso, Primo avvio, Invito |
| `frontend/src/components/` | Card, Row, Reader, Sheet, Page (pagine con indice), Confirm (conferme dell'app), TabBar, Chips, Toast |
| `frontend/src/sw.js` | Service worker |
| `frontend/public/icons/` | Icone dell'app, generate; `apple-touch-icon.png` (una sola) per iOS |
| `docs/img/logo.svg`, `frontend/scripts/icons.mjs` | Il logo e lo script che ne ricava le icone di web, PWA e app Android (`npm run icons`) con il Chromium di Playwright |
| `frontend/tests/`, `frontend/e2e/` | vitest (logica) e Playwright (prova nel browser con il server vero) |
| `frontend/screenshots/` | Screenshot della documentazione con dati inventati (vedi [Sviluppo](development.md#screenshot)) |
| `Dockerfile` | Build in più fasi: PWA → dipendenze Python → immagine finale (utente non root, uid 1000) |
| `docker-compose.yml` | L'esempio per l'installazione |
| `VERSION` | Numero di versione (l'unico: lo legge il server, lo controllano test e workflow) |
| `CHANGELOG.md` | Novità di ogni versione, usate anche per le note delle release |
| `scripts/release.py` | Nuova versione (`bump`), controllo (`check`), note della release (`notes`) |
| `scripts/docs.py` | Diagrammi della documentazione e controlli delle docs |
| `.github/workflows/` | Test, immagine Docker e release, screenshot, diagrammi, app Android, standard comune (con la pulizia dei branch) |
| `docs/it/`, `docs/en/`, `README.md`, `README.it.md` | Documentazione in italiano e in inglese; `docs/diagrams/` e `docs/img/` diagrammi e immagini; `mockup/` prototipo della GUI |

Scelte:

- **Niente ORM**: SQL scritto a mano con il modulo `sqlite3` di Python. Con un solo database SQLite e la ricerca FTS5 è il modo più diretto, con meno pezzi da aggiornare.
- **Scheduler dentro il server**: un ciclo asincrono che ogni minuto guarda quali feed vanno controllati. Nessun altro container o processo.
- **La PWA compilata è servita dallo stesso server** sulla porta 8080.
- **Svelte 5 senza librerie di routing**: poche righe bastano per gestire gli indirizzi.
- **Orari nel database in secondi UTC**; l'API li restituisce in formato ISO 8601 e la PWA li mostra nel fuso del dispositivo.

## Vita di un articolo

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/article.it-dark.svg">
  <img alt="Lo scheduler sceglie le fonti, scarica il feed una volta, estrae il testo se serve, unisce i doppioni e per ogni utente applica interessi, parole silenziate e AI: per te, nel Notiziario o silenziato; poi notifica ed Edizione" src="../img/diagrams/article.it-light.svg">
</picture>

## Schema del database

I contenuti dei feed sono **condivisi**: un feed seguito da tre utenti si scarica una volta. Tutto ciò che è personale sta in tabelle **per utente**. Lo schema cresce con migrazioni numerate in `backend/app/migrations/`; la versione applicata è in `PRAGMA user_version`.

**Account**
- `users`: username (unico, senza distinzione tra maiuscole e minuscole), nome visualizzato, hash della password, amministratore (e se l'ha dato il gruppo del provider, `admin_via_group`), disattivato, preferenze (JSON: tema e varianti dello scuro e del chiaro, colore principale o personalizzato, font, dimensione del testo, preset del Notiziario, preset all'apertura e ultimo filtro usato, unione dei doppioni, Edizione e orari, metodo e descrizione per l'AI, riassunti, cartelle importanti per le notifiche), avatar (foto piccola o colore delle iniziali), creato il, ultimo accesso
- `sessions`: hash del token, utente, creata il, ultimo uso, scadenza, dispositivo
- `user_identities`: account del provider OIDC collegati a un utente (issuer, subject, email, nome utente)
- `oidc_states`: accessi in corso verso il provider (hash dello state, verificatore PKCE, nonce; 10 minuti, una volta sola)
- `oidc_app_codes`: i codici con cui l'app Android apre la sessione dopo l'accesso nel browser del telefono (2 minuti, una volta sola)
- `invites`: hash del token, tipo (`invite` o `reset`), nota, creato da, utente destinatario (solo reset), scadenza, usato da, usato il

**Fonti**
- `feeds` (condivisa): url (unico), sito, titolo, tipo (rss / youtube), etag, last_modified, intervallo, prossimo controllo, ultimo controllo, ultimo successo, ultimo codice HTTP, messaggio d'errore, errori consecutivi, icona trovata in automatico e quando è stata cercata
- `folders` (per utente): nome, colore, posizione
- `subscriptions` (per utente): utente, feed, cartella, nome personalizzato, intervallo scelto, aggiunta il, icona scelta (`auto`, `custom` con l'indirizzo dell'immagine, `none` per le iniziali)

**Articoli**
- `articles` (condivisa): feed, guid, url, url normalizzato, titolo, autore, estratto, contenuto del feed, testo completo estratto, stato dell'estrazione, immagine, durata del video, pubblicato il, scaricato il, cluster dei doppioni
- `articles_fts`: indice full-text su titolo, autore, estratto e testo, insensibile agli accenti
- `user_articles` (per utente): letto il, salvato il. Nessuna riga vuol dire non letto
- `reading_log` (per utente): gli articoli aperti, uno per articolo, con la fonte: servono alle statistiche del Profilo

**Interessi**
- `interests` (per utente): parola chiave, priorità (alta / media / spento)
- `muted_words` (per utente): parola
- `preset_groups` (condivisa): gruppi di parole pronti, forniti con l'app (`builtin`, si nascondono soltanto) o aggiunti dall'amministratore
- `word_groups` e `word_group_words` (per utente): gruppi di parole propri o copiati da un gruppo pronto, spenti, accesi come interesse (con priorità) o come silenziatore
- `tags` (per utente): nome, colore, posizione, tra gli interessi dei Filtri del Notiziario sì/no
- `source_tags` (per utente, tramite la fonte): tag della fonte con `origin` = `auto` (proposto), `user` (scelto) o `rejected` (proposto e tolto: non torna)
- `user_matches` (per utente): esito delle regole su ogni articolo (interesse o tema dell'AI e priorità, oppure silenziato; `source` dice se viene dalle parole o dall'AI; `group_id` il gruppo di parole che ha trovato l'articolo). Calcolato all'arrivo degli articoli, quando l'utente cambia le regole e quando l'AI valuta nuovi articoli, così filtri e contatori sono semplici query

**Seconda versione**
- `edition_configs` (per utente): le Edizioni, con nome, attiva sì/no, regole (tag, cartelle, nazioni, gruppi di parole), pianificazione (giornaliera, settimanale, mensile), numero massimo di notizie, periodo coperto, quali scegliere prima (`sort`), notifica
- `editions` ed `edition_items` (per utente): le uscite, con l'Edizione (`config_id`) e il numero dentro di lei, orario, notizie (con quante fonti ne parlavano) e sezioni, quando è stata aperta la prima volta (si tengono le ultime 60 di ogni Edizione)
- `app_settings`: configurazione dell'AI (fornitore, indirizzo, modello, chiave, tetto giornaliero, ultimo errore)
- `ai_usage`: richieste e token al giorno
- `ai_matches` (per utente): esito dell'AI per articolo, anche «non pertinente», così ogni articolo si valuta una volta sola
- `article_summaries` (condivisa): riassunto in tre punti, uno per lingua
- `ai_suggestion_cache` (condivisa): fonti consigliate dall'AI già controllate, per 24 ore; `dismissed_suggestions` (per utente): quelle segnate «Non mi interessa»
- `edition_stories` (per Edizione): i pezzi del giornale scritti dall'AI; senza uscita quelli scritti in anticipo
- `push_subscriptions` (per dispositivo) e `push_sent` (notizie già notificate)
- `app_devices` (i telefoni con l'app Android e le notifiche accese, con l'hash del token) e `app_queue` (le notifiche che non hanno ancora ritirato, al massimo un giorno)

Regole:

- **Interessi e silenziati**: confronto per parole intere su titolo, estratto e categorie, senza badare a maiuscole e accenti. Per l'italiano si riconoscono singolare e plurale cambiando l'ultima vocale («razzo» ↔ «razzi», «amica» ↔ «amiche»). "Per te" = articoli che toccano un interesse alto o medio; se ne toccano più d'uno vale quello con priorità più alta.
- **Doppioni**: all'arrivo, un articolo con lo stesso link normalizzato, oppure con un titolo quasi uguale (almeno 4 parole significative e il 75% in comune) in un altro feed nei 3 giorni intorno, entra nello stesso cluster. Prima si applicano i filtri, poi per ogni notizia si mostra l'articolo pubblicato per primo, con "anche su: …". Segnare come letto vale per tutta la notizia. Si può spegnere.
- **Visibilità**: un utente vede gli articoli dei feed che segue e quelli che ha salvato, anche se ha smesso di seguire la fonte.
- **Ricerca**: FTS5 su titolo, autore e testo (anche quello estratto), più il nome della fonte. Ogni parola deve comparire, anche come inizio di parola.
- **Testate da aggiungere** (#93): `GET sources/search?q=` unisce i feed già presenti sul server (non dice mai chi li segue) e il catalogo in `backend/app/feeds/catalog.json`, una testata per sito, senza i feed dell'utente e senza i feed privati (`feeds/private.py`: chiavi nell'indirizzo, utente e password, o un accesso).
- **Pulizia**: gli articoli più vecchi del periodo scelto nel pannello (90 giorni, oppure `RETENTION_DAYS`) vengono cancellati, tranne quelli salvati da qualcuno.

## Endpoint API

Tutti sotto `/api`; salvo `auth`, `invites` e `health` richiedono l'accesso. Gli errori hanno sempre la forma `{"detail": "messaggio"}`, nella lingua della richiesta (intestazione `X-Lang` o cookie `gf_lang`; altrimenti in italiano).

| Area | Endpoint |
|---|---|
| Accesso | `GET auth/state` · `POST auth/setup` · `POST auth/login` · `POST auth/logout` · `GET auth/oidc/start` · `GET auth/oidc/callback` · `POST auth/oidc/app` · `GET`/`DELETE me/identities[/{id}]` · `GET`/`PUT admin/oidc` · `POST admin/oidc/test` |
| Inviti | `GET invites/{token}` · `POST invites/{token}/accept` (anche per il reset della password) |
| Profilo | `GET`/`PATCH me` · `POST me/password` · `GET me/sessions` · `DELETE me/sessions/{id}` · `PUT`/`DELETE me/avatar` · `GET avatars/{id}` · `PUT`/`DELETE me/font` · `GET me/font/file` · `GET me/stats?period=settimana` (o `mese`, `anno`, `sempre`) |
| Admin | `GET admin/users` · `PATCH`/`DELETE admin/users/{id}` · `POST admin/users/{id}/reset` · `GET`/`POST admin/invites` · `DELETE admin/invites/{id}` · `GET admin/status` · `GET`/`PATCH admin/settings` (impostazioni dell'istanza) · `GET`/`PUT admin/defaults` (preferenze dei nuovi utenti) |
| Cartelle | `GET`/`POST folders` · `PATCH`/`DELETE folders/{id}` |
| Fonti | `POST sources/discover` · `GET sources/search` · `GET`/`POST sources` · `PATCH`/`DELETE sources/{id}` · `POST sources/{id}/refresh` · `POST sources/refresh` · `PUT sources/{id}/icon` · `POST sources/{id}/icon/refresh` |
| OPML | `POST opml/import` · `GET opml/export` |
| Articoli | `GET articles` (filtri `tutti`, `perte`, `nonletti`, `video`, `salvati`, cartella, fonte, ricerca, chiavi incluse `inc` ed escluse `exc`, `unread`, giorno `day`, cursore) · `GET articles/calendar?month=` o `?year=` (giorni o mesi con notizie salvate, nel fuso dell'utente) · `GET articles/calendar/years` · `GET articles/counts` · `POST articles/tally` (notizie e da leggere per più filtri) · `GET articles/{id}` · `PUT`/`DELETE articles/{id}/read` · `PUT`/`DELETE articles/{id}/saved` · `POST articles/mark-read` · `POST articles/sync` |
| Interessi | `GET interests` (con gruppi e gruppi pronti) · `POST`/`PATCH`/`DELETE interests/keywords[/{id}]` · `POST`/`DELETE interests/muted[/{id}]` · `GET interests/preview` · `POST groups` · `PATCH`/`DELETE groups/{id}` |
| Tag | `GET`/`POST tags` · `PATCH`/`DELETE tags/{id}` · `PUT tags/order` · `POST tags/{id}/merge` · `PUT sources/{id}/tags` · `POST sources/{id}/tags/suggest` |
| Edizioni | `GET`/`POST edition-configs` · `PATCH`/`DELETE edition-configs/{id}` · `POST edition-configs/{id}/duplicate` · `PUT edition-configs/order` · `POST edition-configs/preview` · `GET editions/latest[?config=]` · `GET editions/today` (le Edizioni di Oggi) · `GET`/`DELETE editions/{id}` · `POST editions` (componi adesso) |
| Admin (2) | `GET`/`POST admin/presets` · `PATCH`/`DELETE admin/presets/{id}` (gruppi pronti) · `GET admin/feeds` · `PATCH admin/feeds/{id}` (nazione dei feed) |
| AI | `GET ai/status` · `GET`/`PUT admin/ai` · `POST admin/ai/test` · `POST articles/{id}/summary` · `POST suggestions` · `GET suggestions/{id}` · `POST suggestions/dismiss` |
| Notifiche | `GET push/key` · `GET`/`POST`/`DELETE push/subscriptions` · `POST push/test` · `POST push/app` · `GET`/`DELETE push/app/{id}` · `POST push/app/check` (il telefono, con il suo token) · `GET`/`PUT admin/fcm` · `POST admin/fcm/test` |
| Immagini | `GET img?u=…&s=…` (proxy firmato) |
| Sistema | `GET health` |

Fuori da `/api`: la PWA, `/manifest.webmanifest`, `/sw.js`, `/icons/*`. Devono restare raggiungibili anche dietro un login del reverse proxy.

## Altre scelte

- **Primo avvio protetto**: per creare l'amministratore serve un codice di 10 caratteri scritto nel log del server (`docker compose logs galactic-feed`). Il codice cambia a ogni riavvio e dopo troppi tentativi sbagliati.
- **Inviti**: link valido 48 ore, utilizzabile una volta. Lo stesso meccanismo reimposta la password di un utente.
- **Sessioni**: cookie `gf_session` HttpOnly, SameSite=Lax, Secure dietro HTTPS. Con «Ricordami» il cookie dura 90 giorni (`REMEMBER_DAYS`); senza, è un cookie di sessione che sparisce chiudendo il browser e il server chiude la sessione dopo 12 ore senza utilizzo (`SESSION_HOURS`). Entrambe le durate si rinnovano con l'uso e l'amministratore le cambia dall'app (tabella `app_settings`, chiavi `instance.*`: valore da GUI → variabile d'ambiente → predefinito, vedi `backend/app/instance.py`). Le richieste che modificano dati sono accettate solo dalla stessa origine (header `Sec-Fetch-Site` / `Origin`). Limite ai tentativi di login.
- **Fetcher**: ETag e Last-Modified, timeout 20 s, al massimo 4 download in parallelo, user agent `GalacticFeed/<versione> (+PUBLIC_URL)`, rispetto di `Retry-After`, controlli diradati in caso di errore fino a uno al giorno, messaggi d'errore chiari in italiano. L'intervallo di un feed seguito da più persone è il più breve tra quelli scelti.
- **Testo completo**: se il feed dà solo un estratto, il server estrae il testo con trafilatura all'arrivo dell'articolo. L'HTML viene ripulito: niente script, pubblicità o link per commentare.
- **YouTube**: dal link del canale o da `@nome` il server ricava il feed pubblico.
- **Immagini**: passano da un proxy firmato del server, così il service worker le può tenere offline. Il tipo si riconosce dai primi byte del file (non dall'header del sito); si servono solo immagini raster, anche `.ico`, mai SVG.
- **Icone delle fonti**: lo scheduler cerca l'icona dei feed nuovi e la ricontrolla ogni 7 giorni (`feeds/icons.py`): `<link rel="icon">` e `apple-touch-icon` della pagina del sito (prima quelle da almeno 96 px), poi `/favicon.ico`, poi `og:image`; per YouTube l'avatar del canale. Ogni candidata viene scaricata per verificare che sia un'immagine. Nell'app passano dal proxy con `k=icon`, che il service worker tiene in una cache a parte (`gf-icons`, 60 giorni). Se manca o non si carica restano le iniziali colorate. L'utente può sostituirla o spegnerla per sé dalla scheda della fonte.
- **Aspetto**: tema con le sue varianti (`data-dark`: notte, grigio, nero; `data-light`: neutro, carta; contrasti verificati da `frontend/tests/look.test.js`), colore principale (otto colori con contrasto AA verificato da `frontend/tests/look.test.js`, oppure `AccentColor` del sistema, di cui si tiene la tinta con croma e luminosità OKLCH limitate perché resti AA; Chromium dà sempre `#0075FF` e le Impostazioni lo dicono) e font sono attributi `data-*` su `<html>` letti da `styles/base.css`. Si applicano prima di disegnare la pagina con la copia in `localStorage`. I font a scelta (pacchetti `@fontsource`, licenza OFL) sono inclusi nell'app; il service worker tiene per l'offline i caratteri latini.
- **Lettore**: se l'articolo ha un'immagine principale, la prima immagine del testo si toglie quando viene prima di qualunque parola (è quasi sempre la stessa foto in un altro formato).
- **Offline**: l'interfaccia è sempre in cache; restano disponibili tutti i salvati e gli ultimi 300 articoli letti. Le azioni fatte senza rete partono al ritorno della connessione.
  - Il service worker (`src/sw.js`) tiene la copia di ogni articolo aperto (`gf-articles`) e le sue immagini (`gf-img-offline`), più l'ultima risposta di account, fonti, contatori ed elenchi (`gf-api`, `gf-lists`): prima la rete, senza rete la copia.
  - Un indice in IndexedDB dice quali articoli sono salvati e quando sono stati letti: oltre i 300 letti si tolgono i più vecchi, con le loro immagini. I salvati fatti su un altro dispositivo vengono scaricati da soli all'apertura dell'app.
  - Letto e salvato fatti senza rete vanno in una coda in IndexedDB, inviata a `POST articles/sync` quando torna la rete, quando si riapre l'app e ogni minuto. Non si usa la sincronizzazione in background dei service worker, che su iPhone non c'è.
  - All'uscita, o se entra un altro account, le copie e la coda si cancellano dal dispositivo.
- **Edizioni** (`reading/edition.py`, `reading/schedule.py`): ogni utente ne può avere più d'una. A ogni uscita (nel fuso dell'utente, o in quello dell'istanza) lo scheduler compone una selezione delle notizie pubblicate dall'uscita precedente della stessa Edizione, con un limite che dipende dalla pianificazione (2, 8 o 32 giorni). Senza regole entrano quelle «per te» e quelle riportate da più fonti, raggruppate per cartella, e se sono meno di 3 le ultime di ogni fonte; con le regole entrano quelle che le rispettano (E tra tipi diversi, O dentro lo stesso tipo). Con «Le più importanti» decide `score()`: `3·log2(1 + fonti) + 2 (alta) o 1 (media) + 1 (ripresa per oltre 12 ore) − età`, dove le fonti sono quelle dell'utente nello stesso cluster dei doppioni e l'età toglie al massimo un punto su tutto il periodo; al massimo una notizia su cinque dalla stessa fonte, finché ce ne sono di altre. Con «Le più recenti» entrano prima quelle «per te», poi le ultime. Le date tengono conto dell'ora legale e dei mesi brevi (il 31 diventa l'ultimo giorno). Se il server era spento all'orario, l'uscita si compone appena riparte. L'Edizione delle versioni precedenti diventa «La mia Edizione» al primo uso.
- **Gruppi di parole** (`api/groups.py`, `reading/presets.py`): le parole dei gruppi accesi valgono come interessi o parole silenziate in `matching.py`; i gruppi pronti si aggiungono all'avvio solo se mancano, così le modifiche dell'amministratore restano.
- **Tag delle fonti** (`reading/tagging.py`): proposti all'aggiunta della fonte, o dallo scheduler per quelle importate con l'OPML, dai gruppi pronti che ricorrono nei titoli recenti e dalle categorie frequenti del feed.
- **Nazione e lingua** (`feeds/geo.py`): lingua dedotta dalle parole dei titoli, altrimenti quella dichiarata dal feed o dalla pagina del sito; nazione dal catalogo delle testate, dal dominio nazionale (tranne quelli usati come generici), dalla regione dichiarata dalla pagina del sito (`<html lang>`, `og:locale`, letta con l'icona in `feeds.site_language`) o dal feed (`feeds.feed_language`) se la lingua è quella dei titoli, infine dalla lingua se è parlata quasi solo in una nazione. Vale, in quest'ordine: la scelta dell'utente (`subscriptions.country`), la correzione dell'amministratore (`feeds.country_admin`), la proposta (`feeds.country`).
- **AI** (facoltativa): la configura l'amministratore, locale (Ollama o un server compatibile con OpenAI) o cloud (Anthropic con l'SDK ufficiale, oppure OpenAI), con un tetto di richieste al giorno. Ogni utente sceglie parole chiave, AI o entrambi e descrive i suoi interessi. Lo scheduler manda al modello gli articoli delle ultime 48 ore a lotti di 20, con risposta in JSON strutturato; dopo un errore si ferma 15 minuti. Con Claude si usa effort basso e, sui modelli che lo permettono, il ripiego lato server se il modello rifiuta una richiesta. I riassunti (tre punti) si scrivono alla prima apertura di un articolo lungo, nella lingua di chi lo apre, e valgono per tutti quelli che leggono in quella lingua; il tema del filtro AI è nella lingua dell'utente.
- **Notifiche**: Web Push standard. Chiavi VAPID create al primo avvio in `data/vapid.pem`; contenuto cifrato (RFC 8291), così i servizi push dei browser non lo leggono. Si accettano solo gli indirizzi dei servizi push di Google, Mozilla, Apple e Microsoft. Per ogni utente: le notizie «per te» nelle cartelle importanti, non lette e mai notificate, in una notifica sola, al massimo una ogni 10 minuti; più, a scelta, l'Edizione pronta. Il numero di non letti va sull'icona dell'app (Badging API).
- **Reti locali**: le fonti sulla rete di casa o su indirizzi privati sono vietate di default; l'amministratore le può consentire dal pannello (o con `BLOCK_PRIVATE_NETWORKS=false`). Il controllo vale per ogni richiesta, compresi i redirect, e il server si collega all'indirizzo controllato. I link dei feed devono essere `http` o `https`.
- **Accesso con OIDC** (`oidc.py`, `api/oidc.py`): configurazione in `app_settings` (`oidc.*`, client secret cifrato con `secretbox.py`). Flusso authorization code con PKCE S256, `state` legato al browser con un cookie e `nonce`. L'ID token si verifica con PyJWT sulle chiavi JWKS del provider (o con il client secret per HS256): firma, `iss`, `aud`, `azp`, `exp`, `iat`, `nonce`; mai `none`. L'utente si trova per identità collegata, poi per email verificata o nome utente (se permesso, e mai verso un amministratore: l'amministratore locale resta un account a parte), oppure si crea; i gruppi del provider possono dare i permessi di amministratore e togliere solo quelli dati da loro (`users.admin_via_group`; mai l'ultimo amministratore). L'OIDC affianca gli account locali, non li sostituisce. Il login con password si spegne solo con un amministratore collegato; `EMERGENCY_PASSWORD_LOGIN` e `python -m app.emergency` lo riaccendono.
- **Impostazioni e Amministrazione come pagine**: sono sezioni dell'app con indirizzo proprio (`/impostazioni`, `/amministrazione`, componente `Page.svelte`), larghe sul computer con l'indice a sinistra. Le conferme usano una finestra dell'app (`Confirm.svelte`, `ask()` in `store.svelte.js`), non `window.confirm`, che alcune app installate non mostrano.
- **Pannello di amministrazione** (`frontend/src/views/Admin.svelte`, API `admin/*`): tutte le impostazioni dell'istanza da GUI. `instance.py` le risolve in quest'ordine: valore salvato in `app_settings` (`instance.*`) → variabile d'ambiente → predefinito; ne tiene una copia in memoria che si rinnova a ogni salvataggio, così valgono subito. Le preferenze per i nuovi utenti (`instance.user_defaults`) si copiano nell'account quando viene creato. I segreti (chiave dell'AI; poi il client secret OIDC) sono cifrati con una chiave ricavata da `data/secret.key` (`secretbox.py`) e le API non li restituiscono mai.

## Variabili d'ambiente

L'elenco completo, con i predefiniti e quali valgono solo all'avvio, è in [Configurazione](configuration.md#variabili-dambiente). I test controllano che quella tabella e le variabili lette dal codice coincidano.
