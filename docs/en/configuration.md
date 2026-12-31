# Configuration

[Italiano](../it/configuration.md)

Almost everything is configured from the app, without restarting. Environment variables are for the few things to decide before the start and, if you like, as the initial value of the panel settings.

- [Which value wins](#which-value-wins)
- [Environment variables](#environment-variables)
- [From the administration panel](#from-the-administration-panel)
- [Each user's preferences](#each-users-preferences)
- [The files in the data folder](#the-files-in-the-data-folder)

## Which value wins

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/settings.en-dark.svg">
  <img alt="If the value is chosen in Administration, that one wins; otherwise the environment variable, if set; otherwise the default" src="../img/diagrams/settings.en-light.svg">
</picture>

Every panel setting shows where its value comes from: chosen in the app, from the environment variable or default. The value chosen in the app wins over the environment variable, and can be reset to the default.

## Environment variables

They go in `docker-compose.yml`, under `environment:`, then `docker compose up -d`. Example:

```yaml
    environment:
      PUBLIC_URL: "https://news.example.org"
      TZ: "Europe/Rome"
      FORWARDED_ALLOW_IPS: "172.18.0.5"
      RETENTION_DAYS: "180"
```

**At start only**: they are read when the server starts and are changed **only** here.

| Variable | Default | What it's for | Example |
|---|---|---|---|
| `PUBLIC_URL` | `http://localhost:8080` | Full public address of the app: invitation links, PWA manifest, origin check of the requests, user agent of the fetcher | `https://news.example.org` |
| `DATA_DIR` | `/data` | Folder of the database and the keys (see below) | `/data` |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` | Which addresses to accept the reverse proxy's `X-Forwarded-*` headers from: only the proxy you write here can say who the visitor is (see [Behind a reverse proxy](reverse-proxy.md)) | `172.18.0.5` |
| `API_DOCS` | `false` | With `true`, the interactive API documentation is at `/api/docs` (for developers; off on public servers) | `true` |
| `LOG_LEVEL` | `info` | Log detail: `debug`, `info`, `warning` | `debug` |
| `PORT` | `8080` | Internal port of the container | `8080` |
| `HOST` | `0.0.0.0` | Address the server listens on inside the container. Only needed in special cases (development, tests) | `127.0.0.1` |
| `FRONTEND_DIR` | `/app/frontend` in the image, `frontend/dist` from source | Folder of the built PWA. Already right in the image; used for development | `../frontend/dist` |
| `EMERGENCY_PASSWORD_LOGIN` | `false` | With `true`, password sign-in stays on even if the administrator turned it off (OIDC emergency, see [Sign-in with OIDC](oidc-login.md#emergency-access)) | `true` |

**Initial value of a panel setting**: they apply until the administrator chooses another value in **Administration**.

| Variable | Default | What it's for | Values in the panel |
|---|---|---|---|
| `TZ` | `Europe/Rome` | Time zone of the log and of the instance: Edition times for those who haven't chosen one | any time zone, e.g. `Europe/Rome`, `UTC` |
| `RETENTION_DAYS` | `90` | After how many days unsaved articles are deleted | 14, 30, 60, 90, 180, 365, 730 |
| `BLOCK_PRIVATE_NETWORKS` | `true` | With `true`, sources on the home network or on private addresses (including cloud metadata) can't be added, redirects included; the server connects to the address it has checked, so a name can't change its answer in between | yes / no |
| `REMEMBER_DAYS` | `90` | Length of a sign-in with «Remember me», in days since the last use | 7, 30, 90, 180, 365 |
| `SESSION_HOURS` | `12` | Without «Remember me»: after how many hours without using the app you sign in again | 1, 4, 12, 24, 72 |
| `INVITE_HOURS` | `48` | For how many hours invitation links and new-password links are valid | 24, 48, 72, 168 |

Yes/no values mean «yes» with `true`, `1`, `yes`, `si`, `sì` or `on`, and «no» with anything else. For numbers the variable can also take values other than the panel's; an invalid number is ignored and the default applies. An unknown time zone in `TZ` is ignored the same way.

This table is checked by the tests: if the server reads a variable that isn't here, or the other way round, the «documenti» job fails (see [Development](development.md#always-up-to-date-documentation)).

## From the administration panel

**Settings** (`/impostazioni`) and **Administration** (`/amministrazione`, administrators only) are pages: on the computer they open from the top bar, on the right, and take the whole width, with the index of the sections on the left. On phone and tablet the Settings open from the icon at the top right, and Administration from there. Changes apply at once, without restarting.

- **Users and invitations**: invitations, new passwords, permissions, link validity; for each user you see whether they sign in with a password, with the OIDC provider or with both.
- **OIDC sign-in**: a provider's «Sign in with …» button (see [Sign-in with OIDC](oidc-login.md)).
- **Sessions**: length of the sessions with and without «Remember me».
- **Sources and archive**: how many days to keep the articles, how often to check new sources (15 minutes – 1 day, default 30 minutes), home-network sources yes or no, country of the feeds.
- **Ready-made word groups**: the ones offered to everyone in the Interests.
- **AI**: provider, model, key (stored encrypted), daily limit, source suggestions and the head start for the Edition as a newspaper (see [AI, Editions and notifications](ai-editions-notifications.md)).
- **Immediate notifications**: for the Android app, with your own Firebase project; off by default (see [Android app](android-app.md#immediate-notifications)).
- **Defaults for new users**: theme and its variants, color, font, Edition and times new users start with.
- **System status**: version, space used, last feed check, recent errors, time zone, start variables.

<p align="center">
  <img src="../img/screenshot/en/amministrazione-computer-dark.webp" width="720" alt="Administration on the computer, Users and invitations section">
</p>

## Each user's preferences

Everyone, in **Settings**, chooses for themselves: account and open sessions, Editions, notifications, use of AI, look, reading. The choices apply on all their devices. The details are in [Using the app](usage.md).

## The files in the data folder

Everything is in `/data` (or in the `DATA_DIR` folder):

| File | What it contains |
|---|---|
| `galactic-feed.db` (with `-wal` and `-shm`) | The SQLite database: users, sources, articles, preferences |
| `secret.key` | The key that encrypts the secrets in the database (AI key, OIDC client secret). Without it, those secrets must be entered again |
| `vapid.pem` | The push notification key. If you lose it, every device must turn them on again |
| `cache/icons/` | Source icons, kept for 7 days so they show up at once. You can delete it: they download again by themselves |
| `fonts/` | The fonts uploaded by users, one folder per user. They are part of the copy of `/data` |

How to copy and restore them is in [Upgrading and backup](upgrade-and-backup.md#copying-the-data).
