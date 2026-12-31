# Galactic Feed documentation

[Italiano](../it/README.md)

[![Full Vibe Coded](https://img.shields.io/badge/Full-Vibe%20Coded-8a2be2)](how-its-made.md)

Everything you need to install, configure and use Galactic Feed, and to work on the code. Every page is updated in the same pull request that changes the app: if something doesn't add up, open an issue.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/architecture.en-dark.svg">
  <img alt="Devices, reverse proxy, the Galactic Feed container with scheduler, fetcher, filters, Editions and Web Push, and the services on the Internet" src="../img/diagrams/architecture.en-light.svg">
</picture>

## For whoever installs it

| Page | What you find |
|---|---|
| [Installation](installation.md) | Docker Compose with a volume or a folder, `docker run`, Raspberry Pi, first start, from source |
| [Configuration](configuration.md) | Every environment variable, what you change from the panel and which value wins |
| [Upgrading and backup](upgrade-and-backup.md) | Versions and series, upgrading, copying the data and restoring |
| [Behind a reverse proxy](reverse-proxy.md) | HTTPS, headers, examples for Caddy, Nginx and Traefik, proxy with a login |
| [Sign-in with OIDC](oidc-login.md) | Signing in with Authentik, Authelia, Keycloak, Pocket ID; emergency access |
| [Troubleshooting](troubleshooting.md) | The most common errors and how to get out of them |

## For whoever uses it

| Page | What you find |
|---|---|
| [Using the app](usage.md) | Today with Editions and News feed, presets and filters, Search, Profile and statistics, sources, interests, look, reading and offline |
| [AI, Editions and notifications](ai-editions-notifications.md) | The three optional features, how to turn them on and what they cost |
| [The app on your phone](phone-app.md) | Installing the PWA on iPhone, Android and computer; updates |
| [Android app](android-app.md) | The APK: installation, notifications, signing in with the provider |
| [Glossary](glossary.md) | Edition, News feed, preset, For you, word groups… in one line |

## For whoever works on the code

| Page | What you find |
|---|---|
| [Architecture](architecture.md) | Components, database, API, technical choices |
| [Development](development.md) | Running it locally, tests, pull request rules, versions, screenshots, diagrams, Android app, branch cleanup |
| [How it's made](how-its-made.md) | Full Vibe Coded: how we work with AI and what makes the app reliable |
| [Initial analysis](../storia/ANALISI.md) | The starting requirements and decisions (archive document, in Italian) |
| [Mockup](../../mockup/) | The clickable prototype of the interface: `python3 -m http.server 8000 --directory mockup` |
| [What's new](../../CHANGELOG.md) | What changes in each version |

## Images

- **Screenshots** in [`docs/img/screenshot/en/`](../img/screenshot/en/) and [`docs/img/screenshot/it/`](../img/screenshot/it/): Playwright takes them on an instance with made-up data (see [Development](development.md#screenshots)). In English here and in Italian in the Italian docs.
- **Diagrams** in [`docs/img/diagrams/`](../img/diagrams/), light and dark, in English and Italian: they are written in Mermaid in [`docs/diagrams/`](../diagrams/) and become SVG (see [Development](development.md#diagrams)).

Names, addresses and data in the examples and images are made up: `example.org` domains, IP addresses reserved for documentation (`192.0.2.x`), people and newspapers that don't exist.
