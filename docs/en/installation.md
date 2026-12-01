# Installation

[Italiano](../it/installation.md)

Galactic Feed is a single Docker container with the server and the app. It runs on PCs and servers (amd64), Raspberry Pi 4/5 and Apple Silicon Macs (arm64), 32-bit Raspberry Pi (armv7). The data lives in an SQLite file in the container's `/data` folder.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/installation.en-dark.svg">
  <img alt="Copy docker-compose.yml, set PUBLIC_URL, start it, read the code in the log, create the administrator, invite the others; then, if you like, reverse proxy, OIDC, AI and notifications" src="../img/diagrams/installation.en-light.svg">
</picture>

- [What you need](#what-you-need)
- [Docker Compose (recommended)](#docker-compose-recommended)
- [First start](#first-start)
- [With a folder instead of the volume](#with-a-folder-instead-of-the-volume)
- [With `docker run`](#with-docker-run)
- [Raspberry Pi and NAS](#raspberry-pi-and-nas)
- [Behind a reverse proxy](#behind-a-reverse-proxy)
- [Building the image yourself](#building-the-image-yourself)
- [From source, for development](#from-source-for-development)

## What you need

- Docker with the Compose plugin (`docker compose version` answers).
- An address to open the app from. To install it on phones and receive notifications you need **HTTPS**, provided by the reverse proxy you already have (see [Behind a reverse proxy](reverse-proxy.md)).

## Docker Compose (recommended)

1. Create a folder, for example `galactic-feed`, and put this repository's [`docker-compose.yml`](../../docker-compose.yml) in it:

   ```yaml
   services:
     galactic-feed:
       image: ghcr.io/tehmaat/galactic-feed:0.25
       container_name: galactic-feed
       restart: unless-stopped
       ports:
         - "8080:8080"
       environment:
         PUBLIC_URL: "https://news.example.org"
         TZ: "Europe/Rome"
       volumes:
         - galactic-data:/data

   volumes:
     galactic-data:
   ```

2. Set `PUBLIC_URL` to the address you'll open the app from. It is used for the invitation links and to recognize the requests that come from the app. The other variables are in [Configuration](configuration.md).
3. Start it:

   ```bash
   docker compose up -d
   ```

The `:0.25` tag gets the fixes of the 0.25 series by itself; how to move to the next series is in [Upgrading and backup](upgrade-and-backup.md).

## First start

Look for the **first-start code** in the log:

```bash
docker compose logs galactic-feed
```

You'll find a box like this (the log is in Italian):

```text
── Galactic Feed · primo avvio ──
Apri https://news.example.org e crea l'amministratore.
Codice di primo avvio: 291619
```

Open the address, enter the code and create your account: you are the administrator. You invite the other users from **Amministrazione → Utenti e inviti** (Administration → Users and invitations), with a link valid for 48 hours.

<p align="center">
  <img src="../img/screenshot/it/primo-avvio-telefono-light.webp" width="260" alt="The first-start screen with the field for the code">
  <img src="../img/screenshot/it/amministrazione-computer-dark.webp" width="560" alt="Administration, Users and invitations, with two users and a pending invitation">
</p>

The code changes at every restart, and after too many wrong attempts, until an account exists. It only serves to prevent someone else from creating the administrator before you.

## With a folder instead of the volume

If you prefer to see the files, in `docker-compose.yml` write `./data:/data` instead of `galactic-data:/data` (and remove the `volumes:` section at the bottom). The folder must belong to the container's user (uid 1000), which is not root:

```bash
mkdir -p data && sudo chown -R 1000:1000 data
```

If the permissions are wrong, the log says so with a clear message and the command to use.

## With `docker run`

Without Compose, the same container starts like this:

```bash
docker volume create galactic-data
```

```bash
docker run -d --name galactic-feed --restart unless-stopped -p 8080:8080 -e PUBLIC_URL=https://news.example.org -e TZ=Europe/Rome -v galactic-data:/data ghcr.io/tehmaat/galactic-feed:0.25
```

The first-start code is read with `docker logs galactic-feed`.

## Raspberry Pi and NAS

The image is the same for every architecture: Docker downloads the right one by itself.

- **Raspberry Pi 4 and 5** with a 64-bit system use `arm64`; with 32-bit Raspberry Pi OS, `armv7`.
- Keep the `/data` volume on a USB disk or an SSD if you can: SD cards wear out with the database writes.
- Local AI on a Raspberry Pi is very slow: better Ollama on another computer on the network, or a cloud service (see [AI, Editions and notifications](ai-editions-notifications.md)).
- On NAS devices (Synology, QNAP, Unraid…) use `docker-compose.yml` from their interface for Compose projects; if you use a folder, give it to uid 1000.

## Behind a reverse proxy

Galactic Feed doesn't handle HTTPS: the reverse proxy does. With the proxy on the same machine, publish the port only locally, `"127.0.0.1:8080:8080"`, so the app can only be reached through the proxy. Complete examples in [Behind a reverse proxy](reverse-proxy.md).

## Building the image yourself

The ready-made images are on GitHub Container Registry, `ghcr.io/tehmaat/galactic-feed`. To build one from source:

```bash
docker build -t galactic-feed .
```

Then in `docker-compose.yml` write `image: galactic-feed`.

## From source, for development

You need Python 3.12 and Node 22. The steps are in [Development](development.md#running-it-locally).
