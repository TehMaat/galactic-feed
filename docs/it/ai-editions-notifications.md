# AI, Edizioni e notifiche

[English](../en/ai-editions-notifications.md)

Sono tutte facoltative e si accendono dalle Impostazioni. Senza nessuna delle tre, Galactic Feed è un lettore di feed con filtri a parole chiave.

- [Edizioni](#edizioni)
- [AI](#ai)
- [Notifiche](#notifiche)

## Edizioni

Un'Edizione è una selezione di notizie in stile giornale, composta dal server agli orari che scegli. In **Oggi**, in alto, c'è l'ultima uscita di ogni Edizione accesa, con quante notizie ha; si apre con un tocco, come un articolo. Sotto c'è il Notiziario.

<p align="center">
  <img src="../img/screenshot/it/edizione-telefono-light.webp" width="300" alt="L'Edizione «Il Mattino» aperta sul telefono: fonti, notizie nuove, scelte, e la notizia in primo piano">
</p>

In **Impostazioni → Edizioni** crei una o più Edizioni, ognuna con nome, regole e uscite proprie:

- **Quando**: ogni giorno, in alcuni giorni della settimana (per esempio il lunedì) o una volta al mese (il giorno 1, l'ultimo giorno, il primo lunedì…), a uno o più orari, nel tuo fuso orario.
- **Cosa**: senza regole, le notizie per te e quelle di cui parlano più fonti. Con le regole (tag delle fonti, cartelle, nazioni, gruppi di parole) solo quelle che le rispettano: per esempio «Politica · Italia» con #Politica e Italia, o «Videogiochi» del venerdì con il gruppo Videogiochi.
- **Scegli prima**: **Le più importanti** (predefinito) o **Le più recenti**. Con la prima ogni notizia ha un punteggio: conta soprattutto quante delle tue fonti ne parlano, poi se è per te (di più con priorità alta) e se se ne parla da più di 12 ore; a parità, la più recente. Dalla stessa fonte ne entra al massimo una su cinque, finché ce ne sono di altre, e una notizia ripresa da più fonti entra una volta sola. Con la seconda entrano prima le notizie per te (solo quelle, senza regole), poi le ultime arrivate.
- Accanto a ogni notizia dell'uscita c'è il motivo: «su 5 fonti», «per te».
- L'anteprima dice quante notizie avrebbe adesso; il numero massimo e il periodo coperto si scelgono per ogni Edizione.
- **Componi adesso** prepara subito un'uscita con le notizie arrivate dall'ultima.

Se il server era spento all'orario, l'uscita si compone appena riparte. Di ogni Edizione si tengono le ultime 60 uscite.

### L'Edizione come giornale

Di default un'Edizione è un elenco di card. Con **Come si legge → Giornale**, nella scheda dell'Edizione, diventa una pagina di giornale: testata, apertura, sezioni per cartella e «In breve». Ogni notizia è un pezzo solo, con in fondo le fonti: un tocco apre l'articolo di ognuna. La scelta vale subito, anche per l'ultima uscita.

<p align="center">
  <img src="../img/screenshot/it/giornale-computer-light.webp" width="700" alt="L'Edizione «Il Mattino» come giornale sul computer: testata, apertura e una seconda notizia accanto">
</p>

- **Con l'AI** ogni pezzo unisce quello che scrivono tutte le tue fonti (fino a 6), e dice dove non concordano. L'immagine è la più grande tra quelle degli articoli. Come ogni testo scritto da un modello può contenere errori: per le cose importanti apri gli articoli.
- **Senza AI** i pezzi sono i sommari dell'articolo principale, con accanto le altre fonti. Lo stesso succede quando finisce il tetto giornaliero.
- **Costo**: una richiesta per l'apertura, una per ognuna delle 8 notizie successive e una ogni 10 notizie «in breve». Un'uscita da 30 notizie costa quindi 12 richieste, che contano nel tetto giornaliero; rileggerla non costa. Con un servizio cloud i testi degli articoli vengono inviati al servizio.
- **In anticipo**: i pezzi si cominciano a scrivere prima dell'orario, di default 60 minuti; l'amministratore lo cambia in **Amministrazione → AI → Edizione come giornale**. Un servizio cloud comincia al massimo 15 minuti prima.
- **Modelli locali lenti**: l'Edizione esce comunque all'orario. I pezzi che mancano mostrano il sommario e si completano appena pronti, anche mentre la leggi. Il server scrive un pezzo alla volta e aspetta fino a 15 minuti per ognuno. Su un computer senza scheda grafica un'uscita può richiedere da qualche minuto a più di mezz'ora: scegli meno notizie o più anticipo. A Ollama il server chiede un contesto di 8192 token; per testi scorrevoli in italiano prova prima un modello da almeno 7-8 miliardi di parametri.

## AI

L'AI sceglie le notizie in base a una descrizione libera dei tuoi interessi e scrive riassunti in tre punti. La configura l'amministratore in **Amministrazione → AI**:

- **Locale**: [Ollama](https://ollama.com) su un computer della tua rete, o un altro server compatibile con l'API di OpenAI. Scrivi l'indirizzo con `/v1` in fondo (per esempio `http://192.0.2.20:11434/v1`) e il nome del modello (quello che vedi con `ollama list`). I testi non escono da casa; su un Raspberry Pi è molto lento, meglio un PC.
- **Cloud**: Anthropic (Claude) oppure OpenAI, con la chiave API del servizio, salvata cifrata. Il modello predefinito per Claude è `claude-opus-5-5`; per scegliere e riassumere notizie basta `claude-haiku-5-5`, che costa molto meno. Si paga a consumo e titoli e testi degli articoli vengono inviati al servizio.
- Il **tetto di richieste al giorno** limita la spesa; **Prova il collegamento** dice subito se qualcosa non va. Dopo un errore il server si ferma 15 minuti prima di riprovare.

Poi ogni utente, negli **Interessi**, sceglie tra parole chiave, AI o entrambi, descrive cosa gli interessa e può accendere i riassunti automatici. Il server manda al modello gli articoli delle ultime 48 ore a lotti di 20; ogni articolo si valuta una volta sola. I riassunti e il tema degli articoli pertinenti si scrivono nella lingua in cui leggi: un riassunto già scritto vale per tutti quelli che leggono in quella lingua, e un articolo letto in tutte e due le lingue costa una richiesta per lingua.

### Consigli di fonti

Con i consigli accesi, in **Aggiungi una fonte → Chiedi all'AI** scegli una categoria (i tuoi gruppi di parole, prima quelli accesi) o scrivi un argomento, e l'AI ti propone siti e canali YouTube. Ci si arriva anche da **Interessi**, sotto ogni gruppo acceso, e da **Fonti** quando è vuota. **Segui** aggiunge la fonte con il tag della categoria; **Non mi interessa** la toglie dai consigli per sempre, solo per te.

Sono **spenti di default**, perché con un servizio cloud ogni ricerca si paga. L'amministratore li accende in **Amministrazione → AI → Consigli di fonti** e sceglie quante ricerche web si possono fare per ogni domanda (5 di default).

- **Ricerca web**: con Anthropic e OpenAI la fa il fornitore, e costa circa 10 dollari ogni 1.000 ricerche, oltre ai token. Un modello locale (Ollama) non va su internet: propone i siti che conosce, e l'app lo dice. Un servizio compatibile con OpenAI deve offrire l'API Responses con lo strumento `web_search`.
- **Controllo**: degli indirizzi dell'AI il server non si fida. Ognuno viene aperto e si scarta se non ha un feed, se è fermo da più di 60 giorni, se i suoi articoli non parlano dell'argomento o se lo segui già. Un indirizzo della rete locale non viene mai aperto, nemmeno quando le fonti di casa sono permesse.
- **Lingua**: si cercano fonti nella lingua dell'interfaccia; **Anche fonti in inglese** le aggiunge.
- **Tetto**: ogni domanda conta come una richiesta più una per ogni ricerca web. La stessa domanda entro 24 ore riusa i risultati e non costa.
- **Privacy**: al fornitore va l'argomento con le parole del gruppo, non le fonti che segui.

## Notifiche

In **Impostazioni → Notifiche** si accendono per ogni dispositivo. Poi scegli le categorie importanti (le cartelle): ti avviso quando arriva una notizia per te, al massimo una volta ogni 10 minuti, e, se vuoi, quando è pronta un'Edizione. Sull'icona dell'app compare il numero di non letti.

- Su iPhone e iPad le notifiche arrivano solo nell'app aggiunta alla schermata Home (iOS 16.4 o successivo), e serve HTTPS (vedi [L'app sul telefono](phone-app.md)).
- Il server deve poter raggiungere i servizi push dei browser (Google, Mozilla, Apple, Microsoft) su Internet. Il contenuto delle notifiche è cifrato: quei servizi non lo leggono.
- L'[app Android](android-app.md#notifiche) fa da sola: chiede le novità al server ogni 15 minuti circa, senza servizi push. Con un progetto Firebase possono essere [immediate](android-app.md#notifiche-immediate).
- La chiave delle notifiche è `vapid.pem` nella cartella dei dati: se la perdi, ogni dispositivo deve riaccenderle.
