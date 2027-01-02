# Changelog

Every version of Galactic Feed, newest first. Versions follow [semver](https://semver.org): `MAJOR.MINOR.PATCH`. While the version starts with `0.` the app is young: new features come with minor versions, fixes with patch versions.

To upgrade, pull the new image: database changes apply by themselves at start. Before moving to a new minor version, make a copy of the `/data` volume (see [Aggiornare e backup](docs/it/upgrade-and-backup.md)). Entries up to 0.19.0 are in Italian.

## [Unreleased]

## [0.38.0] - 2027-01-01

### New

- The Android app now uses Capacitor 9, the latest version of the library it is built on (#186).

### Upgrade notes

- The Android app now needs Android 8 or later: on Android 7 keep the version you have, or use the web app in the browser (#186).
- The example `docker-compose.yml` now uses `:0.38`: if you have `:0.37`, change the number to get the new features (with `:0.37` you only get the fixes of 0.37).

## [0.37.3] - 2027-01-01

### Fixed

- Updated the built-in fonts to their latest release (Fontsource 6): more symbols (such as ‰, ≈ or →, depending on the font) now use the font you chose instead of a system one (#185).

## [0.37.2] - 2027-01-01

### Fixed

- The app is now built with Node 26: Node 22 stops receiving updates in April 2027. Nothing changes in how the app works (#184).
- Updated dependencies (#177, #178, #179).

## [0.37.1] - 2026-12-31

### Fixed

- **The app no longer gets stuck when a tag and a word group have the same name**, for example «Technology»: pages stayed empty and Sources showed 0 sources, although nothing was lost (#169).

## [0.37.0] - 2026-12-31

### New

- **Android app: immediate notifications**, with your own free Firebase project. Add its two files in **Administration → Immediate notifications** and turn the switch on: the server wakes the phones with an empty signal, so Google never sees what a notification says. Off by default; the check every 15 minutes stays as a fallback. The same APK works with any server (#101).

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.37`: if you have `:0.36`, change the number to get the new features (with `:0.36` you only get the fixes of 0.36).

## [0.36.0] - 2026-12-31

### New

- **Android app: notifications.** Turn them on in **Settings → Notifications** inside the app: the phone checks your server about every 15 minutes, even with the app closed, with separate Android channels for news and Editions. Off by default (#99).
- **Android app: sign in from the phone's browser** when you use an OIDC provider, with the logins and passkeys you already have there. Administrators can turn it off in **Administration → Sign-in with OIDC** (#99).
- **The APK is attached to releases** when the project's signing key is set up; see the new «Android app» page in the docs (#99).

### Upgrade notes

- If you installed a test APK of the Android app, remove it once before installing the one from a release: the signature is different.
- The example `docker-compose.yml` now uses `:0.36`: if you have `:0.35`, change the number to get the new features (with `:0.35` you only get the fixes of 0.35).

## [0.35.0] - 2026-12-31

### New

- **Edition as a newspaper**: in an Edition's sheet, **How it reads → Newspaper** turns it into a page with a masthead, a lead story, sections and «In brief». With AI set up, each story combines what all your sources report and says where they don't agree; without AI it shows the sources' summaries. Editions stay a list until you change them (#92).
- Stories are written ahead of the scheduled time (60 minutes by default, set in **Administration → AI**), and whatever a slow local model hasn't finished is completed after the Edition is out (#92).

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.35`: if you have `:0.34`, change the number to get the new features (with `:0.34` you only get the fixes of 0.34).

## [0.34.0] - 2026-12-31

### New

- **Source suggestions with AI**: in **Add a source → Ask AI**, pick a category or write a topic and get sites and YouTube channels to follow. With Anthropic or OpenAI the AI searches the web; a local model (Ollama) suggests the sites it knows. The server opens every suggestion and only shows the ones that have a feed, are active and cover the topic. Off by default: the administrator turns it on in **Administration → AI**, and chooses how many web searches each question may run (#47).

### Fixed

- With private addresses blocked (the default since 0.29.0), a source found through a relative link or a redirect was saved with the site's IP address instead of its name, and often stopped working (#163).

### Upgrade notes

- If a source shows a number like `203.0.113.7` in its address instead of the site's name, remove it and add it again: it was saved by the problem fixed above.
- The example `docker-compose.yml` now uses `:0.34`: if you have `:0.33`, change the number to get the new features (with `:0.33` you only get the fixes of 0.33).

## [0.33.0] - 2026-12-31

### New

- **Your own font** (#98): in Settings → Look you can upload a `.woff2`, `.ttf` or `.otf` file (2 MB at most) and use it in the interface, in articles or in both, with two switches. Only you see it, on all your devices and offline too. The administrator can turn the feature off for everyone in Administration → Users and invitations (on by default).

### Upgrade notes

- Uploaded fonts are saved in `/data/fonts`, so they are part of the usual backup of `/data`.
- The example `docker-compose.yml` now uses `:0.33`: if you have `:0.32`, change the number to get the new features (with `:0.32` you only get the fixes of 0.32).

## [0.32.0] - 2026-12-31

### New
- **One card for the same story** (#71): when several of your sources report the same news, the card shows the icons of all of them instead of one source's icon and name. Open it and choose at the top which source to read. On by default; turn it off in **Interests → Rules → All sources on the card**. Administrators can set the default for new users.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.32`: if you have `:0.31`, change the number to get the new features (with `:0.31` you only get the fixes of 0.31).

## [0.31.0] - 2026-12-31

### New
- **New icon** (#154): the browser, the installed app, the Android app and its start screen now all use the Galactic Feed logo, the same one as in the README. The mark next to the name in the app matches it too.

### Upgrade notes
- iPhone and iPad keep the icon from the moment you added the app: to see the new one, remove the app from the Home screen and add it again. Your account and data stay on the server.
- The example `docker-compose.yml` now uses `:0.31`: if you have `:0.30`, change the number to get the new features (with `:0.30` you only get the fixes of 0.30).

## [0.30.0] - 2026-12-30

### New
- **Editions pick the most important news** (#91): every item gets a score based on how many of your sources report it, whether it's for you and how long it stays in the news, instead of just the latest ones. At most one item in five comes from the same source, as long as there are others. Next to each item you see why it's there («in 5 sources», «for you»). In each Edition, **Pick first** switches between **The most important** (default) and **The most recent**, the previous behaviour.
- **Four more fonts** (#97) in **Settings → Look**: Lora (a serif for headings and articles), Google Sans, Roboto and Noto Sans. They are included in the app and work offline.
- **The computer layout starts at 1024 px** (#58) instead of 1100: laptops with an enlarged display and windows that aren't full screen now get the top bar and the article next to the list.

### Fixed
- **Article on the computer** no longer shows up in the settings where it has no effect, on phones, tablets and narrow windows (#58).
- The top bar fits in windows narrower than 1400 px: before, Administration and the avatar could end up off screen (#58).

### Upgrade notes
- Your Editions switch to **The most important** by themselves, starting from the next issue. To go back, open the Edition in **Settings → Editions** and choose **Pick first → The most recent**. Editions without rules now also include news reported by several sources, not only the news for you.
- The example `docker-compose.yml` now uses `:0.30`: if you have `:0.29`, change the number to get the new features (with `:0.29` you only get the fixes of 0.29).

## [0.29.2] - 2026-12-22

### Fixed
- On a computer, with **Article on the computer** set to **Full page**, the open article has a solid background again: the list underneath no longer shows through the text (#156).

## [0.29.1] - 2026-12-17

### New
- **Android app: «Signal lost» page** (#141): when the server doesn't answer, the app shows a page in its own style, with the starry sky, the server's address, **Retry** and **Change server**, instead of Android's box with a technical error. It also retries by itself (after 5, 10, 20, then every 30 seconds) and right away when the network comes back. In Italian or English, following the phone's language.

## [0.29.0] - 2026-12-13

### New
- **Security hardening** (review of the server, #security): sources on the home network or on private addresses are refused by default (`BLOCK_PRIVATE_NETWORKS` is now `true`). The server connects to the address it has checked, so a name can't point elsewhere between the check and the connection.
- **Content Security Policy** on the app's pages: the app only loads scripts, images and styles from its own server.
- **Interactive API documentation is off by default**: turn it on with `API_DOCS=true`.

### Fixed
- Article and site links in feeds must be `http` or `https`: a `javascript:` or `data:` link can no longer be opened from the reader.
- Sign-in limits are per address-and-user pair, so wrong passwords from one address no longer lock the real owner out from another; there is also a higher limit per address and per user against distributed guessing.
- The first-start code is 10 characters long (letters and digits without the confusable ones) instead of 6 digits; it is accepted with spaces, dashes or lower case.
- The OPML import uses a parser that refuses external entities and oversized XML.
- Image addresses are signed with their own key, separate from the one that protects stored secrets.
- The Android app no longer lets the system back up its data, which includes the sign-in session.

### Upgrade notes
- Sources on the home network are now refused unless the administrator sets `BLOCK_PRIVATE_NETWORKS=false` (or allows them in **Administration**).
- `FORWARDED_ALLOW_IPS` defaults to `127.0.0.1`. If the reverse proxy runs in another container, set it to the proxy's address (see [Behind a reverse proxy](docs/en/reverse-proxy.md)); otherwise every visitor looks like the proxy and the sign-in limits are shared.
- Give the first-start code a new look: the new one is printed in the log at the next start if no account exists yet.
- The example `docker-compose.yml` now uses `:0.29`: if you have `:0.28`, change the number to get the new features (with `:0.28` you only get the fixes of 0.28).

## [0.28.0] - 2026-12-02

### New
- **AI in your language** (#146): automatic summaries and the topic the AI gives to relevant articles are written in the language you read in. Summaries already written stay in Italian for whoever reads in Italian; reading in English asks the AI for a new summary, one more request per article.

### Upgrade notes
- The database gets a new migration (summaries by language), applied by itself at start.
- The example `docker-compose.yml` uses the 0.28 series: change the image number to `0.28` to get it ([Upgrading and backup](docs/en/upgrade-and-backup.md)).

## [0.27.0] - 2026-12-01

### New
- **Interface in English** (#116): choose Italian or English in **Settings → Look → Language**; the page reloads in the new language. The first time you sign in the app uses your browser's language, and the choice applies on all your devices. Messages from the server, notifications, default names and Edition times follow it too. Before signing in, the app uses the language of the last time on that device, or the browser's.
- Documentation screenshots in English too, with made-up English data; the English docs no longer show Italian names in brackets.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.27`: if you have `:0.26`, change the number to get the new features (with `:0.26` you only get the fixes of 0.26).

## [0.26.2] - 2026-12-01

### New
- The server is ready for English too (#116): error messages, source errors, notifications, the default names of Editions and ready-made word groups, and the Edition schedules («every day at 07:30») follow the language of whoever reads them. Nothing changes yet: everything stays in Italian until the language can be chosen in the Settings.

## [0.26.1] - 2026-12-01

### Fixed
- **Sources get the right country more often** (#137): the country now comes first from the catalogue of outlets, then from the domain (no longer from domains used as generic ones, like .tv, .fm or .st), then from the language declared by the site's page. A feed that declares «en-US» but writes in Italian no longer ends up in the United States, and Spanish, Portuguese, French or German alone no longer mean Spain, Portugal, France or Germany: without other clues the country stays empty. Countries are recomputed by themselves in the next hours; the ones you or the administrator chose stay as they are.

## [0.26.0] - 2026-12-01

### New
- **Calendar: swipe and years** (#131, #132): swipe left or right to change month (the month follows your finger); tap the title to see the months of the year, tap it again to see the years, with a dot where you saved articles, and tap a year or a month to go back down.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.26`: if you have `:0.25`, change the number to get the new features (with `:0.25` you only get the fixes of 0.25).

## [0.25.0] - 2026-12-01

### New
- **Animated filters** (#127): in the News feed the chosen preset slides to the one you tap and the new list comes in from that side; in Sources, filtering the sources that don't work or a country shrinks the others away while the remaining ones slide into place. With «Reduce motion» nothing moves.

### Fixed
- **Sources: folder names no longer cut off** (#124): next to each folder there's only a small number with how many sources it holds, instead of «N sources · N unread».

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.25`: if you have `:0.24`, change the number to get the new features (with `:0.24` you only get the fixes of 0.24).

## [0.24.0] - 2026-12-01

### New
- **«Sources to add» in Search takes less room** (#133): it shows three sources and half of the fourth, faded; tap it to open the whole list (now up to 30), «Show less» closes it again.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.24`: if you have `:0.23`, change the number to get the new features (with `:0.23` you only get the fixes of 0.23).

## [0.23.0] - 2026-12-01

### New
- **Calendar from the date at the top** (#129): tap the date (on the computer it's now in the top bar too) to open a calendar of the month, with a dot on the days you saved articles. Tap a day to open it: the articles you saved that day first, then the news published that day. Days follow your time zone.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.23`: if you have `:0.22`, change the number to get the new features (with `:0.22` you only get the fixes of 0.22).

## [0.22.0] - 2026-12-01

### New
- **The selection slides** (#127): in the Dock and in the computer's top bar the circle around the chosen item slides to the one you tap, and so does the box of every segmented picker (period in the Profile, theme in Appearance, source type…). When you change period, the Profile's statistics bars grow to the new values. With «Reduce motion» nothing moves.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.22`: if you have `:0.21`, change the number to get the new features (with `:0.21` you only get the fixes of 0.21).

## [0.21.0] - 2026-12-01

### New
- **Sources: folders that open and close** (#124): tap a folder's name to hide or show its sources; a closed folder shows how many sources it has and the unread count. The choice is remembered on the device.
- **Sources: the ones that don't work stand out** (#123): a red edge, the reason under the name and a warning icon in the list; tap the notice at the top to see only those.
- **Sources: more room at the top** (#122): regular spacing between title, notice and country chips; the chips are roomier and the row fades out on the right when it scrolls sideways.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.21`: if you have `:0.20`, change the number to get the new features (with `:0.20` you only get the fixes of 0.20).

## [0.20.0] - 2026-12-01

### New
- **Find outlets to add in Search** (#93): from the second letter, Search also shows newspapers, agencies and magazines you can add, with the favicon on the left and a **+** on the right. They come from the outlets other people already follow on your server (without saying who) and from a catalogue of about a thousand outlets that ships with the app. Outlets you already follow and private feeds (with a key in the address, a user name and password, or a login) never appear.
- **Source icons show up at once** (#93): a source you just added gets its icon right away instead of after half a minute, and the server keeps the icons for 7 days, so Search and the source list don't wait for the sites again.

### Upgrade notes
- The example `docker-compose.yml` now uses `:0.20`: if you have `:0.19`, change the number to get the new features (with `:0.19` you only get the fixes of 0.19).

## [0.19.3] - 2026-12-01

### New
- The rest of the interface is ready for English (#116): Settings, Administration, the sign-in pages and every panel (sources, tags, folders, Editions, filters, AI, profile) now go through the translations, dates included, and the search in the Settings also knows English words. Nothing changes yet: the app stays in Italian until the language can be chosen in the Settings.

## [0.19.2] - 2026-12-01

### New
- More of the interface is ready for English (#116): Today, Search, Saved, Profile, Sources and Interests, the News feed filters and the app's messages (errors, confirmations, notifications) now go through the translations. Nothing changes yet: the app stays in Italian until the language can be chosen in the Settings.

## [0.19.1] - 2026-12-01

### New
- The interface is getting ready for English (#116): every text of the app shell and of the shared components (reader, Editions, statistics, filters) now goes through the translations. Nothing changes yet: the app stays in Italian until the language can be chosen in the Settings.
- **Documentation in English**: README and every page of the docs in English and Italian, with a banner, the diagrams in both languages and a new logo (#114, #115).
- **License**: Galactic Feed is released under the [AGPL-3.0](LICENSE) (#108).

## [0.19.0] – 2026-11-30

### Novità
- **App Android, prima prova** (#99): un APK costruito con Capacitor che apre Galactic Feed dal tuo server. Al primo avvio chiede l'indirizzo (per esempio `https://notizie.example.org`), poi carica l'interfaccia da lì: quando aggiorni l'immagine Docker si aggiorna anche l'app. Disegna sotto la barra di stato, con le icone chiare o scure secondo il tema, e con **Colore del sistema** usa davvero il colore di Material You del telefono (Android 12 e successivi), che il browser non fa conoscere; se il server non risponde propone «Riprova» o «Cambia server», e in **Impostazioni → Informazioni** ci sono la versione dell'app, il server in uso e **Cambia server**. Per ora è un APK di prova, senza notifiche: si scarica dalla pull request e serve a provare il guscio sui telefoni veri. Gli APK nuovi si installano sopra quelli vecchi: per ora sono firmati con una chiave di prova fissa.

### Da sapere per aggiornare
- Il `docker-compose.yml` d'esempio ora usa `:0.19`: chi ha `:0.18` deve cambiare il numero per ricevere le novità (con `:0.18` arrivano solo le correzioni della 0.18).

## [0.18.0] – 2026-11-30

### Novità
- **Animazioni come su iPhone** (#104): un'Edizione si apre allargandosi dalla sua scheda e con «Indietro» ci torna; le pagine aperte dal Profilo (Impostazioni, Fonti, Interessi, Salvati, Amministrazione) e le sottopagine entrano da destra, e tornando indietro (anche con il tasto Indietro del telefono) escono a destra; tra le sezioni della Dock e sul computer una dissolvenza breve. Le barre restano ferme. Con «Riduci movimento» del sistema solo dissolvenze; i browser senza View Transitions cambiano pagina come prima.

### Da sapere per aggiornare
- Il `docker-compose.yml` d'esempio ora usa `:0.18`: chi ha `:0.17` deve cambiare il numero per ricevere le novità (con `:0.17` arrivano solo le correzioni della 0.17).

## [0.17.0] – 2026-11-30

### Novità
- **Impostazioni in un sottomenù** (#102): nel Profilo la scorciatoia **Impostazioni** apre, su telefono e tablet, un sottomenù con «Cerca nelle impostazioni» e le sezioni Edizioni, Notifiche, AI, Aspetto, Lettura, Server e dati e Informazioni. Ogni sezione si apre da sola, con «Indietro» per tornare al sottomenù; l'elenco delle Impostazioni in fondo al Profilo non c'è più. Sul computer le sezioni restano nella colonna a sinistra.
- **Account dalla scheda del Profilo** (#103): toccando la scheda con il tuo nome si aprono le impostazioni dell'account (password, account collegati, dispositivi, uscita). La matita sull'avatar cambia ancora nome e avatar.

### Da sapere per aggiornare
- Il `docker-compose.yml` d'esempio ora usa `:0.17`: chi ha `:0.16` deve cambiare il numero per ricevere le novità (con `:0.16` arrivano solo le correzioni della 0.16).

## [0.16.0] – 2026-11-27

### Novità
- **Scorciatoie da tastiera sul computer** (#94): `j` e `k` aprono la notizia successiva e quella precedente (in fondo all'elenco caricano le altre), `s` salva o toglie dai salvati l'articolo aperto, `m` lo segna come letto o da leggere, `o` apre l'originale, `r` controlla subito le fonti e `/` porta a Cerca. `?` mostra l'elenco. Valgono nel Notiziario, nei Salvati, in Cerca e nelle Edizioni, e non quando stai scrivendo in un campo.
- **Nascondi le notizie lette** (#95): in **Impostazioni → Lettura** il Notiziario mostra solo le notizie da leggere, con qualsiasi preset o filtro. Quelle che leggi restano al loro posto finché l'elenco non si ricarica, così non spariscono mentre scorri; Salvati, Cerca ed Edizioni mostrano anche le lette. L'amministratore la può accendere tra i predefiniti dei nuovi utenti.

### Da sapere per aggiornare
- Il `docker-compose.yml` d'esempio ora usa `:0.16`: chi ha `:0.15` deve cambiare il numero per ricevere le novità (con `:0.15` arrivano solo le correzioni della 0.15).

## [0.15.1] – 2026-11-20

### Correzioni
- **«Impostazioni» nel Profilo** (#81): sul telefono e sul tablet porta alle sezioni delle Impostazioni più in basso nel Profilo invece di aprire la pagina con la ricerca. Sul computer apre la pagina come prima.
- La ricerca nelle impostazioni prende il cursore solo quando tocchi «Cerca nelle impostazioni» (#81). Prima, dopo averla usata una volta, la tastiera si riapriva a ogni apertura delle Impostazioni.

## [0.15.0] – 2026-11-20

### Novità
- **Statistiche per settimana, mese, anno o di sempre** (#83): nel Profilo il periodo si sceglie tra quattro voci. Sull'anno il grafico dei letti va per mese; «di sempre» parte dal primo articolo aperto o salvato e va per giorno, per mese o per anno secondo quanto tempo è passato.

### Correzioni
- Nel Profilo sul telefono «Amministrazione» non riempie più tutto il riquadro (#82): il testo delle scorciatoie scende un po' sugli schermi stretti e, se non ci sta, finisce con i puntini.

### Da sapere per aggiornare
- Il `docker-compose.yml` d'esempio ora usa `:0.15`: chi ha `:0.14` deve cambiare il numero per ricevere le novità (con `:0.14` arrivano solo le correzioni della 0.14).

## [0.14.1] – 2026-11-20

### Correzioni
- **La barra «Cerca nelle impostazioni» non esce più dallo schermo** (#84): sui telefoni stretti o con il testo ingrandito era più larga della pagina; ora resta nei margini come le card.
- **Vetro uguale ovunque** (#85): barre, pillole, card, Edizioni, gruppi delle impostazioni, sheet e lettore usano lo stesso fondo e la stessa sfocatura della Dock. La barra di ricerca delle impostazioni e le pillole in alto non lasciano più leggere il testo che ci scorre sotto.

## [0.14.0] – 2026-11-20

### Novità
- **Edizioni più grandi delle notizie** (#80): in Oggi la card di un'Edizione ha la copertina a tutta larghezza, più alta della foto delle notizie, con il nome grande sopra la foto, l'etichetta delle regole, «X da leggere», la data e quante notizie ha; sotto il titolo d'apertura. Prima era una riga con una miniatura, più piccola delle notizie, e l'occhio andava sul Notiziario. Stesso formato su telefono, tablet e computer; un'Edizione già letta ha la foto spenta, come le notizie lette.

### Da sapere per aggiornare
- Il `docker-compose.yml` d'esempio ora usa `:0.14`: chi ha `:0.13` deve cambiare il numero per ricevere le novità (con `:0.13` arrivano solo le correzioni della 0.13).

## [0.13.0] – 2026-11-19

### Novità
- **Nuovo aspetto in vetro sul telefono** (#64): superfici trasparenti e sfocate sopra aloni di colore, una barra in alto con il nome dell'app e la data, e una Dock a pillola che galleggia in basso con **Oggi · Notiziario · Cerca · Profilo**. Fonti, Interessi, Salvati, Impostazioni e Amministrazione si aprono dal Profilo. Spazi e allineamenti seguono una scala sola.
- **Oggi con Edizioni e Notiziario nello stesso scroll** (#64): in alto le Edizioni di oggi (etichetta, nome, data, quante notizie ha e titolo d'apertura), sotto il Notiziario. Un'Edizione si apre come un articolo; «Indietro» dall'articolo torna all'Edizione. Senza Edizioni c'è solo il Notiziario e la Dock non ha la voce «Notiziario». Lo swipe tra Edizione e Flusso (#29) non serve più ed è stato tolto.
- **Il Flusso si chiama Notiziario** (#77), con un'icona nuova: righe di notizie con un punto «in diretta». Le icone sono un po' più marcate (#72).
- **Computer** (#65): barra in vetro con le sezioni, «Cerca», Impostazioni, Amministrazione e il tuo avatar; a sinistra Edizioni e Notiziario, a destra l'articolo o l'Edizione aperta. Il Profilo è una pagina larga con le statistiche.
- **Card delle notizie con la foto grande** (#70): sopra la foto a tutta larghezza con il titolo e la fonte in alto a destra, sotto l'estratto e «salva». Niente più tempo di lettura, etichette e ore sulle card; nell'articolo aperto l'ora di pubblicazione è in alto a destra, accanto alla fonte.
- **«X notizie · X da leggere»** (#66) sotto il titolo del Notiziario e in Cerca: segue il filtro e scende mentre leggi.
- **Filtri a inclusione ed esclusione e preset** (#68): sulla riga del Notiziario ci sono solo i preset (Per te, Tutte, Non letti e quelli che crei tu), con sfumatura e freccia quando non ci stanno. Nel pannello **Filtri** interessi (tag e gruppi di parole), video, cartelle, nazioni e fonti si possono nascondere o tenere da soli; i filtri si salvano come preset con un nome e restano anche chiudendo l'app.
- **Preset all'apertura** (#69): in Impostazioni → Lettura o nei Filtri scegli da quale preset parte il Notiziario; se non scegli niente, «Per te». Con «Per te» ancora vuoto l'app lo dice e propone di scegliere gli interessi.
- **Cerca** è una sezione a parte, negli articoli e nei nomi delle fonti.
- **Ricerca nelle impostazioni** (#67): filtra le voci sul posto, evidenzia la parola e capisce qualche sinonimo («dark», «token», «password»). Sul telefono sparisce scorrendo verso il basso e torna risalendo; sul computer sta nella colonna a sinistra.
- **Palette Solarized** (#73), scura e chiara, tra le varianti dei temi.
- **Colore personalizzato** (#74): l'ultimo pallino dei colori apre il selettore; l'app adatta il colore perché si legga in chiaro e in scuro. I colori stanno su una riga sola.
- **Un solo font** (#75) per interfaccia e articoli: Galactic (titoli in Plus Jakarta Sans, testo in Inter, articoli in Newsreader), Classico, Inter, Sistema, Alta leggibilità.
- **Nome e avatar** (#76): dal Profilo o da Impostazioni → Account cambi il nome e scegli una foto o le iniziali su un colore.
- **Statistiche nel Profilo** (#78), su 7 o 30 giorni: articoli letti, salvati, giorni di fila, letti al giorno, interessi e fonti più letti, ore in cui leggi ed Edizioni aperte.

### Da sapere per aggiornare
- Una migrazione del database (avatar, articoli aperti per le statistiche, Edizioni aperte) si applica da sola all'avvio. Le statistiche contano gli articoli aperti da questa versione in poi.
- Chi aveva scelto un font per il «Testo degli articoli» ora ha lo stesso font per interfaccia e articoli: quello scelto in «Font».
- Il `docker-compose.yml` d'esempio ora usa `:0.13`: chi ha `:0.12` deve cambiare il numero per ricevere le novità (con `:0.12` arrivano solo le correzioni della 0.12).

## [0.12.1] – 2026-11-16

### Correzioni
- Il selettore **Edizione / Flusso** in Oggi è di nuovo allineato a ricerca, filtri e articoli. Sul computer con l'articolo a pagina intera e sul tablet in orizzontale partiva dal bordo sinistro invece di stare nella colonna centrata (#60).

## [0.12.0] – 2026-11-16

### Novità
- **Dock con la sezione attiva evidenziata**: su telefono e tablet una capsula tenue nel colore principale sta sotto il tasto della sezione aperta e scivola, con un piccolo rimbalzo, quando cambi sezione. In Fonti, Impostazioni e Amministrazione non c'è.

### Da sapere per aggiornare
- Nessuna migrazione del database.
- Il `docker-compose.yml` d'esempio ora usa `:0.12`: chi ha `:0.11` deve cambiare il numero per ricevere le novità (con `:0.11` arrivano solo le correzioni della 0.11).

## [0.11.0] – 2026-11-15

### Novità
- **Lettura più pulita** (#9): in alto restano solo Indietro, Salva e «⋯». Nel menu «⋯» ci sono la dimensione del testo (tre pulsanti, con quella in uso evidenziata), Condividi (dove il dispositivo lo permette), Apri l'originale e Segna come non letto. In fondo all'articolo c'è un solo pulsante, «Leggi su …». Scorrendo verso il basso la barra del lettore esce dallo schermo e rientra tornando su; una riga sottile in alto mostra quanto hai letto.
- **Articolo a pagina intera sul computer** (#9): in Impostazioni → Lettura scegli se l'articolo sta accanto all'elenco (come prima) o si apre a pagina intera sopra l'elenco, che allora usa tutta la larghezza. «Indietro» o Esc riportano all'elenco.
- **Dock con tre tasti**: su telefono e tablet la Dock ha Oggi, Interessi e Salvati. Le fonti si aprono da Impostazioni → Fonti, con «Indietro» per tornare. Sul computer Fonti resta nella barra in alto.

### Da sapere per aggiornare
- Nessuna migrazione del database.
- Il `docker-compose.yml` d'esempio ora usa `:0.11`: chi ha `:0.10` deve cambiare il numero per ricevere le novità (con `:0.10` arrivano solo le correzioni della 0.10).

## [0.10.0] – 2026-11-15

### Novità
- **Swipe tra Edizione e Flusso** (#29): in Oggi, sul telefono e sul tablet, con l'Edizione accesa si passa al Flusso scorrendo il dito verso sinistra e si torna all'Edizione verso destra. Il contenuto segue il dito; uno swipe corto torna al suo posto. Il gesto «indietro» dal bordo dello schermo, lo scorrimento delle chip dei filtri e il tasto Indietro funzionano come prima, e ognuna delle due ricorda dove eri arrivato.
- **L'app installata si aggiorna da sola** (#41): cerca la versione nuova quando la riapri e ogni ora. Se la trova appena riaperta e non stai leggendo, si ricarica da sola; altrimenti in basso compare «È disponibile una nuova versione» con **Aggiorna**. Non serve più togliere e riaggiungere l'app alla schermata Home (serve solo per vedere icona e nome nuovi).
- **Impostazioni → Informazioni**: versione dell'app (e del server, se diversa) e «Cerca aggiornamenti».

### Correzioni
- Due impostazioni cambiate una subito dopo l'altra (per esempio «AI» e poi «Salva la descrizione» negli Interessi) potevano annullarsi: la seconda riportava la prima al valore di prima. Ora si salvano tutte e due.

### Da sapere per aggiornare
- Nessuna migrazione del database.
- Il `docker-compose.yml` d'esempio ora usa `:0.10`: chi ha `:0.9` deve cambiare il numero per ricevere le novità (con `:0.9` arrivano solo le correzioni della 0.9).
- Il passaggio a questa versione è l'ultimo che può richiedere di chiudere del tutto e riaprire l'app installata; dalle successive arriva l'avviso «Aggiorna».

## [0.9.0] – 2026-11-15

### Novità
- **Barra di navigazione in alto sul computer**: il nome dell'app, le sezioni e, a destra, Impostazioni e Amministrazione stanno in un'unica barra in alto, al posto della colonna a sinistra. La lista e l'articolo si allargano.
- **Il tablet è come il telefono**: barra in alto con il nome dell'app e le Impostazioni, Dock fluttuante in basso con le sezioni, e le due barre escono dallo schermo scorrendo verso il basso (#36). Scorre la pagina, così nel browser si riduce anche la barra degli indirizzi (#38). L'Amministrazione si apre dalle Impostazioni, come sul telefono.
- **Come funzionano i doppioni**: un cerchio con la «i», accanto a «Unisci i doppioni» in Interessi e accanto ad «Anche su» nell'articolo, spiega quando due articoli sono la stessa notizia, quale si vede (il primo pubblicato tra quelli che passano i filtri) e che letto e non letto valgono per tutte le versioni.

### Correzioni
- **Colore del sistema** (#46): il campione in Impostazioni → Aspetto mostra il colore che arriva davvero, e la nota dice la verità. Chrome, Edge e i telefoni Android non fanno conoscere il colore del sistema e danno sempre lo stesso blu; prima la nota diceva che il colore veniva dalle impostazioni del dispositivo. Il colore del sistema ora viene scurito in chiaro e schiarito in scuro quanto basta perché testo e pulsanti si leggano bene (contrasto AA, come gli altri colori); prima si usava così com'era, anche dove non si leggeva.
- **Font** (#46): «Galactic» usa il font del dispositivo per tutto tranne i titoli anche su Linux e ChromeOS (prima Roboto o Arial); «Sistema» lo usa anche per i titoli. La nota spiega che sui telefoni Android il browser usa Roboto e non i font scelti nelle impostazioni del telefono.

### Da sapere per aggiornare
- Nessuna migrazione del database.
- Il `docker-compose.yml` d'esempio ora usa `:0.9`: chi ha `:0.8` deve cambiare il numero per ricevere le novità (con `:0.8` arrivano solo le correzioni della 0.8).

## [0.8.0] – 2026-11-15

### Novità
- **Tutto schermo anche nel browser del telefono** (#38): aprendo Galactic Feed in Safari o Chrome, senza installarlo, scorrendo verso il basso si riduce anche la barra degli indirizzi. Ogni sezione ricorda dove eri arrivato, anche dopo aver letto un articolo o usato il tasto Indietro; con un articolo o una scheda aperti la lista sotto resta ferma. Nel browser non c'è più il «tira giù per aggiornare» (c'è il pulsante Aggiorna). Su tablet, computer e nell'app installata non cambia niente.
- **Più spazio per leggere sul telefono** (#36): scorrendo verso il basso la barra in alto e quella delle sezioni escono dallo schermo; appena torni su, anche di poco, rientrano. Ricompaiono anche in cima e in fondo all'elenco, cambiando sezione e chiudendo un articolo. La barra delle sezioni è diventata una Dock fluttuante: staccata dal fondo e dai lati, con gli angoli arrotondati e più trasparente. Su tablet e computer non cambia niente.
- **Nascondi gli articoli senza testo completo** (#32): in Impostazioni → Lettura. Alcuni siti mettono nel feed solo un estratto e non lasciano leggere la pagina (paywall, blocchi); con l'opzione accesa i loro articoli non compaiono nel Flusso, nell'Edizione, nei contatori e nelle notifiche. I salvati restano, gli articoli appena arrivati si vedono subito mentre il server prova a scaricare il testo completo, e se la stessa notizia arriva anche da una fonte che la dà intera si mostra quella. Nel Flusso un avviso dice quanti articoli sono nascosti e li mostra con un tocco; la scheda della fonte dice «Spesso solo estratto» quando il sito di solito non lascia leggere. È anche tra i predefiniti per i nuovi utenti, in Amministrazione.
- **Nuova icona per iPhone e iPad**, nello stile delle icone Apple: sfondo nero pulito, con l'anello e il pianeta, che sta bene sia sulla Home chiara sia su quella scura (#30, #40). iOS salva l'icona quando aggiungi l'app alla schermata Home: per vedere quella nuova togli l'app dalla Home e aggiungila di nuovo.
- **Le cartelle delle fonti hanno la matita**: in Fonti, accanto al nome di ogni cartella, una matita indica che toccandola si cambiano nome e colore o si elimina la cartella (#33). Prima il nome sembrava una semplice etichetta.

### Correzioni
- Sul telefono le barre sparivano quasi di colpo scorrendo giù; ora escono con lo stesso movimento con cui entrano, al contrario: partono piano, accelerano e svaniscono alla fine.
- Modificare una cartella non funzionava: il nome scritto tornava subito quello di prima e «Salva» lasciava tutto com'era (#33).
- Notifiche: dalla seconda in poi con lo stesso argomento (per esempio la notifica di prova ripetuta) sostituivano in silenzio quella ancora nel centro notifiche, senza banner né suono, e sembravano non arrivare. Ora ogni notifica si vede.
- Notifiche: la prova va solo al dispositivo da cui la chiedi e, se il servizio push (Apple, Google, Mozilla, Microsoft) la rifiuta, il messaggio dice il motivo; prima bastava che arrivasse a un altro dispositivo per dire «inviata». Gli errori finiscono anche nel log del server.
- Notifiche: aprendo le Impostazioni il dispositivo si riiscrive da solo se il server lo aveva dimenticato o se l'iscrizione era stata fatta con chiavi del server ormai cambiate (per esempio dopo aver ricreato il volume `/data`); prima l'interruttore restava acceso ma non arrivava più nulla.

### Da sapere per aggiornare
- Nessuna migrazione del database.
- Il `docker-compose.yml` d'esempio ora usa `:0.8`: chi ha `:0.7` deve cambiare il numero per ricevere le novità (con `:0.7` arrivano solo le correzioni della 0.7).
- L'app installata sul telefono passa alla nuova versione alla riapertura: se mostra ancora la vecchia, chiudila del tutto e riaprila.

## [0.7.0] – 2026-11-07

### Novità
- **Impostazioni e Amministrazione sono pagine** (`/impostazioni`, `/amministrazione`) invece di finestre: sul computer occupano tutta la larghezza, con l'indice delle sezioni a sinistra; sul telefono si aprono come le altre sezioni.
- **Varianti del tema**: lo scuro può essere Notte (blu, come prima), Grigio o Nero (per gli schermi OLED); il chiaro Neutro o Carta (toni caldi). Si scelgono in Impostazioni → Aspetto e tra i predefiniti per i nuovi utenti.
- **Accesso con OIDC ha la sua voce** in Amministrazione (prima era in fondo a «Accesso», insieme alla durata delle sessioni), con lo stato a colpo d'occhio. Nell'elenco degli utenti si vede chi entra con la password, chi con il provider e chi con entrambi.
- Un'uscita di un'Edizione (per esempio una composta per prova) si elimina da Oggi, con «Elimina questa uscita»; da lì si apre anche la scheda dell'Edizione. Nelle Impostazioni ogni Edizione ha il suo pulsante per eliminarla.

### Correzioni
- Eliminare un'Edizione (e una cartella, un tag, una fonte, un gruppo, un utente) a volte non faceva niente: la conferma era quella del browser, che alcune app installate e alcuni browser non mostrano. Ora la conferma è una finestra dell'app.
- L'accesso con OIDC affianca gli account locali e non li sostituisce: il collegamento automatico (stessa email o stesso nome utente) non tocca mai un amministratore, così l'amministratore locale resta un account a parte con la sua password.
- Un utente del provider reso amministratore a mano resta amministratore: il gruppo del provider toglie solo i permessi che ha dato lui.

### Da sapere per aggiornare
- Migrazione automatica `012`.
- Il `docker-compose.yml` d'esempio ora usa `:0.7`: chi ha ancora `:0.5` o `:0.6` deve cambiare il numero per ricevere le novità.

## [0.6.0] – 2026-11-07

### Novità
- **Accesso con un provider OpenID Connect** (Authentik, Authelia, Keycloak, Pocket ID…), configurato e provato tutto dall'app in Amministrazione → Accesso: pulsante «Entra con …», utenti creati al primo accesso o collegati per email verificata o nome utente, account collegati nelle Impostazioni, amministratori da un gruppo del provider, uscita anche dal provider (#22).
- Il login con password si può spegnere, con un accesso d'emergenza sempre disponibile: `python -m app.emergency` nel container o `EMERGENCY_PASSWORD_LOGIN=true`.
- Chi è entrato con il provider può scegliersi anche una password.

### Sicurezza
- Flusso authorization code con PKCE, `state` e `nonce`; l'ID token si verifica con le chiavi del provider. Il client secret è salvato cifrato e non viene mai mostrato.

### Da sapere per aggiornare
- Migrazione automatica `011`.
- Nuova dipendenza: PyJWT.
- Il `docker-compose.yml` d'esempio ora usa `:0.6`.

## [0.5.0] – 2026-11-07

Prima versione pubblicata come release: immagini `ghcr.io/tehmaat/galactic-feed:0.5.0` e `:0.5`. Contiene anche le novità di 0.3.0 e 0.4.0.

### Novità
- **Gruppi di parole** pronti e personali per interessi e parole silenziate (Motori, Politica, Tecnologia, Calcio…): si accendono con un tocco come interesse o per silenziare, se ne cambiano le parole, se ne creano di nuovi. La corrispondenza mostra il gruppo («Tecnologia · iPhone»). L'amministratore gestisce i gruppi pronti (#16).
- **Tag delle fonti**: proposti in automatico quando aggiungi una fonte, modificabili dalla scheda della fonte, usati come chip nel Flusso; gestione dei tag (rinomina, colore, ordine, unisci, elimina). Le tue scelte non vengono mai annullate (#17).
- **Più Edizioni**, ognuna con nome, regole (tag, cartelle, nazioni, gruppi di parole), numero massimo di notizie, periodo coperto e notifica; anteprima delle notizie e selettore in Oggi (#18).
- **Edizioni settimanali e mensili**: giorni della settimana, un giorno del mese o «il primo lunedì del mese», a uno o più orari, nel tuo fuso orario (#19).
- **Nazione delle fonti**, proposta dal dominio e dalla lingua: si sceglie per sé, l'amministratore la corregge per tutti; filtro nelle Fonti e nel Flusso, regola delle Edizioni (#20).

### Correzioni
- La scheda della fonte tornava ai dati iniziali dopo ogni modifica (icona, tag).

### Da sapere per aggiornare
- Migrazioni automatiche `008`–`010`.
- L'Edizione di prima diventa «La mia Edizione», con gli stessi orari e numeri. Si gestisce in Impostazioni → Edizioni.
- Il `docker-compose.yml` d'esempio ora usa `:0.5` invece di `:latest`.

## [0.4.0] – 2026-11-07

Non pubblicata come release: le sue novità escono con la 0.5.0, la prima con le immagini numerate.

### Novità
- **Pannello di amministrazione**: nella barra laterale sotto Impostazioni (sul telefono dentro le Impostazioni), solo per gli amministratori. Ci sono utenti e inviti, accesso, fonti e archivio, AI, predefiniti per i nuovi utenti e stato del sistema. Ogni impostazione dell'istanza si cambia dall'app senza riavviare; mostra se il valore è scelto lì, viene da una variabile d'ambiente o è il predefinito (#21).
- Nuove impostazioni da GUI: per quanto tenere gli articoli, intervallo proposto per le fonti nuove, fonti della rete locale sì/no, validità dei link d'invito, fuso orario dell'istanza.
- **Predefiniti per i nuovi utenti**: tema, colore, font, dimensione del testo, doppioni, riassunti, Edizione e orari.
- **Stato del sistema**: versione, spazio del database, ultimo controllo dei feed, feed con errori, ultimo errore dell'AI, variabili che valgono solo all'avvio.
- **Release automatiche**: quando su `main` arriva un numero nuovo in `VERSION`, il workflow pubblica le immagini `:X.Y.Z` e `:X.Y` e crea da solo il tag e la release su GitHub con le note di questo registro.

### Sicurezza
- La chiave dell'AI è salvata cifrata con `data/secret.key`; quella già salvata in chiaro si cifra da sola all'avvio.

### Correzioni
- Sul computer, nelle schede delle Impostazioni, il pulsante «Indietro» era invisibile.

### Da sapere per aggiornare
- Utenti, inviti e AI non sono più nelle Impostazioni personali ma in Amministrazione.
- Nuova variabile d'ambiente facoltativa `INVITE_HOURS`.
- **Copia di `data/secret.key`**: d'ora in poi serve anche per leggere la chiave dell'AI; se va persa, la chiave va reinserita.

## [0.3.0] – 2026-11-06

Non pubblicata come release: le sue novità escono con la 0.5.0, la prima con le immagini numerate.

### Novità
- **Icone dei giornali** al posto delle iniziali: favicon del sito o avatar del canale YouTube, trovate in automatico, anche offline. Dalla scheda della fonte si aggiornano, si sostituiscono con un'altra immagine o si tolgono (#11).
- **«Ricordami»** al login. Senza, chiudendo il browser si esce e la sessione finisce dopo 12 ore senza usare l'app; con, dura 90 giorni. L'amministratore sceglie le durate in Impostazioni → Accesso (#12).
- **Colore principale** a scelta tra otto, con contrasto verificato in chiaro e in scuro, oppure quello del sistema dove il browser lo permette (#14).
- **Font** dell'interfaccia (Galactic, Sistema, Inter, Alta leggibilità) e del testo degli articoli; dimensione del testo anche in Impostazioni → Aspetto (#15).
- Il **logo** «galactic feed» riporta a Oggi (#13).
- **Versioni**: numero unico nel file `VERSION` e questo registro delle novità.

### Correzioni
- La foto principale non compare più due volte aprendo un articolo (#10).

### Da sapere per aggiornare
- Migrazione automatica `007`: sessioni, icone delle fonti.
- Nuove variabili d'ambiente facoltative: `REMEMBER_DAYS`, `SESSION_HOURS`.

## [0.2.0] – 2026-11-03

Non pubblicata come release (immagine solo come `latest`). PR #8.

### Novità
- **Edizione**: una selezione delle notizie per te, composta agli orari che scegli.
- **AI** facoltativa, locale (Ollama) o cloud (Anthropic, OpenAI): sceglie le notizie e scrive riassunti in tre punti.
- **Notifiche push** per le categorie importanti e numero di non letti sull'icona dell'app.

## [0.1.0] – 2026-11-02

Prima versione. Non pubblicata come release (immagine solo come `latest`). PR #3–#7.

### Novità
- Account multiutente: primo avvio con codice nel log, inviti, link per una nuova password.
- Fonti RSS, Atom e canali YouTube, con ricerca automatica del feed, cartelle e OPML.
- Flusso con filtri, ricerca, interessi, parole silenziate e doppioni uniti; testo completo estratto dalla pagina.
- PWA per telefono, tablet e computer, con lettura offline di salvati e letti.
- Un solo container Docker per amd64, arm64 e armv7.
