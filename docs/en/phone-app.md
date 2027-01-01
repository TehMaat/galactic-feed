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

The icon is the Galactic Feed logo, the same as in the browser and in the Android app.

On iPhone and iPad notifications arrive only in the app added to the Home screen, with iOS 16.4 or later. The installed app has cookies separate from Safari: the first time you sign in again.

## Android (Chrome)

Menu ⋮, then **Install app** or **Add to Home screen**.

### Android app

There is also a real Android app, an APK to install: it has native notifications, the Material You color and sign-in with the provider in the phone's browser. How to install it and what changes compared with the PWA is in [Android app](android-app.md).

## Computer (Chrome, Edge)

The install icon in the address bar.

## Updates of the installed app

What changes in the app (screens, buttons, fixes) arrives by itself: the app looks for the new version when you reopen it and every hour while it's open. If it finds it right after reopening and you aren't reading, it reloads by itself; otherwise «È disponibile una nuova versione» (A new version is available) appears at the bottom with the **Aggiorna** (Update) button. The version in use, and the **Cerca aggiornamenti** (Check for updates) button, are in **Impostazioni → Informazioni**.

Only the **icon and name** on the Home screen stay as they were when you added the app, because iOS saves them then and doesn't check them again: to see them changed, remove the app from the Home screen and add it again. Account and data stay on the server.

## In the background and offline

On iPhone the app doesn't update in the background: the server always downloads the news, and the app picks it up when you open it. Saved articles and the last 300 read articles stay readable offline too. What you mark or save without a network goes out when the network comes back, when you reopen the app or at most within a minute.

When you sign out, or if another account signs in on the same device, the offline copies are deleted.
