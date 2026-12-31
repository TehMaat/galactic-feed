# Documentazione di Galactic Feed

[English](../en/README.md)

[![Full Vibe Coded](https://img.shields.io/badge/Full-Vibe%20Coded-8a2be2)](how-its-made.md)

Tutto quello che serve per installare, configurare e usare Galactic Feed, e per lavorare sul codice. Ogni pagina si aggiorna nella stessa pull request che cambia l'app: se trovi qualcosa che non torna, apri una issue.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/architecture.it-dark.svg">
  <img alt="Dispositivi, reverse proxy, container di Galactic Feed con scheduler, fetcher, filtri, Edizioni e Web Push, e i servizi su Internet" src="../img/diagrams/architecture.it-light.svg">
</picture>

## Per chi lo installa

| Pagina | Cosa trovi |
|---|---|
| [Installazione](installation.md) | Docker Compose con volume o cartella, `docker run`, Raspberry Pi, primo avvio, da sorgente |
| [Configurazione](configuration.md) | Tutte le variabili d'ambiente, cosa si cambia dal pannello e quale valore vale |
| [Aggiornare e backup](upgrade-and-backup.md) | Versioni e serie, aggiornare, copia dei dati e ripristino |
| [Dietro un reverse proxy](reverse-proxy.md) | HTTPS, header, esempi per Caddy, Nginx e Traefik, proxy con login |
| [Accesso con OIDC](oidc-login.md) | Entrare con Authentik, Authelia, Keycloak, Pocket ID; accesso d'emergenza |
| [Risoluzione dei problemi](troubleshooting.md) | Gli errori più comuni e come uscirne |

## Per chi lo usa

| Pagina | Cosa trovi |
|---|---|
| [Usare l'app](usage.md) | Oggi con Edizioni e Notiziario, preset e filtri, Cerca, Profilo e statistiche, fonti, interessi, aspetto, lettura e offline |
| [AI, Edizioni e notifiche](ai-editions-notifications.md) | Le tre funzioni facoltative, come accenderle e quanto costano |
| [L'app sul telefono](phone-app.md) | Installare la PWA su iPhone, Android e computer; aggiornamenti |
| [App Android](android-app.md) | L'APK: installazione, notifiche, accesso con il provider |
| [Glossario](glossary.md) | Edizione, Notiziario, preset, Per te, gruppi di parole… in una riga |

## Per chi lavora sul codice

| Pagina | Cosa trovi |
|---|---|
| [Architettura](architecture.md) | Componenti, database, API, scelte tecniche |
| [Sviluppo](development.md) | Avvio in locale, test, regole delle PR, versioni, screenshot, diagrammi, app Android, pulizia dei branch |
| [Come è fatto](how-its-made.md) | Full Vibe Coded: come lavoriamo con l'AI e cosa rende l'app affidabile |
| [Analisi iniziale](../storia/ANALISI.md) | I requisiti e le decisioni di partenza (documento d'archivio) |
| [Mockup](../../mockup/) | Il prototipo cliccabile della GUI: `python3 -m http.server 8000 --directory mockup` |
| [Novità delle versioni](../../CHANGELOG.md) | Cosa cambia in ogni versione |

## Immagini

- **Screenshot** in [`docs/img/screenshot/it/`](../img/screenshot/it/) e [`docs/img/screenshot/en/`](../img/screenshot/en/): li scatta Playwright su un'istanza con dati inventati (vedi [Sviluppo](development.md#screenshot)).
- **Diagrammi** in [`docs/img/diagrams/`](../img/diagrams/), in versione chiara e scura, in italiano e in inglese: si scrivono in Mermaid in [`docs/diagrams/`](../diagrams/) e diventano SVG (vedi [Sviluppo](development.md#diagrammi)).

Nomi, indirizzi e dati negli esempi e nelle immagini sono inventati: domini `example.org`, indirizzi IP riservati alla documentazione (`192.0.2.x`), persone e testate che non esistono.
