# Android app

[Italiano](../it/android-app.md)

A thin shell around the web interface: it loads it from your server, so when you update the Docker image the app updates too. A new APK is needed only when the native part changes.

- [PWA or app?](#pwa-or-app)
- [Installation](#installation)
- [Notifications](#notifications)
- [Immediate notifications](#immediate-notifications)
- [Signing in with the provider](#signing-in-with-the-provider)
- [If the server doesn't answer](#if-the-server-doesnt-answer)

## PWA or app?

| | PWA (Chrome) | Android app |
|---|---|---|
| Notifications | Immediate | About every 15 minutes, or [immediate](#immediate-notifications) with a Firebase project; off until you turn them on |
| Separate notification channels for news and Editions | No | Yes |
| Google services for notifications | Yes (the content is encrypted) | No, unless the administrator turns on the immediate ones |
| Material You color | No | Yes, from Android 12 |
| Updates | By itself | By itself; the APK by hand |

Both are fine, even together: in that case turn notifications on in only one, or they arrive twice.

## Installation

1. From the phone, download `galactic-feed-X.Y.Z.apk` from the latest [release](https://github.com/TehMaat/galactic-feed/releases). If a release doesn't have it, use the most recent one that does: the APK is there only when it's signed with the project's key.
2. Open it and allow installation from this source when Android asks. Android 7 or later is needed.
3. At the first start write the server's address, the same one you open in the browser (for example `https://news.example.org`), and sign in with your account.

A new APK installs over the old one, keeping server and sign-in. If Android says «App not installed», the installed one has a different signature, for example it was a test version: remove the old one and install the new one.

In **Settings → About** you find the app version, the server in use and **Change server**.

## Notifications

They are off until you turn on **Settings → Notifications → Notifications on this device**; Android 13 and later also ask for permission. The important categories and the notice for Editions are the same as in the PWA (see [Notifications](ai-editions-notifications.md#notifications)).

- The phone asks the server for news **about every 15 minutes**, even with the app closed and after a restart: it's the minimum Android allows. With battery saving it can take longer.
- News that arrived in the meantime becomes a single notification, without what you've already read elsewhere.
- **Sound, vibration and style** are chosen in Android, under **Apps → Galactic Feed → Notifications**, separately for «News for you» and «Editions». The number on the icon depends on the launcher: some only show a dot.
- Some phones close apps in the background: if notifications don't arrive, exclude Galactic Feed from battery optimization.

The phone receives a token that only serves to collect its notifications. Turning them off, signing out or changing server deletes it.

## Immediate notifications

With a Firebase project of the administrator's, free of charge, the server wakes the phones as soon as there is a notification. It's **off by default** and not needed to use the app: without it, the check every 15 minutes remains, and it goes on anyway for lost signals.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/android-push.en-dark.svg">
  <img alt="When there is news the server sends Firebase an empty signal; Firebase wakes the phone, which asks the server for the notifications and shows them" src="../img/diagrams/android-push.en-light.svg">
</picture>

The signal is empty: Google knows that the phone was woken and when, not what the notification says. It works for all the phones of the instance, without a different APK; the ones without Google services stay at 15 minutes.

<p align="center">
  <img src="../img/screenshot/en/notifiche-immediate-computer-light.webp" width="700" alt="The Immediate notifications page in Administration: the switch, off, and the two Firebase files to choose">
</p>

1. In the [Firebase console](https://console.firebase.google.com/) create a project; Google Analytics isn't needed.
2. Add an **Android** app with the package name `io.github.tehmaat.galacticfeed` and download `google-services.json`. Skip the other steps it suggests.
3. In **Project settings → Service accounts** press **Generate new private key** and download the file. It's a secret: whoever has it can use your Firebase project.
4. In Galactic Feed open **Administration → Immediate notifications**, choose the two files, press **Test the configuration** and turn the switch on.

Phones join by themselves at their next check, within about 15 minutes. The server must be able to reach `oauth2.googleapis.com` and `fcm.googleapis.com`. The key is stored encrypted; after uploading it you can delete the downloaded file.

## Signing in with the provider

With [OIDC sign-in](oidc-login.md) the «Sign in with …» button opens the phone's browser on top of the app: your existing logins and passkeys are there, and it also works with providers that refuse sign-in inside apps, like Google. When done you return to the app; if the browser doesn't reopen it by itself, tap **Open Galactic Feed**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/android-login.en-dark.svg">
  <img alt="The app opens the phone's browser with a challenge; after signing in at the provider the server returns to the app with a one-time code, which the app exchanges for the session together with its secret" src="../img/diagrams/android-login.en-light.svg">
</picture>

The code that returns to the app is valid for two minutes, once only, and only together with the secret the app created at the start: another app that intercepted it couldn't use it. No Galactic Feed session is left in the browser.

The administrator can turn it off in **Administration → Sign-in with OIDC → Sign in from the phone's browser**: sign-in then stays inside the app. This also happens by itself if the server is on `http://`.

## If the server doesn't answer

The app shows **Signal lost**, with the server's address, **Retry** and **Change server**. It also retries by itself, after 5, 10, 20 and then every 30 seconds, and right away when the network comes back.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../img/screenshot/it/app-segnale-perso-telefono-dark.webp">
    <img src="../img/screenshot/it/app-segnale-perso-telefono-light.webp" width="260" alt="The Android app's Signal lost page, with the server's address and the Retry and Change server buttons">
  </picture>
</p>

How to build the APK and how to create the key that signs it is in [Development](development.md#android-app).
