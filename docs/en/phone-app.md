# The app on your phone

[Italiano](../it/phone-app.md)

Galactic Feed is a PWA: it installs from the browser, without a store, and opens full screen like an app. To install it the address must be **HTTPS** (see [Behind a reverse proxy](reverse-proxy.md)). The interface is in Italian for now.

<p align="center">
  <img src="../img/screenshot/it/accesso-telefono-dark.webp" width="260" alt="The sign-in screen on the phone, dark theme">
  <img src="../img/screenshot/it/oggi-telefono-dark.webp" width="260" alt="Today on the phone, dark theme">
</p>

## iPhone and iPad (Safari)

1. Open the address in Safari and sign in with your account.
2. Tap the Share button, then **Add to Home Screen**, then **Add**.
3. Open Galactic Feed from the icon: it opens full screen, like an app.

The icon is black, in the style of Apple's icons, and looks good with both a light and a dark Home screen.

On iPhone and iPad notifications arrive only in the app added to the Home screen, with iOS 16.4 or later. The installed app has cookies separate from Safari: the first time you sign in again.

## Android (Chrome)

Menu ⋮, then **Install app** or **Add to Home screen**.

### Android app (test)

There is also a real Android app, an APK built with Capacitor (#99). It's still a **test**: it serves to find out whether the shell works well on phones, and for now it has no notifications (for those the PWA remains).

1. Download the APK: for now it's the «galactic-feed-apk» artifact of the pull request's [Android app](https://github.com/TehMaat/galactic-feed/actions/workflows/android.yml) workflow. Later it will be in the [releases](https://github.com/TehMaat/galactic-feed/releases).
2. Open it from the phone and allow installation from this source when Android asks.
3. At the first start write the server's address, the same one you open in the browser (for example `https://news.example.org`), and sign in with your account.

The app loads the interface from the server: when you update the Docker image it updates too, without a new APK. It also draws under the status bar, with light or dark icons depending on the theme, and with **Colore del sistema** (System color, Impostazioni → Aspetto) it uses the phone's Material You color (Android 12 and later). If the server doesn't answer it shows **Signal lost** (#141), with the server's address, **Retry** and **Change server**: it also retries by itself, after 5, 10, 20 and then every 30 seconds, and right away when the network comes back. In **Impostazioni → Informazioni** (Settings → About) you find the app version, the server in use and **Cambia server**.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../img/screenshot/it/app-segnale-perso-telefono-dark.webp">
    <img src="../img/screenshot/it/app-segnale-perso-telefono-light.webp" width="260" alt="The Android app's Signal lost page, with the server's address and the Retry and Change server buttons">
  </picture>
</p>

A new APK installs over the old one, keeping server and sign-in, only if it is signed with the same key. If Android says «App not installed», the installed APK has a different signature (for example a test one with the debug key): remove the old one and install the new one.

## Computer (Chrome, Edge)

The install icon in the address bar.

## Updates of the installed app

What changes in the app (screens, buttons, fixes) arrives by itself: the app looks for the new version when you reopen it and every hour while it's open. If it finds it right after reopening and you aren't reading, it reloads by itself; otherwise «È disponibile una nuova versione» (A new version is available) appears at the bottom with the **Aggiorna** (Update) button. The version in use, and the **Cerca aggiornamenti** (Check for updates) button, are in **Impostazioni → Informazioni**.

Only the **icon and name** on the Home screen stay as they were when you added the app, because iOS saves them then and doesn't check them again: to see them changed, remove the app from the Home screen and add it again. Account and data stay on the server.

## In the background and offline

On iPhone the app doesn't update in the background: the server always downloads the news, and the app picks it up when you open it. Saved articles and the last 300 read articles stay readable offline too. What you mark or save without a network goes out when the network comes back, when you reopen the app or at most within a minute.

When you sign out, or if another account signs in on the same device, the offline copies are deleted.
