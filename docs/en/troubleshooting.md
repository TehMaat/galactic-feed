# Troubleshooting

[Italiano](../it/troubleshooting.md)

First of all look at the log:

```bash
docker compose logs --tail 100 galactic-feed
```

and at **Amministrazione → Stato del sistema** (Administration → System status), which shows version, last feed check and recent errors. With `LOG_LEVEL: "debug"` the log says more (then set it back to `info`). The interface and the log messages are in Italian for now: the quotes below show them in Italian, with a translation.

## Installation and start

**I can't find the first-start code.** It's in the log, in a «Galactic Feed · primo avvio» box. It changes at every restart and after too many wrong attempts: always use the latest. If an account already exists, the code is gone: sign in with that account.

**The container stops at once and the log talks about permissions.** You are using a folder (`./data:/data`) that doesn't belong to the container's user. The log writes the right command; usually it's `sudo chown -R 1000:1000 data`.

## Sign-in

**After signing in I'm back on the sign-in page, or actions say «Richiesta rifiutata: arriva da un sito diverso da Galactic Feed» (request refused: it comes from a site other than Galactic Feed).** `PUBLIC_URL` isn't the address you use in the browser (watch out for `http`/`https` and the port), or the proxy doesn't pass `Host` and `X-Forwarded-Proto`. See [Behind a reverse proxy](reverse-proxy.md).

**«Troppi tentativi» (too many attempts).** The limit on sign-in attempts counts per address. If everyone appears to come from the same address (the proxy's), the proxy doesn't pass `X-Forwarded-For` or `FORWARDED_ALLOW_IPS` doesn't accept it.

**I lost the administrator's password.** Another administrator can create a new-password link for you from **Amministrazione → Utenti e inviti**. If there is nobody: `docker compose exec galactic-feed python -m app.emergency --reset <username>` prints the link.

**The OIDC provider doesn't answer and password sign-in is off.** See [Emergency access](oidc-login.md#emergency-access).

## Sources

**«Non riesco ad aggiungere questa fonte» (I can't add this source).** The message says why: address without a feed, site that blocks automated programs, invalid certificate… Try the direct address of the feed (often `/feed`, `/rss` or `/atom.xml`).

**A source on the home network is refused.** The administrator has forbidden private addresses (**Amministrazione → Fonti e archivio**, or `BLOCK_PRIVATE_NETWORKS=true`).

**A source doesn't update any more.** The error appears in Fonti (Sources); after repeated errors the server spaces out the checks down to one a day. From the source's card you can force a check.

**I only see the excerpt of the articles.** The site doesn't put the text in the feed and doesn't let its pages be read (paywall or blocks). You can hide these articles in **Impostazioni → Lettura** (Settings → Reading).

## Installed app and notifications

**On iPhone «Aggiungi alla schermata Home» (Add to Home Screen) doesn't appear or the app doesn't install.** You need HTTPS and Safari. If the proxy asks for a login, leave `/manifest.webmanifest`, `/sw.js` and `/icons/*` open ([Behind a reverse proxy](reverse-proxy.md#if-the-proxy-asks-for-a-login)).

**The installed app doesn't show what's new.** Open **Impostazioni → Informazioni → Cerca aggiornamenti** (Settings → About → Check for updates). Icon and name on the iOS Home screen change only by removing and adding the app again.

**Notifications don't arrive.** On iPhone you need iOS 16.4 or later and the app added to the Home screen. The server must reach the browsers' push services on the Internet. If you restored the data without `vapid.pem`, turn notifications on again on every device. **Impostazioni → Notifiche** (Settings → Notifications) has a test.

## AI

**«Prova il collegamento» (Test the connection) fails.** With Ollama the address must end with `/v1` and be reachable from the container (not `localhost`, which inside the container is the container itself). With a cloud service check the key and the model name.

**AI stopped picking.** Probably the daily request limit has been reached, or the service gave an error: after an error the server waits 15 minutes. The last error is in **Amministrazione → AI**.

## Still nothing?

Open an [issue](https://github.com/TehMaat/galactic-feed/issues) with the version (in **Impostazioni → Informazioni**), what you did and the log lines. Before pasting them remove addresses, names and keys.
