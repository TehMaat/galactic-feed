# Development

[Italiano](../it/development.md)

How to run Galactic Feed from source, test it and publish a version. How the code is made is in [Architecture](architecture.md); the way of working with AI in [How it's made](how-its-made.md).

- [Running it locally](#running-it-locally)
- [Tests](#tests)
- [Pull request rules](#pull-request-rules)
- [Translations](#translations)
- [Versions and releases](#versions-and-releases)
- [Always up-to-date documentation](#always-up-to-date-documentation)
- [Screenshots](#screenshots)
- [Diagrams](#diagrams)
- [Branch cleanup](#branch-cleanup)
- [Android app](#android-app)
- [Docker images](#docker-images)

## Running it locally

You need Python 3.12 and Node 22.

```bash
python3.12 -m venv .venv && . .venv/bin/activate && pip install -r backend/requirements-dev.txt
```

```bash
cd frontend && npm ci
```

To work on the interface start the server, then Vite in another terminal. Vite sends the `/api` calls to the server on port 8080.

```bash
cd backend && DATA_DIR=../data python -m app
```

```bash
cd frontend && npm run dev
```

The first-start code is in the server's log.

## Tests

```bash
cd backend && python -m pytest
```

```bash
cd frontend && npm test
```

```bash
cd frontend && npm run build && npx playwright test
```

The server tests use fake feeds and sites, without calls to the Internet. Playwright starts a fake news site and the real server (see `frontend/e2e/server.mjs`).

The [Test](../../.github/workflows/test.yml) workflow runs them on every pull request, together with the «versione» and «documenti» jobs.

## Pull request rules

- **Every proposal becomes an issue**: when you ask Claude for a change, Claude first opens an issue with an analysis (or uses the one that already exists) and stops until you give the okay; the pull request closes it with `Closes #N`.
- **Every pull request that changes the app is a new version**: `backend/app`, `frontend/src`, `frontend/public`, `frontend/index.html`, `Dockerfile` or the dependencies. The «versione» job fails if the pull request touches these files and doesn't change `VERSION`. Pull requests with only tests, docs or workflows don't.
- **The documentation is updated in the same pull request**, in English and Italian (see below).
- The title or the description of the pull request states the version.
- The instructions for Claude are in [`CLAUDE.md`](../../CLAUDE.md): at the top the rules shared by all the projects, from the [shared standard](https://github.com/TehMaat/unified-docs) copied in `.github/standard/`, below them Galactic Feed's.

## Translations

The interface is in Italian and English (#116). Every visible text goes through a function of [`frontend/src/lib/i18n.svelte.js`](../../frontend/src/lib/i18n.svelte.js): `t("Italian text")`, with `{name}` placeholders (`t("{n} da leggere", { n })`), `tn(n, "1 notizia", "{n} notizie")` for singular and plural, and `tk("text")` to mark the texts of constants, which are then translated with `t()` when shown. Dates and numbers use `locale()`. The Italian text is the key: the English translation lives in [`frontend/src/lib/i18n/en.js`](../../frontend/src/lib/i18n/en.js). The `frontend/tests/i18n.test.js` test fails if a text has no translation or if the placeholders don't match.

The server works the same way, in [`backend/app/i18n/`](../../backend/app/i18n/): messages stay in Italian in the code and are marked with `tk("Fonte non trovata.")` or `tk("Al massimo {n} orari.", n=MAX_TIMES)`; they are translated in one place, with `tr()`, when they leave towards the app (the error handlers and the texts saved in the database, such as source errors). Notifications, which leave without a request, use `t(text, lang)` with the user's language. The language of a request comes from the app in the `X-Lang` header, or from the `gf_lang` cookie for pages opened without the app. The English translations are in `backend/app/i18n/en.py` and `backend/tests/test_i18n.py` checks them. The log stays in Italian.

## Versions and releases

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/release.en-dark.svg">
  <img alt="From the issue to the pull request; tests, version and docs green; on merge Docker images, tag and release, new screenshots and deletion of the branch" src="../img/diagrams/release.en-light.svg">
</picture>

The version number lives only in the [`VERSION`](../../VERSION) file; the script copies it into the packages and the tests check that they match.

1. In the pull request write the changes, in English, in the `## [Unreleased]` section of `CHANGELOG.md` (`### New`, `### Fixed`, `### Upgrade notes`), then prepare the version: the section takes the new number.

   ```bash
   python3 scripts/release.py bump minor   # new features: 0.8.0 → 0.9.0
   python3 scripts/release.py bump patch   # fixes only: 0.8.0 → 0.8.1
   ```

   The script updates `VERSION`, the packages and the example `docker-compose.yml`. With a minor version also update the series numbers in the docs (the two READMEs, [Installation](installation.md), [Upgrading and backup](upgrade-and-backup.md), in both languages): the «documenti» job fails until they match.

2. Merge the pull request on `main`. The [Docker image](../../.github/workflows/docker.yml) workflow sees that the version's tag (for example `v0.9.0`) doesn't exist yet: it publishes the `:0.9.0` and `:0.9` images, then creates the tag and the release with the notes of `CHANGELOG.md`. No tags by hand.

A version like `0.7.0-rc.1` becomes a test version: only `:0.7.0-rc.1`, marked as a pre-release.

```bash
python3 scripts/release.py check
```

checks that `VERSION`, packages and CHANGELOG match.

## Always up-to-date documentation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/docs-check.en-dark.svg">
  <img alt="A pull request that changes the app updates the docs following the rules of CLAUDE.md; the documenti job checks variables, links, diagrams, made-up data, recommended series and both languages; on merge, if the interface changes, the screenshot workflow opens a pull request" src="../img/diagrams/docs-check.en-light.svg">
</picture>

Every pull request that changes behavior, screens, variables or installation updates, in the same pull request, the two READMEs and the pages of `docs/en/` and `docs/it/`, which have the same names. The «documenti» job of the Test workflow runs

```bash
python3 scripts/docs.py check
```

and fails if:

- an environment variable read by the server isn't in the table of [Configuration](configuration.md#environment-variables), in English and Italian, or the table has one the server doesn't read any more;
- an internal link (file, image, anchor) in the READMEs, in `CLAUDE.md`, in the CHANGELOG or in `docs/` leads nowhere;
- a diagram changed without regenerating its images, or an image no longer has its source;
- data that looks real appears: IP addresses outside the documentation ones (`192.0.2.x`, `198.51.100.x`, `203.0.113.x`; `127.0.0.1` and the Docker networks `172.16.0.0/12` are allowed too), emails not `@example.org`, home-network hosts (`.lan`, `.local`, `.home`…);
- the «Full Vibe Coded» badge is missing in one of the two READMEs or of the two docs indexes;
- the recommended series written in the docs (`galactic-feed:0.37`, «`0.37` (recommended)») isn't the one in `VERSION`.

The shared standard's check (`python3 .github/standard/lingue.py`, in the Standard workflow) also verifies that README and docs exist in both languages.

The examples always use made-up data: `example.org` domains, invented people and newspapers, obviously fake keys.

## Screenshots

The screenshots in [`docs/img/screenshot/it/`](../img/screenshot/it/) and [`docs/img/screenshot/en/`](../img/screenshot/en/) are taken by Playwright on an instance prepared for the purpose, with made-up data: the administrator «Livia Ferraris», the user «Teo Marchetti», five newspapers that don't exist («Orion Chronicles», «The Stellar Gazette», «Byte Workshop», «Networks & Circuits», «Slow Pedal»; in Italian «Cronache di Orione», «Il Gazzettino Stellare»…) served by a local fake site, interests and an Edition «The Morning» («Il Mattino»). Phone and computer, light and dark theme, in WebP without metadata, one language at a time: `npm run screenshots` takes both (`SHOT_LANG=en` for English only).

```bash
cd frontend && npm run build && npm run screenshots
```

The script is in `frontend/screenshots/`; for a new screen add a `shot(page, "name")` and use it in the docs. The [Screenshot](../../.github/workflows/screenshot.yml) workflow takes them again by itself after every merge on `main` that changes the interface and, if they changed, opens (or updates) the «Screenshot aggiornati» pull request; it can also be run by hand. To let it open the pull request, «Allow GitHub Actions to create and approve pull requests» must be on in the repository's **Settings → Actions → General**. Pull requests opened by the workflow don't start the tests by themselves: to run them close and reopen the pull request, or add a commit.

## Diagrams

Diagrams are written in [Mermaid](https://mermaid.js.org/) in [`docs/diagrams/`](../diagrams/), one file per language (`<name>.en.mmd` and `<name>.it.mmd`), and become two SVGs per language in [`docs/img/diagrams/`](../img/diagrams/): `<name>.<language>-light.svg` and `<name>.<language>-dark.svg`, with the app's colors. No ASCII diagrams: the docs use images.

```bash
python3 scripts/docs.py diagrammi
```

You need Node (the script uses `@mermaid-js/mermaid-cli` with `npx`). If a Chromium is already installed, point to it with `PUPPETEER_EXECUTABLE_PATH`. Every SVG carries the fingerprint of its source: the «documenti» job notices if the source changed and the images didn't. The [Diagrammi](../../.github/workflows/diagrammi.yml) workflow also regenerates them by itself, on pull requests that change a `.mmd`, and adds the commit to the pull request's branch.

In the pages they are shown like this, and GitHub picks the one for the reader's theme:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/name.en-dark.svg">
  <img alt="What the diagram shows, in one sentence" src="../img/diagrams/name.en-light.svg">
</picture>
```

## Branch cleanup

The [Standard](../../.github/workflows/standard.yml) workflow, shared by all the projects, deletes the branches that are no longer needed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/branch-cleanup.en-dark.svg">
  <img alt="A branch is kept if it is the main branch, protected, keep/*, if it has an open pull request or a commit in the last 7 days; it is deleted if its pull request is merged or everything is already in main, if the pull request was closed without merging 14 days ago, or if it is a work branch without a pull request idle for 30 days" src="../img/diagrams/branch-cleanup.en-light.svg">
</picture>

| Case | What happens |
|---|---|
| Pull request **merged** | The branch is deleted at once, on merge (if it has no new commits after the merge) |
| The whole branch is **already in `main`** | Deleted at the weekly run |
| Pull request **closed without merging** | Deleted **14 days** after it was closed |
| No pull request, last commit older than **30 days** | Deleted, only for work branches: `claude/`, `feature/`, `fix/`, `docs/`, `chore/`, `standard/` |
| Last commit in the last **7 days** | **Never** touched: someone may be at work |
| Pull request **open**, drafts included | **Never** touched |
| `main`, protected branches, `keep/` prefix | **Never** touched |

The full run starts every Monday night. Started by hand from **Actions → Standard → Run workflow** it runs as a **dry run**: the job summary lists what it would delete and why, without deleting; untick «prova» to do it for real. The rules live in the shared standard ([`.github/standard/README.md`](../../.github/standard/README.md)) and are changed there, for all the projects. To keep a branch forever, name it `keep/…`.

The same workflow checks that the shared files weren't changed here, keeps the issue labels in sync and opens a pull request when a new version of the standard is out. Dependabot opens a pull request a month to update the dependencies ([`.github/dependabot.yml`](../../.github/dependabot.yml)).

## Android app

The Android shell (#99) is in [`app-android/`](../../app-android/): a [Capacitor](https://capacitorjs.com/) project that doesn't contain the interface. At the first start it shows `app-android/www/index.html` to choose the server, then loads the interface from there, so the app updates with the Docker image. The native part is in `app-android/android/app/src/main/java/`: `MainActivity` builds the configuration with the saved server, and the plugins give the page what the browser doesn't have:

| Plugin | What it does |
|---|---|
| `GalacticServer` | Reads, saves and removes the server's address |
| `GalacticColors` | The Material You color |
| `GalacticPush` | Notifications: permission, check every 15 minutes with Android's `JobScheduler` (`PushJob`, `PushCheck`), channels, Firebase signals (`Fcm`, `WakeService`) |
| `GalacticLogin` | Signing in with the provider in the phone's browser, and the return with `galacticfeed://login` |

The frontend knows it's inside the app from `window.Capacitor` ([`frontend/src/lib/native.js`](../../frontend/src/lib/native.js)): outside the app nothing changes.

The [Android app](../../.github/workflows/android.yml) workflow builds the APK on every pull request that touches `app-android/` or `VERSION` and attaches it as an artifact. At every release it builds it again, signed, and attaches it to the release; without the key in the secrets the release comes out without an APK. Locally you need Node, JDK 21 and the Android SDK:

```bash
cd app-android && npm ci && npx cap sync android
```

```bash
cd app-android/android && ./gradlew assembleDebug
```

### Signing the APK

Android updates an app only if the new APK has the same signature. Without secrets the workflow uses the **fixed debug key** `app-android/android/app/debug.keystore`, in the repository: test APKs install one over the other. It's public, so anyone can sign an APK that installs over it: it's fine only for testing on your own phone. It never goes into releases. To distribute the app you need a real key in the repository's secrets (**Settings → Secrets and variables → Actions**): with it the workflow builds the release APK. Moving from the debug key to the real one, the app must be removed and reinstalled once.

The key is created only once, on your own computer, and must be kept safe: if it's lost, whoever has the app must remove it and reinstall it.

```bash
keytool -genkeypair -v -keystore galactic-feed.jks -alias galactic-feed -keyalg RSA -keysize 4096 -validity 10000 -storetype PKCS12
```

```bash
base64 -w0 galactic-feed.jks
```

| Secret | Value |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | The `.jks` file in base64 (the command above) |
| `ANDROID_KEYSTORE_PASSWORD` | The password chosen with `keytool` |
| `ANDROID_KEY_ALIAS` | The alias, `galactic-feed` in the example |

The APK contains no Firebase project: `google-services.json` isn't needed, the data comes from the server of whoever uses the app.

The APK takes its version from `VERSION` (`versionName`, and `versionCode` = MAJOR×10000 + MINOR×100 + PATCH); `scripts/release.py bump` also updates `app-android/package.json`.

## Outlet catalogue

The outlets Search suggests adding (#93) live in [`backend/app/feeds/catalog.json`](../../backend/app/feeds/catalog.json), one per line. Name, site, country, language and topic are written by hand; `feed`, `icon`, `checked` and `broken` are written by [`scripts/catalog.py`](../../scripts/catalog.py), with the app's own feed discovery. It needs the network, so the [Catalogo](../../.github/workflows/catalog.yml) workflow runs it:

- on a PR that changes the catalogue it finds feed and icon of the new outlets (and of the `broken` ones) and adds them to the branch with a commit;
- every Monday (or by hand) it checks the feeds again, marks `broken` those that no longer answer, looks for the missing ones and opens the «Catalogo aggiornato» PR from the `chore/catalogo` branch.

**Hand-written feeds** (#138): when a newspaper doesn't show its feed on the home page (or the home page blocks automated programs), write the feed address by hand in the `feed` field, leaving `broken`. `risolvi` checks the existing feed first and searches the site only if that one doesn't answer with a valid feed; when the check passes it removes `broken` and the outlet shows up in Search.

Changes to the catalogue alone don't change the version. An outlet marked `broken`, or with a private feed (rule in `backend/app/feeds/private.py`), doesn't appear in Search.

```bash
python3 scripts/catalog.py conta
```

```bash
python3 scripts/catalog.py risolvi
```

The catalogue contains real outlets because they are the data that makes the search work, not examples: tests, docs and screenshots only use made-up outlets.

## Docker images

The images are on GitHub Container Registry: `ghcr.io/tehmaat/galactic-feed`.

- `0.37` and `0.37.0`: the published versions (see [Upgrading and backup](upgrade-and-backup.md#versions-and-series));
- `latest`: the latest version of the main branch;
- `sha-xxxxxxx`: a specific commit.

They are built by the [Docker image](../../.github/workflows/docker.yml) workflow for amd64, arm64 and armv7; on pull requests only the build and a test of the container. After the first publication the package on GHCR is private: to download it without signing in, make it public from GitHub, under **Packages → galactic-feed → Package settings → Change visibility**.
