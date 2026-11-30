<p align="right"><b>English</b> · <a href="README.it.md">Italiano</a></p>

<p align="center"><img src="docs/img/banner.en.jpg" alt="Galactic Feed: a self-hosted, multi-user news reader, with feeds and YouTube channels picked by keywords or AI and served as a newspaper-style Edition"></p>

<p align="center">
  <a href="https://github.com/TehMaat/galactic-feed/releases"><img src="https://img.shields.io/github/v/release/TehMaat/galactic-feed?label=version&color=0B6E5F" alt="Version"></a>
  <a href="https://github.com/TehMaat/galactic-feed/actions/workflows/test.yml"><img src="https://github.com/TehMaat/galactic-feed/actions/workflows/test.yml/badge.svg" alt="Tests"></a>
  <a href="docs/en/installation.md"><img src="https://img.shields.io/badge/ghcr.io-galactic--feed-1B2236" alt="Docker image"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-blue" alt="License AGPL-3.0"></a>
  <a href="docs/en/how-its-made.md"><img src="https://img.shields.io/badge/Full-Vibe%20Coded-8a2be2" alt="Full Vibe Coded"></a>
</p>

> [!NOTE]
> **Full Vibe Coded.** Galactic Feed is written entirely with AI (Claude Code), while a person decides what to do, tries it and approves it. [How it's made](docs/en/how-its-made.md).

<p align="center">
  <img src="docs/img/screenshot/it/oggi-telefono-light.webp" width="230" alt="Today on the phone, light theme: an Edition and the News feed">
  <img src="docs/img/screenshot/it/edizione-telefono-light.webp" width="230" alt="The morning Edition on the phone">
  <img src="docs/img/screenshot/it/articolo-telefono-dark.webp" width="230" alt="An open article on the phone, dark theme">
</p>

<p align="center">
  <img src="docs/img/screenshot/it/oggi-computer-dark.webp" width="700" alt="News feed and reader side by side on the computer, dark theme">
</p>

<sub>Screenshots with made-up data: newspapers, articles and people don't exist. The interface is in Italian for now.</sub>

## What it does

A self-hosted, multi-user news reader. The server collects RSS/Atom feeds and YouTube channels, picks the news you care about with keywords or AI and removes duplicates. If you like, at the times you choose it puts together a newspaper-style **Edition** and sends you a notification. You read them in a PWA for phone, tablet and computer, offline too.

- **Sources**: sites, RSS/Atom feeds and YouTube channels, in folders, with OPML import and export. Every feed is downloaded once, even if many people follow it.
- **For you**: interests with keywords and ready-made word groups, muted words, AI filter (local or cloud), merging of duplicates.
- **Editions**: a newspaper-style selection, at the times and on the days you choose, with rules for tags, folders, countries and topics.
- **Reading**: full text even when the feed only gives an excerpt, AI summaries, saved articles and the last 300 read available offline.
- **Push notifications** for the important folders, with the unread count on the icon.
- **Multi-user**: invitations, administration from the interface, sign-in with an OIDC provider (Authentik, Authelia, Keycloak, Pocket ID…).
- **Look**: light, dark and black-for-OLED themes, eight colors, a high-legibility font.
- **One Docker container** for amd64, arm64 (Raspberry Pi 4/5, Apple Silicon Macs) and armv7. The data lives in an SQLite file in the `/data` volume.

Documentation in English and Italian; the interface is in Italian for now.

## Quick start

You need Docker with the Compose plugin.

1. Download [`docker-compose.yml`](docker-compose.yml) into a folder and set `PUBLIC_URL` to the address you'll open the app from (for example `https://news.example.org`). The image is `ghcr.io/tehmaat/galactic-feed:0.19`.
2. Start it and read the first-start code in the log:

   ```bash
   docker compose up -d
   ```

   ```bash
   docker compose logs galactic-feed
   ```

3. Open the address, enter the code and create your account: you are the administrator. You invite the others from **Amministrazione → Utenti e inviti** (Administration → Users and invitations).

Every way to install it (volume or folder, `docker run`, Raspberry Pi, behind a reverse proxy, from source) is in [docs/en/installation.md](docs/en/installation.md).

## Documentation

| Looking for | Page |
|---|---|
| Installing, first start, Raspberry Pi | [Installation](docs/en/installation.md) |
| Environment variables and settings | [Configuration](docs/en/configuration.md) |
| Upgrading, copying the data, restoring | [Upgrading and backup](docs/en/upgrade-and-backup.md) |
| HTTPS, Caddy, Nginx, Traefik, proxy with a login | [Behind a reverse proxy](docs/en/reverse-proxy.md) |
| Signing in with Authentik, Authelia, Keycloak… | [Sign-in with OIDC](docs/en/oidc-login.md) |
| AI, Editions and notifications | [AI, Editions and notifications](docs/en/ai-editions-notifications.md) |
| Interests, tags, countries, look, reading | [Using the app](docs/en/usage.md) |
| Installing the app on iPhone and Android | [The app on your phone](docs/en/phone-app.md) |
| Something doesn't work | [Troubleshooting](docs/en/troubleshooting.md) |
| How the code is made | [Architecture](docs/en/architecture.md) · [Development](docs/en/development.md) |
| What's new in each version | [CHANGELOG.md](CHANGELOG.md) |

The full index is in [docs/en/README.md](docs/en/README.md).

## How it's made

Galactic Feed is **Full Vibe Coded**: code, tests, workflows and documentation are written by AI (Claude Code), while a person decides what to do, tries it and approves it. Every change starts from an issue and arrives as a pull request, with automated tests, a version number and changelog notes required; the rules for the AI are in [`CLAUDE.md`](CLAUDE.md). It is a personal project: use it knowing how it's made. The details are in [How it's made](docs/en/how-its-made.md).

## License

[AGPL-3.0](LICENSE): you can use, study, change and share Galactic Feed; if you distribute a changed version, or offer it as a service over a network, you share its source code under the same license.
