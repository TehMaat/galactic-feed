# Galactic Feed · istruzioni per Claude

<!-- standard:inizio · TehMaat/unified-docs v1.1.1 · non modificare qui: si cambia in TehMaat/unified-docs -->
## Standard comune

Queste regole valgono in tutti i repo di TehMaat e arrivano da `TehMaat/unified-docs`. Non si cambiano qui: per cambiarne una si apre una issue su `TehMaat/unified-docs`. Se in questo repo una regola non va bene, l'eccezione si scrive, con il motivo, nella parte locale di questo file (sezione «Eccezioni allo standard»). I file comuni sono elencati in `.github/standard/file.txt` e non si modificano qui; la CI lo controlla. I dettagli stanno in `.github/standard/`: aprili solo quando servono.

- **Lingua**: con il maintainer, nelle issue, nelle PR e nei commit si scrive in italiano. README e docs in due lingue: `README.md` e `docs/en/` in inglese, `README.it.md` e `docs/it/` in italiano. L'interfaccia è in italiano e in inglese, con i testi nei file di traduzione e mai scritti nel codice. Il CHANGELOG è solo in inglese. Dettagli in `lingue.md`.
- **Proposte → issue**: ogni proposta del maintainer (funzione, modifica, problema, idea) diventa una issue con le sezioni dei moduli in `.github/ISSUE_TEMPLATE/` e l'etichetta `da-approvare`. Prima si cerca una issue aperta sullo stesso tema. Dai il link e **fermati**: si scrive codice solo dopo l'okay (etichetta `approvata` o un commento), oppure subito se la proposta dice esplicitamente «vai». Le idee nate durante il lavoro diventano issue nuove. Dettagli in `processo.md`.
- **PR**: un branch per issue. La PR segue `.github/pull_request_template.md`, scrive `Closes #N` e la versione. Codice, test, docs nelle due lingue, screenshot e CHANGELOG cambiano nella stessa PR.
- **Versione**: sta in `VERSION`. Ogni PR che cambia l'app la alza con `python3 .github/standard/bump.py patch|minor` (patch per sole correzioni, minor per novità o cambi di comportamento, major solo se lo chiede il maintainer). Le PR di sole docs, test, CI o Dependabot non la cambiano. Al merge la CI crea tag e release. Dettagli in `versioni.md`.
- **CHANGELOG**: `CHANGELOG.md` nella radice, in inglese, per chi usa l'app. Le voci vanno in `## [Unreleased]`, sotto `### New`, `### Fixed` e `### Upgrade notes`, con il numero della issue o della PR.
- **Commit**: una riga breve in italiano; il corpo solo se serve spiegare un perché.
- **Dati inventati**: negli esempi, nei test, nelle docs e negli screenshot mai nomi, indirizzi, email, host, chiavi o titoli veri. Domini `example.org`, IP `192.0.2.x`, `198.51.100.x`, `203.0.113.x`. Dettagli in `dati.md`.
- **README e docs**: in cima al README ci sono il banner, i badge (con Full Vibe Coded) e l'avviso Full Vibe Coded, seguiti da sezioni fisse; le pagine sono uguali in `docs/en/` e `docs/it/`; le immagini stanno in `docs/img/`. Dettagli in `readme.md`.
- **Branch**: si cancellano da soli dopo il merge e, se abbandonati, dopo 30 giorni. Mai quelli con una PR aperta o un commit negli ultimi 7 giorni; mai quelli `keep/…`.
- **Altri repo**: le loro issue si citano come `TehMaat/<repo>#N`.
<!-- standard:fine -->

## Questo progetto

Galactic Feed è un lettore di notizie self-hosted: backend Python in `backend/`, PWA in `frontend/`, app Android (Capacitor) in `app-android/`, un solo container Docker.

- **Versione**: si alza con `python3 scripts/release.py bump minor|patch` (vedi le eccezioni). Con una versione minore si aggiornano i numeri della serie consigliata (`0.19`, «da 0.18 a 0.19»…) nei due README e in `installation.md`, `upgrade-and-backup.md` e `development.md` di `docs/en/` e `docs/it/`, e «Upgrade notes» dice che il `docker-compose.yml` usa la serie nuova. Controlli: `python3 scripts/release.py check` e `python3 scripts/docs.py check`. Il job «versione» del workflow Test fallisce se una PR che cambia l'app (`backend/app`, `frontend/src`, `frontend/public`, `frontend/index.html`, `Dockerfile`, dipendenze) non alza la versione.
- **Docs** in inglese e in italiano (indici `docs/en/README.md` e `docs/it/README.md`, stessi nomi di file), controllate da `python3 scripts/docs.py check` nel job «documenti»:
  - ogni variabile letta in `backend/app` sta nella tabella di `configuration.md`, in tutte e due le lingue, con predefinito, uso ed esempio;
  - diagrammi in Mermaid in `docs/diagrams/<nome>.<lingua>.mmd`, rigenerati con `python3 scripts/docs.py diagrammi` (con un Chromium già installato `PUPPETEER_EXECUTABLE_PATH`) in `docs/img/diagrams/<nome>.<lingua>-light.svg` e `-dark.svg`; nelle pagine con `<picture>`. Se non riesci, il workflow «Diagrammi» li disegna sulla PR;
  - screenshot: `cd frontend && npm run build && npm run screenshots` (in `docs/img/screenshot/it/` e `en/`, con dati demo nelle due lingue); una schermata nuova è uno `shot()` in `frontend/screenshots/screenshots.spec.js`. Dopo il merge il workflow «Screenshot» li rifà e apre una PR se cambiano;
  - `how-its-made.md` si aggiorna quando cambia il modo di lavorare;
  - banner e anteprima del link: dati in `.github/progetto.json`, `node .github/standard/immagini.mjs`.
- **Traduzioni** (#116): nell'interfaccia ogni testo visibile passa da `t("testo italiano")`, `tn(n, "singolare", "plurale")` o, nelle costanti, `tk("testo")` (in `frontend/src/lib/i18n.svelte.js`); la traduzione inglese va in `frontend/src/lib/i18n/en.js`. Date e numeri con `locale()`. Nel server i messaggi per l'app si segnano con `tk("…")` (segnaposto, non f-string) e la traduzione va in `backend/app/i18n/en.py`; il log resta in italiano. I test `frontend/tests/i18n.test.js` e `backend/tests/test_i18n.py` falliscono se manca una traduzione.
- **Rilascio**: al merge su `main` il workflow «Immagine Docker» pubblica le immagini `X.Y.Z`, `X.Y` e `latest`, il tag e la release.

## Eccezioni allo standard

- **Bump con `scripts/release.py`** invece di `bump.py`: aggiorna anche `backend/pyproject.toml`, l'app Android e la serie del `docker-compose.yml` d'esempio. `bump.py controlla` resta valido.
- **Lingua di riferimento dell'interfaccia: l'italiano.** Il testo italiano fa da chiave delle traduzioni, quindi se una traduzione mancasse si vedrebbe l'italiano, non l'inglese. Il test delle traduzioni impedisce che succeda.
- **`docs/storia/`** (l'analisi iniziale) resta in italiano: è un documento d'archivio.
- **CHANGELOG**: le voci fino alla 0.19.0 restano in italiano; dalla versione successiva si scrivono in inglese.
