# Sviluppo

[English](../en/development.md)

Come avviare Galactic Feed dal sorgente, provarlo e pubblicare una versione. Com'è fatto il codice è in [Architettura](architecture.md); il modo di lavorare con l'AI in [Come è fatto](how-its-made.md).

- [Avvio in locale](#avvio-in-locale)
- [Test](#test)
- [Regole delle pull request](#regole-delle-pull-request)
- [Traduzioni](#traduzioni)
- [Versioni e rilascio](#versioni-e-rilascio)
- [Documentazione sempre aggiornata](#documentazione-sempre-aggiornata)
- [Screenshot](#screenshot)
- [Diagrammi](#diagrammi)
- [Pulizia dei branch](#pulizia-dei-branch)
- [Immagini Docker](#immagini-docker)

## Avvio in locale

Serve Python 3.12 e Node 22.

```bash
python3.12 -m venv .venv && . .venv/bin/activate && pip install -r backend/requirements-dev.txt
```

```bash
cd frontend && npm ci
```

Per lavorare sull'interfaccia avvia il server, poi Vite in un altro terminale. Vite manda le chiamate `/api` al server sulla porta 8080.

```bash
cd backend && DATA_DIR=../data python -m app
```

```bash
cd frontend && npm run dev
```

Il codice di primo avvio è nel log del server.

## Test

```bash
cd backend && python -m pytest
```

```bash
cd frontend && npm test
```

```bash
cd frontend && npm run build && npx playwright test
```

I test del server usano feed e siti finti, senza chiamate a Internet. Playwright avvia un sito di notizie finto e il server vero (vedi `frontend/e2e/server.mjs`).

Il workflow [Test](../../.github/workflows/test.yml) li esegue su ogni PR, insieme ai job «versione» e «documenti».

## Regole delle pull request

- **Ogni proposta diventa una issue**: quando chiedi a Claude una modifica, Claude apre prima una issue con un'analisi (o usa quella che c'è già) e si ferma finché non dai l'okay; la PR la chiude con `Closes #N`.
- **Ogni PR che cambia l'app è una versione nuova**: `backend/app`, `frontend/src`, `frontend/public`, `frontend/index.html`, `Dockerfile` o le dipendenze. Il job «versione» fallisce se la PR tocca questi file e non cambia `VERSION`. Le PR di soli test, documenti o workflow no.
- **La documentazione si aggiorna nella stessa PR**, in italiano e in inglese (vedi sotto).
- Il titolo o la descrizione della PR dicono la versione.
- Le istruzioni per Claude sono in [`CLAUDE.md`](../../CLAUDE.md): in cima le regole comuni a tutti i progetti, dallo [standard comune](https://github.com/TehMaat/unified-docs) copiato in `.github/standard/`, sotto quelle di Galactic Feed.

## Traduzioni

L'interfaccia è in italiano e in inglese (#116). Ogni testo visibile passa da una funzione di [`frontend/src/lib/i18n.svelte.js`](../../frontend/src/lib/i18n.svelte.js): `t("testo italiano")`, con i segnaposto `{nome}` (`t("{n} da leggere", { n })`), `tn(n, "1 notizia", "{n} notizie")` per singolare e plurale, e `tk("testo")` per segnare i testi delle costanti, che poi si traducono con `t()` quando si mostrano. Date e numeri usano `locale()`. Il testo italiano fa da chiave: la traduzione inglese sta in [`frontend/src/lib/i18n/en.js`](../../frontend/src/lib/i18n/en.js). Il test `frontend/tests/i18n.test.js` fallisce se un testo non ha la traduzione o se i segnaposto non coincidono.

Il server fa lo stesso, in [`backend/app/i18n/`](../../backend/app/i18n/): i messaggi nel codice restano in italiano e si segnano con `tk("Fonte non trovata.")` o `tk("Al massimo {n} orari.", n=MAX_TIMES)`; si traducono in un punto solo, con `tr()`, quando escono verso l'app (gli handler degli errori e i testi salvati nel database, come gli errori delle fonti). Le notifiche, che partono senza una richiesta, usano `t(testo, lang)` con la lingua dell'utente. La lingua di una richiesta arriva dall'app nell'intestazione `X-Lang`, oppure dal cookie `gf_lang` per le pagine aperte senza l'app. Le traduzioni inglesi stanno in `backend/app/i18n/en.py` e le controlla `backend/tests/test_i18n.py`. Il log resta in italiano.

## Versioni e rilascio

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/release.it-dark.svg">
  <img alt="Dalla issue alla PR; test, versione e documenti verdi; al merge immagini Docker, tag e release, screenshot nuovi e cancellazione del branch" src="../img/diagrams/release.it-light.svg">
</picture>

Il numero di versione sta solo nel file [`VERSION`](../../VERSION); lo script lo copia nei pacchetti e i test controllano che coincidano.

1. Nella PR scrivi le modifiche, in inglese, nella sezione `## [Unreleased]` di `CHANGELOG.md` (`### New`, `### Fixed`, `### Upgrade notes`), poi prepara la versione: la sezione prende il numero nuovo.

   ```bash
   python3 scripts/release.py bump minor   # novità: 0.8.0 → 0.9.0
   python3 scripts/release.py bump patch   # solo correzioni: 0.8.0 → 0.8.1
   ```

   Lo script aggiorna `VERSION`, i pacchetti e il `docker-compose.yml` d'esempio. Con una versione minore aggiorna anche i numeri della serie nelle docs (README, [Installazione](installation.md), [Aggiornare e backup](upgrade-and-backup.md)): il job «documenti» fallisce finché non coincidono.

2. Fai il merge della PR su `main`. Il workflow [Immagine Docker](../../.github/workflows/docker.yml) vede che il tag della versione (per esempio `v0.9.0`) non esiste ancora: pubblica le immagini `:0.9.0` e `:0.9`, poi crea il tag e la release con le note del `CHANGELOG.md`. Nessun tag a mano.

Una versione come `0.7.0-rc.1` diventa una versione di prova: solo `:0.7.0-rc.1`, segnata come pre-release.

```bash
python3 scripts/release.py check
```

controlla che `VERSION`, pacchetti e CHANGELOG coincidano.

## Documentazione sempre aggiornata

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/docs-check.it-dark.svg">
  <img alt="Una PR che cambia l'app aggiorna le docs per le regole di CLAUDE.md; il job documenti controlla variabili, link, diagrammi, dati inventati e serie consigliata; al merge, se cambia l'interfaccia, il workflow degli screenshot apre una PR" src="../img/diagrams/docs-check.it-light.svg">
</picture>

Ogni PR che cambia comportamento, schermate, variabili o installazione aggiorna, nella stessa PR, i due README e le pagine di `docs/it/` e `docs/en/`, che hanno gli stessi nomi. Il job «documenti» del workflow Test esegue

```bash
python3 scripts/docs.py check
```

e fallisce se:

- una variabile d'ambiente letta dal server non è nella tabella di [Configurazione](configuration.md#variabili-dambiente), in italiano e in inglese, o la tabella ne ha una che il server non legge più;
- un link interno (file, immagine, ancora) nei README, in `CLAUDE.md`, nel CHANGELOG o in `docs/` non porta da nessuna parte;
- un diagramma è cambiato senza rigenerare le sue immagini, o un'immagine non ha più il suo sorgente;
- compaiono dati che sembrano veri: indirizzi IP fuori da quelli di documentazione (`192.0.2.x`, `198.51.100.x`, `203.0.113.x`; ammessi anche `127.0.0.1` e le reti di Docker `172.16.0.0/12`), email non `@example.org`, host di una rete di casa (`.lan`, `.local`, `.home`…);
- manca il badge «Full Vibe Coded» in uno dei due README o dei due indici delle docs;
- la serie consigliata scritta nelle docs (`galactic-feed:0.37`, «`0.37` (consigliata)») non è quella di `VERSION`.

Il controllo dello standard comune (`python3 .github/standard/lingue.py`, nel workflow Standard) verifica anche che README e docs ci siano in tutte e due le lingue.

Negli esempi si usano sempre dati inventati: domini `example.org`, persone e testate di fantasia, chiavi palesemente false.

## Screenshot

Gli screenshot in [`docs/img/screenshot/it/`](../img/screenshot/it/) e [`docs/img/screenshot/en/`](../img/screenshot/en/) li scatta Playwright su un'istanza preparata apposta, con dati inventati: l'amministratrice «Livia Ferraris», l'utente «Teo Marchetti», cinque testate che non esistono («Cronache di Orione», «Il Gazzettino Stellare», «Officina Byte», «Rete & Circuiti», «Pedale Lento») servite da un sito finto locale, interessi e un'Edizione «Il Mattino»; in inglese testate e dati sono in inglese («Orion Chronicles», «The Morning»…). Telefono e computer, tema chiaro e scuro, in WebP senza metadati, una lingua per volta: `npm run screenshots` le fa tutte e due (`SHOT_LANG=en` solo l'inglese).

```bash
cd frontend && npm run build && npm run screenshots
```

Lo script è in `frontend/screenshots/`; per una schermata nuova aggiungi uno `shot(page, "nome")` e usala nelle docs. Il workflow [Screenshot](../../.github/workflows/screenshot.yml) li rifà da solo dopo ogni merge su `main` che cambia l'interfaccia e, se sono cambiati, apre (o aggiorna) la PR «Screenshot aggiornati»; si può lanciare anche a mano. Perché possa aprire la PR, in **Settings → Actions → General** del repository va acceso «Allow GitHub Actions to create and approve pull requests». Le PR aperte dal workflow non fanno partire i test da sole: per farli girare chiudi e riapri la PR, o aggiungi un commit.

## Diagrammi

I diagrammi si scrivono in [Mermaid](https://mermaid.js.org/) in [`docs/diagrams/`](../diagrams/), un file per lingua (`<nome>.it.mmd` e `<nome>.en.mmd`), e diventano due SVG per lingua in [`docs/img/diagrams/`](../img/diagrams/): `<nome>.<lingua>-light.svg` e `<nome>.<lingua>-dark.svg`, con i colori dell'app. Niente schemi in ASCII: nelle docs si usano le immagini.

```bash
python3 scripts/docs.py diagrammi
```

Serve Node (lo script usa `@mermaid-js/mermaid-cli` con `npx`). Se c'è già un Chromium, indicalo con `PUPPETEER_EXECUTABLE_PATH`. Ogni SVG porta l'impronta del suo sorgente: il job «documenti» si accorge se il sorgente è cambiato e le immagini no. Il workflow [Diagrammi](../../.github/workflows/diagrammi.yml) li rigenera anche da solo, sulle PR che cambiano un `.mmd`, e aggiunge il commit al branch della PR.

Nelle pagine si mostrano così, e GitHub sceglie quello del tema di chi legge:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/nome.it-dark.svg">
  <img alt="Cosa mostra il diagramma, in una frase" src="../img/diagrams/nome.it-light.svg">
</picture>
```

## Pulizia dei branch

Il workflow [Standard](../../.github/workflows/standard.yml), comune a tutti i progetti, cancella i branch che non servono più.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/branch-cleanup.it-dark.svg">
  <img alt="Un branch resta se è il ramo principale, protetto, keep/*, se ha una PR aperta o un commit negli ultimi 7 giorni; si cancella se la sua PR è mergiata o è già tutto in main, se la PR è chiusa senza merge da 14 giorni, o se è un branch da lavoro senza PR fermo da 30 giorni" src="../img/diagrams/branch-cleanup.it-light.svg">
</picture>

| Caso | Cosa succede |
|---|---|
| PR **mergiata** | Il branch si cancella subito, al merge (se dopo il merge non ha commit nuovi) |
| Tutto il branch è **già in `main`** | Si cancella al giro settimanale |
| PR **chiusa senza merge** | Si cancella dopo **14 giorni** dalla chiusura |
| Nessuna PR, ultimo commit più vecchio di **30 giorni** | Si cancella, solo per i branch da lavoro: `claude/`, `feature/`, `fix/`, `docs/`, `chore/`, `standard/` |
| Ultimo commit negli ultimi **7 giorni** | **Mai** toccato: può esserci qualcuno al lavoro |
| PR **aperta**, anche in bozza | **Mai** toccato |
| `main`, branch protetti, prefisso `keep/` | **Mai** toccati |

Il giro completo parte ogni lunedì notte. Lanciato a mano da **Actions → Standard → Run workflow** parte in **prova**: il riepilogo del job elenca cosa cancellerebbe e perché, senza cancellare; togli la spunta «prova» per farlo davvero. Le regole stanno nello standard comune ([`.github/standard/README.md`](../../.github/standard/README.md)) e si cambiano lì, per tutti i progetti. Per tenere un branch per sempre, chiamalo `keep/…`.

Lo stesso workflow controlla che i file comuni non siano stati cambiati qui, tiene allineate le etichette delle issue e apre una PR quando esce una versione nuova dello standard. Dependabot apre una PR al mese per aggiornare le dipendenze ([`.github/dependabot.yml`](../../.github/dependabot.yml)).

## App Android

Il guscio Android (#99) sta in [`app-android/`](../../app-android/): un progetto [Capacitor](https://capacitorjs.com/) che non contiene l'interfaccia. Al primo avvio mostra `app-android/www/index.html` per scegliere il server, poi carica l'interfaccia da lì, così l'app si aggiorna con l'immagine Docker. La parte nativa è in `app-android/android/app/src/main/java/`: `MainActivity` costruisce la configurazione con il server salvato, e i plugin danno alla pagina quello che il browser non ha:

| Plugin | Cosa fa |
|---|---|
| `GalacticServer` | Legge, salva e toglie l'indirizzo del server |
| `GalacticColors` | Il colore di Material You |
| `GalacticPush` | Notifiche: permesso, controllo ogni 15 minuti con il `JobScheduler` di Android (`PushJob`, `PushCheck`), canali, segnali di Firebase (`Fcm`, `WakeService`) |
| `GalacticLogin` | Accesso con il provider nel browser del telefono, e il ritorno con `galacticfeed://login` |

Il frontend sa di essere nell'app da `window.Capacitor` ([`frontend/src/lib/native.js`](../../frontend/src/lib/native.js)): fuori dall'app non cambia niente.

Il workflow [App Android](../../.github/workflows/android.yml) costruisce l'APK a ogni PR che tocca `app-android/` o `VERSION` e lo allega come artifact. A ogni release lo costruisce di nuovo, firmato, e lo allega alla release; senza la chiave nei secret la release esce senza APK. In locale servono Node, JDK 21 e l'Android SDK:

```bash
cd app-android && npm ci && npx cap sync android
```

```bash
cd app-android/android && ./gradlew assembleDebug
```

### Firma dell'APK

Android aggiorna un'app solo se il nuovo APK ha la stessa firma. Senza secret il workflow usa la **chiave di debug fissa** `app-android/android/app/debug.keystore`, nel repository: gli APK di prova si installano uno sopra l'altro. È pubblica, quindi chiunque può firmare un APK che si installa sopra: va bene solo per provare sul proprio telefono. Nelle release non ci va mai. Per distribuire l'app serve una chiave vera nei secret del repository (**Settings → Secrets and variables → Actions**): con quella il workflow costruisce l'APK release. Passando dalla chiave di debug a quella vera l'app va tolta e reinstallata una volta.

La chiave si crea una volta sola, sul proprio computer, e va tenuta al sicuro: se si perde, chi ha l'app deve toglierla e reinstallarla.

```bash
keytool -genkeypair -v -keystore galactic-feed.jks -alias galactic-feed -keyalg RSA -keysize 4096 -validity 10000 -storetype PKCS12
```

```bash
base64 -w0 galactic-feed.jks
```

| Secret | Valore |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | Il file `.jks` in base64 (il comando qui sopra) |
| `ANDROID_KEYSTORE_PASSWORD` | La password scelta con `keytool` |
| `ANDROID_KEY_ALIAS` | L'alias, `galactic-feed` nell'esempio |

L'APK non contiene nessun progetto Firebase: `google-services.json` non serve, i dati arrivano dal server di chi usa l'app.

L'APK prende la versione da `VERSION` (`versionName`, e `versionCode` = MAGGIORE×10000 + MINORE×100 + CORRETTIVA); `scripts/release.py bump` aggiorna anche `app-android/package.json`.

## Catalogo delle testate

Le testate che Cerca propone da aggiungere (#93) stanno in [`backend/app/feeds/catalog.json`](../../backend/app/feeds/catalog.json), una per riga. Nome, sito, nazione, lingua e argomento si scrivono a mano; `feed`, `icon`, `checked` e `broken` li scrive [`scripts/catalog.py`](../../scripts/catalog.py), con la stessa ricerca dei feed dell'app. Serve la rete, quindi lo fa il workflow [Catalogo](../../.github/workflows/catalog.yml):

- su una PR che cambia il catalogo cerca feed e icona delle testate nuove (e di quelle `broken`) e li aggiunge al branch con un commit;
- ogni lunedì (o a mano) ricontrolla i feed, segna `broken` quelli che non rispondono, cerca quelli che mancano e apre la PR «Catalogo aggiornato» dal branch `chore/catalogo`.

**Feed scritti a mano** (#138): se un giornale non dice il suo feed nella home (o la home blocca i programmi automatici), l'indirizzo del feed si scrive a mano nel campo `feed`, lasciando `broken`. `risolvi` controlla per primo il feed che c'è e cerca dal sito solo se quello non risponde con un feed valido; se il controllo passa toglie `broken` e la testata compare in Cerca.

Le modifiche al solo catalogo non cambiano la versione. Una testata `broken`, o con un feed privato (regola in `backend/app/feeds/private.py`), non compare in Cerca.

```bash
python3 scripts/catalog.py conta
```

```bash
python3 scripts/catalog.py risolvi
```

Il catalogo contiene testate vere perché sono i dati che fanno funzionare la ricerca, non esempi: test, docs e screenshot usano solo testate inventate.

## Immagini Docker

Le immagini sono su GitHub Container Registry: `ghcr.io/tehmaat/galactic-feed`.

- `0.37` e `0.37.0`: le versioni pubblicate (vedi [Aggiornare e backup](upgrade-and-backup.md#versioni-e-serie));
- `latest`: l'ultima versione del ramo principale;
- `sha-xxxxxxx`: un commit preciso.

Le costruisce il workflow [Immagine Docker](../../.github/workflows/docker.yml) per amd64, arm64 e armv7; sulle PR solo la build e una prova del container. Dopo la prima pubblicazione il pacchetto su GHCR è privato: per scaricarlo senza login, rendilo pubblico da GitHub, alla voce **Packages → galactic-feed → Package settings → Change visibility**.
