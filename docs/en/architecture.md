# Galactic Feed · architecture

[Italiano](../it/architecture.md)

How the code is made. The starting proposal was approved on 31/10/2026; the initial requirements are in [storia/ANALISI.md](../storia/ANALISI.md) (in Italian). How to run, test and publish is in [Development](development.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/architecture.en-dark.svg">
  <img alt="Devices, reverse proxy, the Galactic Feed container with API and PWA, scheduler, fetcher, filters, Editions, Web Push and SQLite, and the services on the Internet" src="../img/diagrams/architecture.en-light.svg">
</picture>

## Repository structure

| Path | What it contains |
|---|---|
| `backend/app/main.py` | Start: API, PWA, scheduler |
| `backend/app/healthcheck.py` | Health check used by the container (`python -m app.healthcheck`) |
| `backend/app/config.py` | Environment variables (`PUBLIC_URL`, `TZ`, …) and version (from the `VERSION` file) |
| `backend/app/instance.py` | Instance settings chosen by the administrator (GUI → environment variable → default) |
| `backend/app/secretbox.py` | Encrypted secrets in the database (AI key, OIDC client secret) with `data/secret.key` |
| `backend/app/oidc.py` | Sign-in with an OpenID Connect provider: configuration, discovery, token verification |
| `backend/app/emergency.py` | Emergency access: turns password sign-in back on (`python -m app.emergency`) |
| `backend/app/db.py`, `migrations/` | SQLite, versioned schema with numbered `.sql` files |
| `backend/app/security.py` | argon2 passwords, sessions, CSRF protection |
| `backend/app/api/` | One file per area: auth, admin, folders, sources, opml, articles, interests, images… |
| `backend/app/feeds/` | discovery, fetcher, parser, youtube, extract (full text), icons, geo (country and language), sanitize, scheduler |
| `backend/app/reading/` | matching (interests and muted words), presets (ready-made groups), tagging (suggested tags), dedupe (duplicates), query, edition and schedule (Editions) |
| `backend/app/ai/` | Configuration, providers (Ollama/OpenAI, Anthropic), AI filter, summaries |
| `backend/app/push/` | Web Push (VAPID, encryption), Firebase signals for the Android app and notification rules |
| `backend/app/i18n/` | Language of the server texts (errors, notifications, default names): `tk()`, `t()`, `tr()` and `en.py` with the English translations |
| `backend/app/hooks.py` | Hooks between the parts: new articles, Edition ready |
| `backend/tests/` | pytest, with fake feeds and sites: no calls to the Internet |
| `frontend/src/styles/` | `base.css` and `app.css` taken from the mockup |
| `frontend/src/lib/` | API client, state, generative covers, offline queue; `i18n.svelte.js` and `i18n/en.js` for the translations |
| `frontend/src/views/` | Today, Sources, Interests, Saved, Settings, Administration, Sign-in, First start, Invitation |
| `frontend/src/components/` | Card, Row, Reader, Sheet, Page (pages with an index), Confirm (the app's confirmations), TabBar, Chips, Toast |
| `frontend/src/sw.js` | Service worker |
| `frontend/public/icons/` | App icons, generated; `apple-touch-icon.png` (a single one) for iOS |
| `docs/img/logo.svg`, `frontend/scripts/icons.mjs` | The logo and the script that turns it into the icons of the web app, the PWA and the Android app (`npm run icons`) with Playwright's Chromium |
| `frontend/tests/`, `frontend/e2e/` | vitest (logic) and Playwright (browser test with the real server) |
| `frontend/screenshots/` | Documentation screenshots with made-up data (see [Development](development.md#screenshots)) |
| `Dockerfile` | Multi-stage build: PWA → Python dependencies → final image (non-root user, uid 1000) |
| `docker-compose.yml` | The installation example |
| `VERSION` | Version number (the only one: the server reads it, tests and workflows check it) |
| `CHANGELOG.md` | What's new in each version, also used for the release notes |
| `scripts/release.py` | New version (`bump`), check (`check`), release notes (`notes`) |
| `scripts/docs.py` | Documentation diagrams and docs checks |
| `.github/workflows/` | Tests, Docker image and release, screenshots, diagrams, Android app, shared standard (with branch cleanup) |
| `docs/en/`, `docs/it/`, `README.md`, `README.it.md` | Documentation in English and Italian; `docs/diagrams/` and `docs/img/` diagrams and images; `mockup/` prototype of the interface |

Choices:

- **No ORM**: SQL written by hand with Python's `sqlite3` module. With a single SQLite database and FTS5 search it's the most direct way, with fewer pieces to update.
- **Scheduler inside the server**: an asynchronous loop that every minute looks at which feeds need checking. No other container or process.
- **The built PWA is served by the same server** on port 8080.
- **Svelte 5 without routing libraries**: a few lines are enough to handle the addresses.
- **Times in the database in UTC seconds**; the API returns them in ISO 8601 and the PWA shows them in the device's time zone.

## Life of an article

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/article.en-dark.svg">
  <img alt="The scheduler picks the sources, downloads the feed once, extracts the text if needed, merges duplicates and for each user applies interests, muted words and AI: for you, in the News feed or muted; then notification and Edition" src="../img/diagrams/article.en-light.svg">
</picture>

## Database schema

Feed contents are **shared**: a feed followed by three users is downloaded once. Everything personal is in **per-user** tables. The schema grows with numbered migrations in `backend/app/migrations/`; the applied version is in `PRAGMA user_version`.

**Accounts**
- `users`: username (unique, case-insensitive), display name, password hash, administrator (and whether the provider group granted it, `admin_via_group`), disabled, preferences (JSON: theme and its dark and light variants, main or custom color, font, text size, News feed presets, opening preset and last filter used, merging of duplicates, Edition and times, AI method and description, summaries, important folders for notifications), avatar (small photo or initials color), created at, last sign-in
- `sessions`: token hash, user, created at, last use, expiry, device
- `user_identities`: OIDC provider accounts linked to a user (issuer, subject, email, username)
- `oidc_states`: sign-ins in progress towards the provider (state hash, PKCE verifier, nonce; 10 minutes, once only)
- `oidc_app_codes`: the codes with which the Android app opens the session after signing in from the phone's browser (2 minutes, once only)
- `invites`: token hash, type (`invite` or `reset`), note, created by, target user (reset only), expiry, used by, used at

**Sources**
- `feeds` (shared): url (unique), site, title, type (rss / youtube), etag, last_modified, interval, next check, last check, last success, last HTTP code, error message, consecutive errors, automatically found icon and when it was looked up
- `folders` (per user): name, color, position
- `subscriptions` (per user): user, feed, folder, custom name, chosen interval, added at, chosen icon (`auto`, `custom` with the image address, `none` for the initials)

**Articles**
- `articles` (shared): feed, guid, url, normalized url, title, author, excerpt, feed content, extracted full text, extraction status, image, video length, published at, downloaded at, duplicates cluster
- `articles_fts`: full-text index on title, author, excerpt and text, accent-insensitive
- `user_articles` (per user): read at, saved at. No row means unread
- `reading_log` (per user): the opened articles, one per article, with the source: used by the Profile statistics

**Interests**
- `interests` (per user): keyword, priority (high / medium / off)
- `muted_words` (per user): word
- `preset_groups` (shared): ready-made word groups, shipped with the app (`builtin`, they can only be hidden) or added by the administrator
- `word_groups` and `word_group_words` (per user): own word groups or ones copied from a ready-made group, off, on as an interest (with priority) or as a muter
- `tags` (per user): name, color, position, among the interests of the News feed Filters yes/no
- `source_tags` (per user, through the source): a source's tags with `origin` = `auto` (suggested), `user` (chosen) or `rejected` (suggested and removed: it doesn't come back)
- `user_matches` (per user): outcome of the rules on each article (interest or AI topic and priority, or muted; `source` says whether it comes from words or from AI; `group_id` the word group that found the article). Computed when articles arrive, when the user changes the rules and when AI rates new articles, so filters and counters are simple queries

**Second version**
- `edition_configs` (per user): the Editions, with name, active yes/no, rules (tags, folders, countries, word groups), schedule (daily, weekly, monthly), maximum number of items, period covered, which to pick first (`sort`), notification
- `editions` and `edition_items` (per user): the issues, with the Edition (`config_id`) and the number within it, time, items (with how many sources reported them) and sections, when it was first opened (the last 60 of each Edition are kept)
- `app_settings`: AI configuration (provider, address, model, key, daily limit, last error)
- `ai_usage`: requests and tokens per day
- `ai_matches` (per user): AI outcome per article, «not relevant» included, so each article is rated only once
- `article_summaries` (shared): three-point summary, one per language
- `ai_suggestion_cache` (shared): sources suggested by the AI and already checked, for 24 hours; `dismissed_suggestions` (per user): the ones marked «Not interested»
- `edition_stories` (per Edition): the newspaper stories written by the AI; the ones written ahead have no issue yet
- `push_subscriptions` (per device) and `push_sent` (items already notified)
- `app_devices` (phones with the Android app and notifications on, with the token's hash) and `app_queue` (the notifications they haven't collected yet, one day at most)

Rules:

- **Interests and muted words**: whole-word match on title, excerpt and categories, ignoring case and accents. For Italian, singular and plural are recognized by changing the last vowel («razzo» ↔ «razzi», «amica» ↔ «amiche»). "For you" = articles that match a high or medium interest; if they match more than one, the highest priority wins.
- **Duplicates**: on arrival, an article with the same normalized link, or with an almost identical title (at least 4 significant words and 75% in common) in another feed within 3 days, joins the same cluster. Filters are applied first, then for each story the first published article is shown, with "also on: …". Marking as read applies to the whole story. It can be turned off.
- **Visibility**: a user sees the articles of the feeds they follow and the ones they saved, even if they stopped following the source.
- **Search**: FTS5 on title, author and text (the extracted one too), plus the source's name. Every word must appear, also as the start of a word.
- **Outlets to add** (#93): `GET sources/search?q=` joins the feeds already on the server (who follows them is never returned) and the catalogue in `backend/app/feeds/catalog.json`, one entry per site, without the user's own feeds or private feeds (`feeds/private.py`: keys in the address, user and password, or a login).
- **Cleanup**: articles older than the period chosen in the panel (90 days, or `RETENTION_DAYS`) are deleted, except those saved by someone.

## API endpoints

All under `/api`; except `auth`, `invites` and `health` they require signing in. Errors always have the form `{"detail": "message"}`, in the language of the request (`X-Lang` header or `gf_lang` cookie; Italian otherwise).

| Area | Endpoints |
|---|---|
| Sign-in | `GET auth/state` · `POST auth/setup` · `POST auth/login` · `POST auth/logout` · `GET auth/oidc/start` · `GET auth/oidc/callback` · `POST auth/oidc/app` · `GET`/`DELETE me/identities[/{id}]` · `GET`/`PUT admin/oidc` · `POST admin/oidc/test` |
| Invitations | `GET invites/{token}` · `POST invites/{token}/accept` (password reset too) |
| Profile | `GET`/`PATCH me` · `POST me/password` · `GET me/sessions` · `DELETE me/sessions/{id}` · `PUT`/`DELETE me/avatar` · `GET avatars/{id}` · `PUT`/`DELETE me/font` · `GET me/font/file` · `GET me/stats?period=settimana` (or `mese`, `anno`, `sempre`) |
| Admin | `GET admin/users` · `PATCH`/`DELETE admin/users/{id}` · `POST admin/users/{id}/reset` · `GET`/`POST admin/invites` · `DELETE admin/invites/{id}` · `GET admin/status` · `GET`/`PATCH admin/settings` (instance settings) · `GET`/`PUT admin/defaults` (preferences of new users) |
| Folders | `GET`/`POST folders` · `PATCH`/`DELETE folders/{id}` |
| Sources | `POST sources/discover` · `GET sources/search` · `GET`/`POST sources` · `PATCH`/`DELETE sources/{id}` · `POST sources/{id}/refresh` · `POST sources/refresh` · `PUT sources/{id}/icon` · `POST sources/{id}/icon/refresh` |
| OPML | `POST opml/import` · `GET opml/export` |
| Articles | `GET articles` (filters `tutti`, `perte`, `nonletti`, `video`, `salvati`, folder, source, search, included keys `inc` and excluded `exc`, `unread`, day `day`, cursor) · `GET articles/calendar?month=` or `?year=` (days or months with saved articles, in the user's time zone) · `GET articles/calendar/years` · `GET articles/counts` · `POST articles/tally` (items and unread for several filters) · `GET articles/{id}` · `PUT`/`DELETE articles/{id}/read` · `PUT`/`DELETE articles/{id}/saved` · `POST articles/mark-read` · `POST articles/sync` |
| Interests | `GET interests` (with groups and ready-made groups) · `POST`/`PATCH`/`DELETE interests/keywords[/{id}]` · `POST`/`DELETE interests/muted[/{id}]` · `GET interests/preview` · `POST groups` · `PATCH`/`DELETE groups/{id}` |
| Tags | `GET`/`POST tags` · `PATCH`/`DELETE tags/{id}` · `PUT tags/order` · `POST tags/{id}/merge` · `PUT sources/{id}/tags` · `POST sources/{id}/tags/suggest` |
| Editions | `GET`/`POST edition-configs` · `PATCH`/`DELETE edition-configs/{id}` · `POST edition-configs/{id}/duplicate` · `PUT edition-configs/order` · `POST edition-configs/preview` · `GET editions/latest[?config=]` · `GET editions/today` (Today's Editions) · `GET`/`DELETE editions/{id}` · `POST editions` (put together now) |
| Admin (2) | `GET`/`POST admin/presets` · `PATCH`/`DELETE admin/presets/{id}` (ready-made groups) · `GET admin/feeds` · `PATCH admin/feeds/{id}` (feed country) |
| AI | `GET ai/status` · `GET`/`PUT admin/ai` · `POST admin/ai/test` · `POST articles/{id}/summary` · `POST suggestions` · `GET suggestions/{id}` · `POST suggestions/dismiss` |
| Notifications | `GET push/key` · `GET`/`POST`/`DELETE push/subscriptions` · `POST push/test` · `POST push/app` · `GET`/`DELETE push/app/{id}` · `POST push/app/check` (the phone, with its token) · `GET`/`PUT admin/fcm` · `POST admin/fcm/test` |
| Images | `GET img?u=…&s=…` (signed proxy) |
| System | `GET health` |

Outside `/api`: the PWA, `/manifest.webmanifest`, `/sw.js`, `/icons/*`. They must stay reachable behind a reverse proxy login too.

## Other choices

- **Protected first start**: creating the administrator needs a 10-character code written in the server log (`docker compose logs galactic-feed`). The code changes at every restart and after too many wrong attempts.
- **Invitations**: link valid for 48 hours, usable once. The same mechanism resets a user's password.
- **Sessions**: `gf_session` cookie, HttpOnly, SameSite=Lax, Secure behind HTTPS. With «Remember me» the cookie lasts 90 days (`REMEMBER_DAYS`); without it, it's a session cookie that disappears when the browser closes and the server closes the session after 12 hours without use (`SESSION_HOURS`). Both durations renew with use and the administrator changes them from the app (`app_settings` table, `instance.*` keys: GUI value → environment variable → default, see `backend/app/instance.py`). Requests that change data are accepted only from the same origin (`Sec-Fetch-Site` / `Origin` header). Limit on sign-in attempts.
- **Fetcher**: ETag and Last-Modified, 20 s timeout, at most 4 downloads in parallel, user agent `GalacticFeed/<version> (+PUBLIC_URL)`, respect for `Retry-After`, checks spaced out on errors down to one a day, clear error messages in Italian. The interval of a feed followed by several people is the shortest among those chosen.
- **Full text**: if the feed only gives an excerpt, the server extracts the text with trafilatura when the article arrives. The HTML is cleaned: no scripts, ads or comment links.
- **YouTube**: from the channel link or from `@name` the server works out the public feed.
- **Images**: they go through a signed proxy on the server, so the service worker can keep them offline. The type is recognized from the first bytes of the file (not from the site's header); only raster images are served, `.ico` too, never SVG.
- **Source icons**: the scheduler looks for the icon of new feeds and checks it again every 7 days (`feeds/icons.py`): the site page's `<link rel="icon">` and `apple-touch-icon` (first those of at least 96 px), then `/favicon.ico`, then `og:image`; for YouTube the channel's avatar. Each candidate is downloaded to check that it's an image. In the app they go through the proxy with `k=icon`, which the service worker keeps in a separate cache (`gf-icons`, 60 days). If missing or failing to load, the colored initials remain. The user can replace or turn it off for themselves from the source's card.
- **Look**: theme with its variants (`data-dark`: night, grey, black; `data-light`: neutral, paper; contrasts checked by `frontend/tests/look.test.js`), main color (eight colors with AA contrast checked by `frontend/tests/look.test.js`, or the system's `AccentColor`, of which the hue is kept with limited OKLCH chroma and lightness so it stays AA; Chromium always gives `#0075FF` and the Settings say so) and font are `data-*` attributes on `<html>` read by `styles/base.css`. They are applied before drawing the page from the copy in `localStorage`. The fonts on offer (`@fontsource` packages, OFL license) are included in the app; the service worker keeps the Latin characters for offline use.
- **Reader**: if the article has a main image, the first image of the text is removed when it comes before any word (it's almost always the same photo in another format).
- **Offline**: the interface is always cached; all saved articles and the last 300 read articles stay available. Actions done without a network go out when the connection comes back.
  - The service worker (`src/sw.js`) keeps a copy of every opened article (`gf-articles`) and its images (`gf-img-offline`), plus the last response for account, sources, counters and lists (`gf-api`, `gf-lists`): network first, the copy without a network.
  - An index in IndexedDB says which articles are saved and when they were read: beyond 300 read, the oldest are removed, with their images. Articles saved on another device are downloaded by themselves when the app opens.
  - Read and saved done without a network go into a queue in IndexedDB, sent to `POST articles/sync` when the network comes back, when the app reopens and every minute. Service worker background sync isn't used, since iPhone doesn't have it.
  - On sign-out, or if another account signs in, the copies and the queue are deleted from the device.
- **Editions** (`reading/edition.py`, `reading/schedule.py`): every user can have more than one. At each issue (in the user's time zone, or the instance's) the scheduler puts together a selection of the items published since the previous issue of the same Edition, with a limit that depends on the schedule (2, 8 or 32 days). Without rules the «for you» items and those reported by several sources, grouped by folder, and if there are fewer than 3, the latest of each source; with rules the items that match them (AND across different types, OR within the same type). With «The most important» `score()` decides: `3·log2(1 + sources) + 2 (high) or 1 (medium) + 1 (in the news for over 12 hours) − age`, where the sources are the user's in the same duplicate cluster and age takes away at most one point over the whole period; at most one item in five from the same source, as long as there are others. With «The most recent» the «for you» items come first, then the latest. Dates take daylight saving time and short months into account (the 31st becomes the last day). If the server was off at the scheduled time, the issue is put together as soon as it starts again. The Edition of earlier versions becomes «My Edition» (My Edition) on first use.
- **Word groups** (`api/groups.py`, `reading/presets.py`): the words of the groups that are on count as interests or muted words in `matching.py`; ready-made groups are added at start only if missing, so the administrator's changes stay.
- **Source tags** (`reading/tagging.py`): suggested when the source is added, or by the scheduler for those imported with OPML, from the ready-made groups that recur in recent titles and from the feed's frequent categories.
- **Country and language** (`feeds/geo.py`): language inferred from the words of the titles, otherwise the one declared by the feed or by the site's page; country from the catalogue of outlets, from the national domain (except those used as generic ones), from the region declared by the site's page (`<html lang>`, `og:locale`, read with the icon into `feeds.site_language`) or by the feed (`feeds.feed_language`) when the language matches the titles, last from the language when it's spoken almost only in one country. In this order: the user's choice (`subscriptions.country`), the administrator's correction (`feeds.country_admin`), the suggestion (`feeds.country`).
- **AI** (optional): configured by the administrator, local (Ollama or an OpenAI-compatible server) or cloud (Anthropic with the official SDK, or OpenAI), with a daily request limit. Every user chooses keywords, AI or both and describes their interests. The scheduler sends the model the articles of the last 48 hours in batches of 20, with a structured JSON answer; after an error it stops for 15 minutes. With Claude, low effort is used and, on the models that allow it, the server-side fallback if the model refuses a request. Summaries (three points) are written the first time a long article is opened, in the language of whoever opens it, and are shared by everyone who reads in that language; the topic of the AI filter is in the language of the user.
- **Notifications**: standard Web Push. VAPID keys created at the first start in `data/vapid.pem`; encrypted content (RFC 8291), so the browsers' push services can't read it. Only the addresses of the push services of Google, Mozilla, Apple and Microsoft are accepted. For each user: the «for you» items in the important folders, unread and never notified, in a single notification, at most one every 10 minutes; plus, optionally, the ready Edition. The unread count goes on the app icon (Badging API).
- **Local networks**: sources on the home network or on private addresses are forbidden by default; the administrator can allow them from the panel (or with `BLOCK_PRIVATE_NETWORKS=false`). The check applies to every request, redirects included, and the server connects to the address it has checked. Links in feeds must be `http` or `https`.
- **OIDC sign-in** (`oidc.py`, `api/oidc.py`): configuration in `app_settings` (`oidc.*`, client secret encrypted with `secretbox.py`). Authorization code flow with PKCE S256, `state` tied to the browser with a cookie, and `nonce`. The ID token is verified with PyJWT against the provider's JWKS keys (or with the client secret for HS256): signature, `iss`, `aud`, `azp`, `exp`, `iat`, `nonce`; never `none`. The user is found by linked identity, then by verified email or username (if allowed, and never towards an administrator: the local administrator stays a separate account), or created; the provider's groups can grant administrator permissions and remove only those they granted (`users.admin_via_group`; never the last administrator). OIDC sits alongside local accounts, it doesn't replace them. Password sign-in is turned off only with a linked administrator; `EMERGENCY_PASSWORD_LOGIN` and `python -m app.emergency` turn it back on.
- **Settings and Administration as pages**: they are sections of the app with their own address (`/impostazioni`, `/amministrazione`, `Page.svelte` component), wide on the computer with the index on the left. Confirmations use an app window (`Confirm.svelte`, `ask()` in `store.svelte.js`), not `window.confirm`, which some installed apps don't show.
- **Administration panel** (`frontend/src/views/Admin.svelte`, `admin/*` API): every instance setting from the GUI. `instance.py` resolves them in this order: value saved in `app_settings` (`instance.*`) → environment variable → default; it keeps a copy in memory renewed at every save, so they apply at once. Preferences for new users (`instance.user_defaults`) are copied into the account when it's created. Secrets (the AI key; then the OIDC client secret) are encrypted with a key derived from `data/secret.key` (`secretbox.py`) and the APIs never return them.

## Environment variables

The full list, with the defaults and which ones apply only at start, is in [Configuration](configuration.md#environment-variables). The tests check that the table and the variables read by the code match.
