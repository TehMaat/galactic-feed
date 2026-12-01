# L'app sul telefono

[English](../en/phone-app.md)

Galactic Feed è una PWA: si installa dal browser, senza store, e si apre a schermo intero come un'app. Per installarla serve l'indirizzo in **HTTPS** (vedi [Dietro un reverse proxy](reverse-proxy.md)).

<p align="center">
  <img src="../img/screenshot/it/accesso-telefono-dark.webp" width="260" alt="La schermata di accesso sul telefono, tema scuro">
  <img src="../img/screenshot/it/oggi-telefono-dark.webp" width="260" alt="Oggi sul telefono, tema scuro">
</p>

## iPhone e iPad (Safari)

1. Apri l'indirizzo in Safari ed entra con il tuo account.
2. Tocca il pulsante Condividi, poi **Aggiungi alla schermata Home**, poi **Aggiungi**.
3. Apri Galactic Feed dall'icona: si apre a schermo intero, come un'app.

L'icona è nera, nello stile delle icone Apple, e sta bene sia con la schermata Home chiara sia con quella scura.

Le notifiche su iPhone e iPad arrivano solo nell'app aggiunta alla schermata Home, con iOS 16.4 o successivo. L'app installata ha cookie separati da Safari: la prima volta si entra di nuovo.

## Android (Chrome)

Menu ⋮, poi **Installa app** o **Aggiungi a schermata Home**.

### App Android (prova)

C'è anche un'app Android vera, un APK costruito con Capacitor (#99). È ancora **di prova**: serve a capire se il guscio funziona bene sui telefoni, e per ora non ha le notifiche (per quelle resta la PWA).

1. Scarica l'APK: per ora è l'artifact «galactic-feed-apk» del workflow [App Android](https://github.com/TehMaat/galactic-feed/actions/workflows/android.yml) della pull request. Più avanti sarà nelle [release](https://github.com/TehMaat/galactic-feed/releases).
2. Aprilo dal telefono e consenti l'installazione da questa fonte quando Android lo chiede.
3. Al primo avvio scrivi l'indirizzo del server, lo stesso che apri nel browser (per esempio `https://notizie.example.org`), ed entra con il tuo account.

L'app carica l'interfaccia dal server: quando aggiorni l'immagine Docker si aggiorna anche lei, senza un APK nuovo. Disegna anche sotto la barra di stato, con le icone chiare o scure secondo il tema, e con **Colore del sistema** (Impostazioni → Aspetto) usa il colore di Material You del telefono (Android 12 e successivi). Se il server non risponde mostra **Segnale perso** (#141), con l'indirizzo del server, **Riprova** e **Cambia server**: riprova anche da sola, dopo 5, 10, 20 e poi ogni 30 secondi, e subito quando torna la rete. In **Impostazioni → Informazioni** trovi la versione dell'app, il server in uso e **Cambia server**.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../img/screenshot/it/app-segnale-perso-telefono-dark.webp">
    <img src="../img/screenshot/it/app-segnale-perso-telefono-light.webp" width="260" alt="La pagina Segnale perso dell'app Android, con l'indirizzo del server e i pulsanti Riprova e Cambia server">
  </picture>
</p>

Un APK nuovo si installa sopra quello vecchio, tenendo server e accesso, solo se è firmato con la stessa chiave. Se Android dice «App non installata», l'APK installato ha una firma diversa (per esempio uno di prova con la chiave di debug): togli quello vecchio e installa il nuovo.

## Computer (Chrome, Edge)

L'icona di installazione nella barra degli indirizzi.

## Aggiornamenti dell'app installata

Quello che cambia nell'app (schermate, pulsanti, correzioni) arriva da solo: l'app cerca la versione nuova quando la riapri e ogni ora mentre è aperta. Se la trova appena riaperta e non stai leggendo, si ricarica da sola; altrimenti in basso compare «È disponibile una nuova versione» con il pulsante **Aggiorna**. La versione in uso, e il pulsante **Cerca aggiornamenti**, sono in **Impostazioni → Informazioni**.

Solo **icona e nome** sulla schermata Home restano quelli del momento in cui hai aggiunto l'app, perché iOS li salva allora e non li ricontrolla: per vederli cambiati togli l'app dalla schermata Home e aggiungila di nuovo. Account e dati restano sul server.

## In background e offline

Su iPhone l'app non si aggiorna in background: le notizie le scarica sempre il server, e l'app le prende quando la apri. I salvati e gli ultimi 300 articoli letti restano leggibili anche offline. Quello che segni o salvi senza rete parte quando la rete torna, quando riapri l'app o al massimo entro un minuto.

All'uscita dall'account, o se entra un altro account sullo stesso dispositivo, le copie offline si cancellano.
