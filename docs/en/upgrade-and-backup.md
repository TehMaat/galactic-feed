# Upgrading and backup

[Italiano](../it/upgrade-and-backup.md)

- [Versions and series](#versions-and-series)
- [Upgrading](#upgrading)
- [Copying the data](#copying-the-data)
- [Restoring](#restoring)
- [Going back to an earlier version](#going-back-to-an-earlier-version)

## Versions and series

Versions are numbered `MAJOR.MINOR.PATCH` ([semver](https://semver.org)) and are listed, with what's new, in the [CHANGELOG](../../CHANGELOG.md) and in the [GitHub releases](https://github.com/TehMaat/galactic-feed/releases). While the version starts with `0.` the app is young: new features come with minor versions (0.27, 0.35…), fixes with patch versions (0.35.1).

The images are on GitHub Container Registry, `ghcr.io/tehmaat/galactic-feed`, for amd64, arm64 and armv7:

| Image tag | What you get |
|---|---|
| `0.35` (recommended) | The 0.35 series with all its fixes |
| `0.35.0` | Exactly that version, without updates |
| `latest` | The latest change on the main branch, even before a release |
| `sha-xxxxxxx` | A specific commit |

Test versions, like `0.35.0-rc.1`, only have their own tag and are marked as pre-releases on GitHub.

## Upgrading

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/upgrade.en-dark.svg">
  <img alt="For fixes in the same series pull and up are enough; for a new series you read the CHANGELOG, copy the data, change the number in docker-compose.yml and then pull and up. The database updates itself and the installed apps get the new version" src="../img/diagrams/upgrade.en-light.svg">
</picture>

**Fixes in the series you use** (for example from 0.35.0 to 0.35.1), in the `docker-compose.yml` folder:

```bash
docker compose pull
```

```bash
docker compose up -d
```

**A new series** (for example from 0.34 to 0.35):

1. Read what changes in the [CHANGELOG](../../CHANGELOG.md), above all «Upgrade notes» («Da sapere per aggiornare» up to 0.19).
2. Make a [copy of the data](#copying-the-data).
3. In `docker-compose.yml` change the image number (`ghcr.io/tehmaat/galactic-feed:0.35`).
4. Repeat the two commands above.

The database updates itself at start. The version in use is in **Settings → About**; the app installed on phones moves to the new version by itself (see [The app on your phone](phone-app.md#updates-of-the-installed-app)).

## Copying the data

Everything is in the data volume: the `galactic-feed.db` database, the `secret.key` and `vapid.pem` keys, and the fonts uploaded by users in `fonts/` (see [Configuration](configuration.md#the-files-in-the-data-folder)). For a copy, stop the container and save the volume in an archive:

```bash
docker compose stop
```

```bash
docker run --rm -v galactic-feed_galactic-data:/data -v "$PWD":/backup debian:stable-slim tar czf /backup/galactic-feed-backup.tgz -C /data .
```

```bash
docker compose start
```

The name of the volume depends on the project folder: you see it with `docker volume ls` (usually `<folder>_galactic-data`). If you use a folder (`./data:/data`), just copy the folder with the container stopped.

## Restoring

With the container stopped, empty the volume and put the archive back:

```bash
docker compose stop
```

```bash
docker run --rm -v galactic-feed_galactic-data:/data -v "$PWD":/backup debian:stable-slim sh -c "rm -rf /data/* && tar xzf /backup/galactic-feed-backup.tgz -C /data && chown -R 1000:1000 /data"
```

```bash
docker compose start
```

## Going back to an earlier version

Database updates only go forward: an old version can't read a database that has already been updated. To go back, put the previous number back in `docker-compose.yml` and [restore](#restoring) the copy made before the upgrade.
