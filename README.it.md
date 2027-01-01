<p align="right"><a href="README.md">English</a> · <b>Italiano</b></p>

<p align="center"><img src="docs/img/banner.it.jpg" alt="Galactic Feed: un lettore di notizie self-hosted e multiutente, con feed e canali YouTube scelti con parole chiave o con l'AI e raccolti in un'Edizione in stile giornale"></p>

<p align="center">
  <a href="https://github.com/TehMaat/galactic-feed/releases"><img src="https://img.shields.io/github/v/release/TehMaat/galactic-feed?label=versione&color=0B6E5F" alt="Versione"></a>
  <a href="https://github.com/TehMaat/galactic-feed/actions/workflows/test.yml"><img src="https://github.com/TehMaat/galactic-feed/actions/workflows/test.yml/badge.svg" alt="Test"></a>
  <a href="docs/it/installation.md"><img src="https://img.shields.io/badge/ghcr.io-galactic--feed-1B2236" alt="Immagine Docker"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licenza-AGPL--3.0-blue" alt="Licenza AGPL-3.0"></a>
  <a href="docs/it/how-its-made.md"><img src="https://img.shields.io/badge/Full-Vibe%20Coded-8a2be2" alt="Full Vibe Coded"></a>
</p>

> [!NOTE]
> **Full Vibe Coded.** Galactic Feed è scritto interamente con l'AI (Claude Code), mentre una persona decide cosa fare, prova e approva. [Come è fatto](docs/it/how-its-made.md).

<p align="center">
  <img src="docs/img/screenshot/it/oggi-telefono-light.webp" width="230" alt="Oggi sul telefono, tema chiaro: un'Edizione e il Notiziario">
  <img src="docs/img/screenshot/it/edizione-telefono-light.webp" width="230" alt="L'Edizione del mattino sul telefono">
  <img src="docs/img/screenshot/it/articolo-telefono-dark.webp" width="230" alt="Un articolo aperto sul telefono, tema scuro">
</p>

<p align="center">
  <img src="docs/img/screenshot/it/oggi-computer-dark.webp" width="700" alt="Notiziario e lettura affiancati sul computer, tema scuro">
</p>

<sub>Screenshot con dati inventati: testate, articoli e persone non esistono.</sub>

## Cosa fa

Lettore di notizie self-hosted e multiutente. Il server raccoglie feed RSS/Atom e canali YouTube, sceglie le notizie che ti interessano con parole chiave o con l'AI e toglie i doppioni. Se vuoi, agli orari che scegli compone un'**Edizione** in stile giornale e ti avvisa con una notifica. Le leggi da una PWA per telefono, tablet e computer, anche offline.

- **Fonti**: siti, feed RSS/Atom e canali YouTube, in cartelle, con import ed export OPML. Ogni feed si scarica una volta sola, anche se lo seguono in tanti.
- **Per te**: interessi con parole chiave e gruppi di parole pronti, parole silenziate, filtro con l'AI (locale o cloud), unione dei doppioni.
- **Edizioni**: una selezione in stile giornale, agli orari e nei giorni che scegli, con regole per tag, cartelle, nazioni e argomenti.
- **Lettura**: testo completo anche quando il feed dà solo un estratto, riassunti con l'AI, salvati e ultimi 300 letti disponibili offline.
- **Notifiche** push per le cartelle importanti, con il numero di non letti sull'icona.
- **Multiutente**: inviti, amministrazione da GUI, accesso con un provider OIDC (Authentik, Authelia, Keycloak, Pocket ID…).
- **Aspetto**: tema chiaro, scuro e nero per OLED, otto colori, font ad alta leggibilità. Interfaccia in italiano e in inglese.
- **Un solo container** Docker per amd64, arm64 (Raspberry Pi 4/5, Mac Apple Silicon) e armv7. I dati stanno in un file SQLite nel volume `/data`.

Interfaccia e documentazione in italiano e in inglese.

## Avvio rapido

Serve Docker con il plugin Compose.

1. Scarica il [`docker-compose.yml`](docker-compose.yml) in una cartella e cambia `PUBLIC_URL` con l'indirizzo da cui aprirai l'app (per esempio `https://notizie.example.org`). L'immagine è `ghcr.io/tehmaat/galactic-feed:0.38`.
2. Avvia e leggi il codice di primo avvio nel log:

   ```bash
   docker compose up -d
   ```

   ```bash
   docker compose logs galactic-feed
   ```

3. Apri l'indirizzo, inserisci il codice e crea il tuo account: sei l'amministratore. Gli altri li inviti da **Amministrazione → Utenti e inviti**.

Tutti i modi di installarlo (volume o cartella, `docker run`, Raspberry Pi, dietro un reverse proxy, da sorgente) sono in [docs/it/installation.md](docs/it/installation.md).

## Documentazione

| Cerco | Pagina |
|---|---|
| Installare, primo avvio, Raspberry Pi | [Installazione](docs/it/installation.md) |
| Variabili d'ambiente e impostazioni | [Configurazione](docs/it/configuration.md) |
| Aggiornare, copia dei dati, ripristino | [Aggiornare e backup](docs/it/upgrade-and-backup.md) |
| HTTPS, Caddy, Nginx, Traefik, proxy con login | [Dietro un reverse proxy](docs/it/reverse-proxy.md) |
| Entrare con Authentik, Authelia, Keycloak… | [Accesso con OIDC](docs/it/oidc-login.md) |
| AI, Edizioni e notifiche | [AI, Edizioni e notifiche](docs/it/ai-editions-notifications.md) |
| Interessi, tag, nazioni, aspetto, lettura | [Usare l'app](docs/it/usage.md) |
| Installare l'app su iPhone e Android | [L'app sul telefono](docs/it/phone-app.md) · [App Android](docs/it/android-app.md) |
| Qualcosa non va | [Risoluzione dei problemi](docs/it/troubleshooting.md) |
| Come è fatto il codice | [Architettura](docs/it/architecture.md) · [Sviluppo](docs/it/development.md) |
| Novità di ogni versione | [CHANGELOG.md](CHANGELOG.md) |

L'indice completo è in [docs/it/README.md](docs/it/README.md).

## Come è fatto

Galactic Feed è **Full Vibe Coded**: codice, test, workflow e documentazione li scrive l'AI (Claude Code), mentre una persona decide cosa fare, prova e approva. Ogni modifica parte da una issue e arriva come pull request, con test automatici, numero di versione e note nel [CHANGELOG](CHANGELOG.md) obbligatori; le regole per l'AI sono in [`CLAUDE.md`](CLAUDE.md). È un progetto personale: usalo sapendo com'è fatto. I dettagli sono in [Come è fatto](docs/it/how-its-made.md).

## Licenza

[AGPL-3.0](LICENSE): puoi usare, studiare, modificare e condividere Galactic Feed; se distribuisci una versione modificata, o la offri come servizio in rete, ne condividi il codice con la stessa licenza.
