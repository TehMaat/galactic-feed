# App Android

[English](../en/android-app.md)

Un guscio leggero intorno all'interfaccia web: la carica dal tuo server, quindi quando aggiorni l'immagine Docker si aggiorna anche lei. Un APK nuovo serve solo quando cambia la parte nativa.

- [PWA o app?](#pwa-o-app)
- [Installazione](#installazione)
- [Notifiche](#notifiche)
- [Notifiche immediate](#notifiche-immediate)
- [Accesso con il provider](#accesso-con-il-provider)
- [Se il server non risponde](#se-il-server-non-risponde)

## PWA o app?

| | PWA (Chrome) | App Android |
|---|---|---|
| Notifiche | Immediate | Ogni 15 minuti circa, o [immediate](#notifiche-immediate) con un progetto Firebase; spente finché non le accendi |
| Canali di notifica separati per notizie ed Edizioni | No | Sì |
| Servizi di Google per le notifiche | Sì (il contenuto è cifrato) | No, a meno che l'amministratore non accenda quelle immediate |
| Colore di Material You | No | Sì, da Android 12 |
| Aggiornamenti | Da sola | Da sola; l'APK a mano |

Vanno bene tutte e due, anche insieme: in quel caso accendi le notifiche in una sola, o arrivano doppie.

## Installazione

1. Dal telefono scarica `galactic-feed-X.Y.Z.apk` dall'ultima [release](https://github.com/TehMaat/galactic-feed/releases). Se una release non ce l'ha, usa la più recente che ce l'ha: l'APK c'è solo quando è firmato con la chiave del progetto.
2. Aprilo e consenti l'installazione da questa fonte quando Android lo chiede. Serve Android 7 o successivo.
3. Al primo avvio scrivi l'indirizzo del server, lo stesso che apri nel browser (per esempio `https://notizie.example.org`), ed entra con il tuo account.

Un APK nuovo si installa sopra quello vecchio, tenendo server e accesso. Se Android dice «App non installata», quello installato ha una firma diversa, per esempio era una versione di prova: togli quello vecchio e installa il nuovo.

In **Impostazioni → Informazioni** trovi la versione dell'app, il server in uso e **Cambia server**.

## Notifiche

Sono spente finché non accendi **Impostazioni → Notifiche → Notifiche su questo dispositivo**; Android 13 e successivi chiedono anche il permesso. Le categorie importanti e l'avviso per le Edizioni sono gli stessi della PWA (vedi [Notifiche](ai-editions-notifications.md#notifiche)).

- Il telefono chiede al server le novità **ogni 15 minuti circa**, anche con l'app chiusa e dopo un riavvio: è il minimo che Android permette. Con il risparmio batteria può passare più tempo.
- Le notizie arrivate nel frattempo diventano una notifica sola, senza quelle che hai già letto altrove.
- **Suono, vibrazione e stile** si scelgono in Android, in **App → Galactic Feed → Notifiche**, a parte per «Notizie per te» ed «Edizioni». Il numero sull'icona dipende dal launcher: alcuni mostrano solo un puntino.
- Alcuni telefoni chiudono le app in background: se le notifiche non arrivano, togli Galactic Feed dall'ottimizzazione della batteria.

Il telefono riceve un token che serve solo a ritirare le sue notifiche. Spegnerle, uscire dall'account o cambiare server lo cancella.

## Notifiche immediate

Con un progetto Firebase dell'amministratore, gratuito, il server sveglia i telefoni appena c'è una notifica. È **spento di default** e non serve per usare l'app: senza, resta il controllo ogni 15 minuti, che continua comunque per i segnali persi.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/android-push.it-dark.svg">
  <img alt="Quando c'è una notizia il server manda a Firebase un segnale vuoto; Firebase sveglia il telefono, che chiede le notifiche al server e le mostra" src="../img/diagrams/android-push.it-light.svg">
</picture>

Il segnale è vuoto: Google sa che il telefono è stato svegliato e quando, non che cosa dice la notifica. Vale per tutti i telefoni dell'istanza, senza un APK diverso; quelli senza i servizi di Google restano sui 15 minuti.

<p align="center">
  <img src="../img/screenshot/it/notifiche-immediate-computer-light.webp" width="700" alt="La pagina Notifiche immediate in Amministrazione: l'interruttore, spento, e i due file di Firebase da scegliere">
</p>

1. Nella [console di Firebase](https://console.firebase.google.com/) crea un progetto; Google Analytics non serve.
2. Aggiungi un'app **Android** con il nome di pacchetto `io.github.tehmaat.galacticfeed` e scarica `google-services.json`. Gli altri passaggi che propone si saltano.
3. In **Impostazioni progetto → Account di servizio** premi **Genera nuova chiave privata** e scarica il file. È un segreto: chi ce l'ha può usare il tuo progetto Firebase.
4. In Galactic Feed apri **Amministrazione → Notifiche immediate**, scegli i due file, premi **Prova la configurazione** e accendi l'interruttore.

I telefoni si aggiungono da soli al controllo successivo, entro 15 minuti circa. Il server deve poter raggiungere `oauth2.googleapis.com` e `fcm.googleapis.com`. La chiave è salvata cifrata; dopo averla caricata puoi cancellare il file scaricato.

## Accesso con il provider

Con l'[accesso con OIDC](oidc-login.md) il pulsante «Entra con …» apre il browser del telefono sopra l'app: ci trovi gli accessi già fatti e le passkey, e funziona anche con i provider che rifiutano l'accesso dentro le app, come Google. Finito l'accesso si torna nell'app; se il browser non la riapre da solo, tocca **Apri Galactic Feed**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/android-login.it-dark.svg">
  <img alt="L'app apre il browser del telefono con una sfida; dopo il login dal provider il server torna all'app con un codice monouso, che l'app scambia con la sessione insieme al suo segreto" src="../img/diagrams/android-login.it-light.svg">
</picture>

Il codice che torna nell'app vale due minuti, una volta sola, e solo insieme al segreto che l'app ha creato all'inizio: un'altra app che lo intercettasse non potrebbe usarlo. Nel browser non resta nessuna sessione di Galactic Feed.

L'amministratore può spegnerlo in **Amministrazione → Accesso con OIDC → Entra dal browser del telefono**: l'accesso resta allora dentro l'app. Succede da solo anche se il server è in `http://`.

## Se il server non risponde

L'app mostra **Segnale perso**, con l'indirizzo del server, **Riprova** e **Cambia server**. Riprova anche da sola, dopo 5, 10, 20 e poi ogni 30 secondi, e subito quando torna la rete.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../img/screenshot/it/app-segnale-perso-telefono-dark.webp">
    <img src="../img/screenshot/it/app-segnale-perso-telefono-light.webp" width="260" alt="La pagina Segnale perso dell'app Android, con l'indirizzo del server e i pulsanti Riprova e Cambia server">
  </picture>
</p>

Come si costruisce l'APK e come si crea la chiave per firmarlo è in [Sviluppo](development.md#app-android).
