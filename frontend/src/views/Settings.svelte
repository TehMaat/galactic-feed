<script>
  import { i18n, locale, setLang, t, tn } from "../lib/i18n.svelte.js";
  import { glide } from "../lib/glide.js";
  // Impostazioni personali, con le stesse sezioni del mockup. Quelle di tutta l'istanza
  // (utenti, accesso, AI, archivio…) sono nel pannello Amministrazione (Admin.svelte).
  import { tick } from "svelte";
  import { navigate } from "../lib/motion.js";
  import { WIDE_QUERY } from "../lib/scroll.js";
  import Avatar from "../components/Avatar.svelte";
  import Icon from "../components/Icon.svelte";
  import Page from "../components/Page.svelte";
  import SettingsSearch from "../components/SettingsSearch.svelte";
  import { folderColor } from "../lib/format.js";
  import { disablePush, enablePush, isIos, isStandalone, syncPush, testPush as sendTestPush } from "../lib/push.js";
  import { api } from "../lib/api.js";
  import { APP_VERSION, applyUpdate, checkForUpdate, pwa } from "../lib/pwa.svelte.js";
  import { changeServer, isNativeApp, nativeServer } from "../lib/native.js";
  import { ACCENTS, DARK_STYLES, LIGHT_STYLES, FONTS, SIZES, countryName, timeAgoLong } from "../lib/format.js";
  import { allPresets, ask, data, editionConfigs, followProvider, loadEditionConfigs, logout, openPage, openSheet, savePrefs, session, setEditionConfigs, setFilter, setUserFont, switchTab, systemAccentState, toast, ui } from "../lib/store.svelte.js";

  let { active } = $props();
  let page = $state("main"); // main · password · sessions · identities
  let identities = $state(null); // account del provider collegati (#22)
  let sessions = $state([]);
  let pw = $state({ current: "", next: "", repeat: "" });
  let pwError = $state("");
  // App Android (#99): server in uso e versione dell'app installata.
  let native = $state(null);
  if (isNativeApp) nativeServer().then((info) => (native = info));

  // A ogni apertura si riparte dalla prima schermata.
  $effect(() => {
    ui.pageTick;
    if (active) {
      page = "main";
      focus = null;
      focusFromProfile = false;
    }
  });

  // Indice delle sezioni, a sinistra sul computer.
  // Il sottomenù delle Impostazioni (#102): sul computer nella colonna a sinistra, su telefono e tablet
  // al posto della pagina lunga. Account si apre dalla scheda in cima al Profilo (#103).
  const NAV = [
    ["edizioni", "edition", t("Edizioni")],
    ["notifiche", "bell", t("Notifiche")],
    ["ai", "spark", "AI"],
    ["aspetto", "sliders", t("Aspetto")],
    ["lettura", "eye-off", t("Lettura")],
    ["server", "devices", t("Server e dati")],
    ["info", "refresh", t("Informazioni")],
  ];
  const MENU = {
    edizioni: t("Rassegne, orari, fuso orario"),
    notifiche: t("Su questo dispositivo"),
    ai: t("Fornitore e riassunti"),
    aspetto: t("Tema, palette, colore, font"),
    lettura: t("Preset all'apertura, articoli"),
    server: t("Indirizzo, esporta le fonti"),
    info: t("Versione e aggiornamenti"),
  };
  // Lingua (#116): ognuna con il suo nome, che non si traduce. Cambiandola la pagina si ricarica.
  const LANG_NAMES = [["it", "Italiano"], ["en", "English"]];
  async function chooseLang(lang) {
    if (lang === i18n.lang) return;
    if (await savePrefs({ lang })) {
      setLang(lang);
      location.reload();
    }
  }
  const SECTION_TITLES = { account: t("Account"), ...Object.fromEntries(NAV.map(([k, , label]) => [k, label])) };
  let section = $state("edizioni");

  // Su telefono e tablet (sotto i 1024px) si vede una sezione per volta: «focus» è quella aperta,
  // null il sottomenù. Cercando si vedono tutte le voci che corrispondono, come sul computer.
  const wideQuery = typeof window !== "undefined" ? window.matchMedia(WIDE_QUERY) : null;
  let wide = $state(wideQuery?.matches ?? true);
  wideQuery?.addEventListener("change", (e) => (wide = e.matches));
  let focus = $state(null);
  let focusFromProfile = $state(false);
  const searching = $derived(!!ui.settingsQuery?.trim());
  const view = $derived(wide || searching ? "all" : focus || "menu");
  function shows(key) {
    return view === "all" || view === key;
  }

  function openSection(key) {
    navigate("push", () => {
      focus = key;
      focusFromProfile = false;
    });
  }
  async function jump(key) {
    if (page !== "main") {
      page = "main";
      await tick();
    }
    section = key;
    document.getElementById(`set-${key}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // Dal Profilo: si apre direttamente una sezione (openPage("impostazioni", "account")).
  $effect(() => {
    const key = ui.pageArg;
    if (active && key && key in SECTION_TITLES) {
      ui.pageArg = null;
      if (wide) tick().then(() => setTimeout(() => jump(key), 50));
      else {
        focus = key;
        focusFromProfile = true;
      }
    }
  });

  // «Indietro»: dalle sottopagine alla sezione, dalla sezione al sottomenù (o al Profilo, se si è
  // arrivati da lì).
  const back = $derived(
    page !== "main" ? () => go("main") : view !== "all" && focus ? () => (focusFromProfile ? switchTab("profilo") : (focus = null)) : null,
  );

  const me = $derived(session.user);

  // ---- Lettura ----
  async function toggleHidePartial() {
    await savePrefs({ hide_partial: !me.prefs.hide_partial });
    // Ricarica Notiziario e contatori; un «Mostra» di prima non vale più.
    setFilter({ showPartial: false });
  }

  async function toggleHideRead() {
    await savePrefs({ hide_read: !me.prefs.hide_read });
    // Ricarica il Notiziario e i suoi contatori con la scelta nuova (#95).
    setFilter({});
  }

  // ---- Notifiche ----
  let pushOn = $state(false);
  let pushBusy = $state(false);
  let pushError = $state("");
  let pushInstant = $state(false); // app Android con Firebase (#101)
  const notifyFolders = $derived(me?.prefs?.notify_folders || []);
  const categories = $derived([
    ...data.folders.map((f) => ({ key: String(f.id), name: f.name, color: folderColor(f.color) })),
    { key: "none", name: t("Senza cartella"), color: folderColor("grigio") },
  ]);
  const pushNote = $derived(
    pushError ||
      (pushOn
        ? notifyFolders.length
          ? isNativeApp
            ? pushInstant
              ? t("Arrivano subito. Suono e stile si scelgono nelle impostazioni di Android, separati per notizie ed Edizioni.")
              : t("Il telefono controlla ogni 15 minuti circa, anche con l'app chiusa: Android può rimandare per risparmiare batteria. Suono e stile si scelgono nelle impostazioni di Android, separati per notizie ed Edizioni.")
            : t("Ti avviso quando arriva una notizia per te in queste categorie, al massimo una volta ogni 10 minuti. Sull'icona dell'app compare il numero di non letti.")
          : t("Scegli almeno una categoria importante: ti avviso quando arriva una notizia per te.")
        : isIos() && !isStandalone()
          ? t("Su iPhone le notifiche arrivano solo se l'app è aggiunta alla schermata Home (iOS 16.4 o successivo).")
          : t("Ogni dispositivo si accende a parte: telefono, tablet e computer.")),
  );

  $effect(() => {
    if (active)
      syncPush().then((s) => {
        pushOn = s.on;
        pushError = s.error;
        pushInstant = !!s.instant;
      });
  });

  async function togglePush() {
    pushBusy = true;
    pushError = "";
    try {
      if (pushOn) {
        await disablePush();
        pushOn = false;
        toast(t("Notifiche spente su questo dispositivo"));
      } else {
        const error = await enablePush();
        if (error) pushError = error;
        else {
          pushOn = true;
          toast(t("Notifiche accese su questo dispositivo"));
        }
      }
    } finally {
      pushBusy = false;
    }
  }

  function toggleCategory(key) {
    const next = notifyFolders.includes(key) ? notifyFolders.filter((k) => k !== key) : [...notifyFolders, key];
    savePrefs({ notify_folders: next });
  }

  async function testPush() {
    const error = await sendTestPush();
    toast(error || t("Notifica di prova inviata. Non compare? Controlla le notifiche del sistema per il browser o l'app."));
  }
  const edOn = $derived(Boolean(me?.prefs?.edition));

  // ---- Edizioni (#18, #19) ----
  $effect(() => {
    if (active) loadEditionConfigs();
  });

  function ruleSummary(c) {
    const parts = [];
    const tagNames = c.rules.tags.map((id) => data.tags.find((tg) => tg.id === id)?.name).filter(Boolean).map((n) => "#" + n);
    parts.push(...tagNames);
    parts.push(...c.rules.countries.map((code) => countryName(code)));
    parts.push(...c.rules.folders.map((f) => (f === "none" ? t("Senza cartella") : data.folders.find((x) => String(x.id) === f)?.name)).filter(Boolean));
    parts.push(...c.rules.groups.map((id) => data.interests.groups?.find((g) => g.id === id)?.name).filter(Boolean));
    return parts.length ? parts.join(", ") : t("tutte le notizie");
  }

  async function toggleConfig(c) {
    try {
      await setEditionConfigs(await api(`/edition-configs/${c.id}`, { method: "PATCH", body: { active: !c.active } }));
      toast(c.active ? t("«{name}» spenta", { name: c.name }) : t("«{name}» accesa", { name: c.name }));
    } catch (err) {
      toast(err.message);
    }
  }

  async function removeConfig(c) {
    if (!(await ask(t("Si cancellano anche tutte le sue uscite. Per fermarla e basta, spegnila."), { title: t("Eliminare «{name}»?", { name: c.name }) }))) return;
    try {
      await setEditionConfigs(await api(`/edition-configs/${c.id}`, { method: "DELETE" }));
      toast(t("«{name}» eliminata", { name: c.name }));
    } catch (err) {
      toast(err.message);
    }
  }

  async function newConfig() {
    try {
      const r = await api("/edition-configs", { method: "POST", body: {} });
      await setEditionConfigs(r);
      openSheet("edition-config", r.configs.at(-1));
    } catch (err) {
      toast(err.message);
    }
  }

  const ZONES = (() => {
    try {
      return Intl.supportedValuesOf("timeZone");
    } catch {
      return ["Europe/Rome", "Europe/London", "Europe/Paris", "America/New_York", "America/Los_Angeles", "Asia/Tokyo", "UTC"];
    }
  })();
  const theme = $derived(me?.prefs?.theme || "auto");
  const accent = $derived(me?.prefs?.accent || "galassia");
  const systemAccent = systemAccentState();
  const SYSTEM_NOTES = {
    app: t("Il colore di Material You, preso dallo sfondo del telefono: è quello nel campione. In chiaro e in scuro viene scurito o schiarito quanto basta perché si legga bene."),
    vero: t("Colore del sistema, come lo dà il browser: è quello nel campione. In chiaro e in scuro viene scurito o schiarito quanto basta perché si legga bene."),
    fisso: t("Questo browser non fa conoscere il colore del sistema e dà sempre lo stesso blu (succede con Chrome, Edge e sui telefoni Android). Per un altro colore sceglilo dalla tavolozza."),
    no: t("Questo browser non fa conoscere il colore del sistema: resta il colore Galassia."),
  };
  // Ogni scelta di font è scritta nel suo font, così si vede subito com'è (FONTS in format.js).
  const font = $derived(me?.prefs?.font || "galactic");
  // Font caricato dall'utente (#98).
  const ownFont = $derived(me?.font_file || null);
  let fontBusy = $state(false);
  async function pickFont(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    fontBusy = true;
    if (await setUserFont(file)) toast(t("Font caricato"));
    fontBusy = false;
  }
  async function dropFont() {
    if (await ask(t("Togliere il font «{name}»?", { name: ownFont.name }), { action: t("Togli") })) await setUserFont(null);
  }
  const startPreset = $derived(me?.prefs?.start_preset || "perte");
  let customTimer;
  // Colore personalizzato (#74): si vede subito, si salva quando smetti di muovere il selettore.
  function pickCustom(e) {
    const value = e.target.value.toUpperCase();
    clearTimeout(customTimer);
    customTimer = setTimeout(() => savePrefs({ accent: "custom", accent_custom: value }), 250);
  }
  const lastCheck = $derived(
    data.sources.map((s) => s.last_fetch_at).filter(Boolean).sort().at(-1) || null,
  );
  const ai = $derived(data.interests.ai);
  const aiLabel = $derived(ai?.enabled ? `${ai.kind === "locale" ? t("Locale") : t("Cloud")} · ${ai.label}` : t("Spenta"));
  const TITLES = { main: t("Impostazioni"), password: identities && !identities.has_password ? t("Scegli una password") : t("Cambia password"), sessions: t("Dispositivi collegati"), identities: t("Account collegati") };

  // Le sottopagine (password, dispositivi…) entrano da destra; «Indietro» le anima in Page (#104).
  function go(p) {
    navigate(p === "main" ? null : "push", () => goNow(p));
  }

  function goNow(p) {
    page = p;
    if (p === "sessions") loadSessions();
    if (p === "identities" || p === "password") loadIdentities();
    if (p === "password") {
      pw = { current: "", next: "", repeat: "" };
      pwError = "";
    }
  }

  async function changePassword(e) {
    e.preventDefault();
    pwError = "";
    if (pw.next !== pw.repeat) {
      pwError = t("Le due password nuove non coincidono.");
      return;
    }
    try {
      await api("/me/password", { method: "POST", body: { current: pw.current, new: pw.next } });
      toast(t("Password cambiata. Gli altri dispositivi dovranno rientrare."));
      go("main");
    } catch (err) {
      pwError = err.message;
    }
  }

  // ---- Account del provider collegati (#22) ----
  async function loadIdentities() {
    try {
      identities = await api("/me/identities");
    } catch (err) {
      toast(err.message);
    }
  }

  // Collegato dall'app Android: l'esito arriva dal browser del telefono, senza ricaricare la pagina.
  $effect(() => {
    window.addEventListener("gf-identities", loadIdentities);
    return () => window.removeEventListener("gf-identities", loadIdentities);
  });

  async function unlinkIdentity(i) {
    if (!(await ask(t("Non potrai più entrare con quello finché non lo ricolleghi."), { title: t("Scollegare questo account del provider?"), action: t("Scollega") }))) return;
    try {
      identities = await api(`/me/identities/${i.id}`, { method: "DELETE" });
      toast(t("Account scollegato"));
    } catch (err) {
      toast(err.message);
    }
  }

  async function loadSessions() {
    try {
      sessions = (await api("/me/sessions")).sessions;
    } catch (err) {
      toast(err.message);
    }
  }

  async function endSession(s) {
    await api(`/me/sessions/${s.id}`, { method: "DELETE" });
    toast(t("Dispositivo scollegato"));
    loadSessions();
  }

  function expiry(s) {
    const when = new Date(s.expires_at).toLocaleString(locale(), { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
    return s.remember ? t("ricordato, scade il {when} se non lo usi", { when }) : t("fino alla chiusura del browser, al massimo il {when}", { when });
  }

  function device(ua) {
    const os = /iPhone/.test(ua) ? "iPhone" : /iPad/.test(ua) ? "iPad" : /Android/.test(ua) ? "Android" : /Mac OS X|Macintosh/.test(ua) ? "Mac" : /Windows/.test(ua) ? "Windows" : /Linux/.test(ua) ? "Linux" : t("Dispositivo");
    const br = /Edg\//.test(ua) ? "Edge" : /Firefox\//.test(ua) ? "Firefox" : /Chrome\//.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : "";
    return br ? `${os} · ${br}` : os;
  }

</script>

{#snippet styleChoice(list, value, label, onpick)}
  <div class="theme-styles" role="group" aria-label={label}>
    {#each list as [k, name, bg, card, ink] (k)}
      <button type="button" class="theme-style" aria-pressed={value === k} onclick={() => onpick(k)} style="--ts-bg:{bg};--ts-card:{card};--ts-ink:{ink}">
        <span class="theme-preview" aria-hidden="true"><i></i><i></i></span>{t(name)}
      </button>
    {/each}
  </div>
{/snippet}

{#snippet searchInNav()}{#if page === "main"}<SettingsSearch place="nav" />{/if}{/snippet}

<Page label={t("Impostazioni")} title={page === "main" && view !== "all" && focus ? SECTION_TITLES[focus] : TITLES[page]} {active} {back} nav={NAV} current={page === "main" ? section : "account"} onnav={jump} scrollKey={`${page}-${focus}`} navTop={searchInNav}>
  {#if me}
    {#if page === "main"}
      {#if view === "menu" || view === "all"}<SettingsSearch />{/if}
      {#if view === "menu"}
        <div class="set-group glass-group settings-menu">
          {#each NAV as [key, icon, title] (key)}
            <button type="button" class="set-row as-button section-row" onclick={() => openSection(key)}>
              <span class="section-ico"><Icon name={icon} /></span>
              <span class="section-t"><b>{title}</b><small>{MENU[key]}</small></span>
              <Icon name="chevron" />
            </button>
          {/each}
        </div>
      {/if}
      <!-- Su telefono e tablet Fonti non sta nella Dock: si apre da qui (sul computer è nella barra in alto). -->
      <div hidden={!shows("fonti")} class="set-label compact-only" id="set-fonti">{t("Fonti")}</div>
      <div hidden={!shows("fonti")} class="set-group compact-only">
        <button type="button" class="set-row as-button" onclick={() => switchTab("fonti")}>
          <span>{t("Le tue fonti")}</span><span class="val">{tn(data.sources.length, "1 fonte", "{n} fonti")}</span>
        </button>
        <button type="button" class="link-row" onclick={() => openSheet("add")}><Icon name="plus" />{t("Aggiungi una fonte")}</button>
      </div>

      <div hidden={!shows("account")} class="set-label" id="set-account">{t("Account")}</div>
      <div hidden={!shows("account")} class="set-group">
        <div class="set-row">
          <span class="who"><Avatar user={me} size="sm" /><span><b>{me.display_name}</b><br /><small>{me.is_admin ? t("amministratore") : t("utente")} · @{me.username}</small></span></span>
          <button type="button" class="btn-secondary small" onclick={() => openSheet("profile")}><Icon name="edit" />{t("Nome e avatar")}</button>
        </div>
        {#if me.is_admin}
          <button type="button" class="link-row" onclick={() => openPage("amministrazione")}><Icon name="shield" />{t("Amministrazione")}</button>
        {/if}
        <button type="button" class="link-row" onclick={() => go("password")}><Icon name="key" />{t("Cambia password")}</button>
        {#if session.oidc?.enabled}
          <button type="button" class="link-row" onclick={() => go("identities")}><Icon name="user" />{t("Account collegati")} · {session.oidc.label.replace(/^Entra con /i, "")}</button>
        {/if}
        <button type="button" class="link-row" onclick={() => go("sessions")}><Icon name="devices" />{t("Dispositivi collegati")}</button>
        <button type="button" class="link-row" onclick={logout}><Icon name="logout" />{t("Esci")}</button>
      </div>
      <p hidden={!shows("account")} class="set-note">{t("Ogni utente ha fonti, interessi, letti e salvati propri. I feed in comune vengono scaricati una volta sola.")}</p>

      <div hidden={!shows("edizioni")} class="set-label" id="set-edizioni">{t("Edizioni")}</div>
      <div hidden={!shows("edizioni")} class="set-group">
        {#each editionConfigs.list as c (c.id)}
          <div class="set-row">
            <button type="button" class="preset-name" onclick={() => openSheet("edition-config", c)}>
              <b>{c.name}</b><small>{c.description} · {ruleSummary(c)}</small>
            </button>
            <span class="row-actions">
              <button type="button" class="icon-btn" aria-label={t("Elimina l'Edizione {name}", { name: c.name })} title={t("Elimina")} onclick={() => removeConfig(c)}><Icon name="trash" /></button>
              <button type="button" class="switch" role="switch" aria-checked={c.active} aria-label={t("Edizione {name} attiva", { name: c.name })} onclick={() => toggleConfig(c)}></button>
            </span>
          </div>
        {/each}
        <button type="button" class="link-row" onclick={newConfig}><Icon name="plus" />{editionConfigs.list.length ? t("Nuova Edizione") : t("Crea la tua Edizione")}</button>
        <div class="set-row"><label for="user-tz">{t("Fuso orario")}</label>
          <select class="input" id="user-tz" value={me.prefs.timezone || ""} onchange={(e) => savePrefs({ timezone: e.target.value }).then(loadEditionConfigs)}>
            <option value="">{t("Come il server")}</option>
            {#each ZONES as z}<option value={z}>{z}</option>{/each}
          </select>
        </div>
      </div>
      <p hidden={!shows("edizioni")} class="set-note">{editionConfigs.list.length ? t("Ogni Edizione è una selezione delle notizie con nome, regole (tag, cartelle, nazioni, gruppi di parole) e uscite proprie: ogni giorno, in alcuni giorni della settimana o una volta al mese. Si leggono in Oggi.") : t("Una selezione delle notizie per te, agli orari che scegli, da leggere nell'app (niente email). Senza Edizioni, Oggi mostra solo il Notiziario.")}</p>

      <div hidden={!shows("notifiche")} class="set-label" id="set-notifiche">{t("Notifiche")}</div>
      <div hidden={!shows("notifiche")} class="set-group">
        <div class="set-row"><span>{t("Notifiche su questo dispositivo")}</span>
          <button type="button" class="switch" role="switch" aria-checked={pushOn} aria-label={t("Notifiche su questo dispositivo")} disabled={pushBusy} onclick={togglePush}></button>
        </div>
        {#if pushOn}
          <div class="set-block">
            <span class="label">{t("Categorie importanti")}</span>
            <div class="tags">
              {#each categories as c (c.key)}
                <button type="button" class="tag" aria-pressed={notifyFolders.includes(c.key)} onclick={() => toggleCategory(c.key)}>
                  <span class="dot" style="--topic-c:{c.color}"></span>{c.name}
                </button>
              {/each}
            </div>
          </div>
          {#if edOn}
            <div class="set-row"><span>{t("Quando l'Edizione è pronta")}</span>
              <button type="button" class="switch" role="switch" aria-checked={!!me.prefs.notify_edition} aria-label={t("Notifica quando l'Edizione è pronta")} onclick={() => savePrefs({ notify_edition: !me.prefs.notify_edition })}></button>
            </div>
          {/if}
          <button type="button" class="set-row as-button" onclick={testPush}><span>{t("Invia una notifica di prova")}</span><Icon name="bell" /></button>
        {/if}
      </div>
      <p hidden={!shows("notifiche")} class="set-note">{pushNote}</p>

      <div hidden={!shows("ai")} class="set-label" id="set-ai">{t("AI")}</div>
      <div hidden={!shows("ai")} class="set-group">
        {#if me.is_admin}
          <button type="button" class="set-row as-button" onclick={() => openPage("amministrazione", "ai")}><span>{t("Fornitore")}</span><span class="val">{aiLabel}</span></button>
        {:else}
          <div class="set-row"><span>{t("Fornitore")}</span><span class="val">{aiLabel}</span></div>
        {/if}
      </div>
      <p hidden={!shows("ai")} class="set-note">{ai?.enabled ? t("Filtri e riassunti si scelgono negli Interessi.") : me.is_admin ? t("Filtri e riassunti con un modello locale (Ollama) o con un servizio cloud: si configura in Amministrazione.") : t("L'AI la configura l'amministratore.")}</p>

      <div hidden={!shows("aspetto")} class="set-label" id="set-aspetto">{t("Aspetto")}</div>
      <div hidden={!shows("aspetto")} class="set-group">
        <div class="set-row"><span>{t("Lingua")}</span>
          <div use:glide class="segmented" style="--cols:2" role="group" aria-label={t("Lingua")}>
            {#each LANG_NAMES as [k, l]}
              <button type="button" lang={k} aria-pressed={i18n.lang === k} onclick={() => chooseLang(k)}>{l}</button>
            {/each}
          </div>
        </div>
        <div class="set-row"><span>{t("Tema")}</span>
          <div use:glide class="segmented" style="--cols:3" role="group" aria-label={t("Tema")}>
            {#each [["auto", t("Auto")], ["light", t("Chiaro")], ["dark", t("Scuro")]] as [k, l]}
              <button type="button" aria-pressed={theme === k} onclick={() => savePrefs({ theme: k })}>{l}</button>
            {/each}
          </div>
        </div>
        <div class="set-block">
          <span class="label" id="dark-label">{t("Scuro")}</span>
          {@render styleChoice(DARK_STYLES, me.prefs.dark_style || "notte", t("Variante del tema scuro"), (k) => savePrefs({ dark_style: k }))}
        </div>
        <div class="set-block">
          <span class="label" id="light-label">{t("Chiaro")}</span>
          {@render styleChoice(LIGHT_STYLES, me.prefs.light_style || "neutro", t("Variante del tema chiaro"), (k) => savePrefs({ light_style: k }))}
        </div>
        <div class="set-block">
          <span class="label" id="accent-label">{t("Colore")}</span>
          <div class="swatches one-row" role="group" aria-labelledby="accent-label">
            {#each ACCENTS as c (c.key)}
              <button type="button" class="swatch" style="--sw-l:{c.light};--sw-d:{c.dark}" aria-pressed={accent === c.key} aria-label={t(c.name)} title={t(c.name)} onclick={() => savePrefs({ accent: c.key })}><Icon name="check" /></button>
            {/each}
            <button type="button" class="swatch is-system" aria-pressed={accent === "system"} aria-label={t("Colore del sistema")} title={t("Colore del sistema")} onclick={() => savePrefs({ accent: "system" })}><Icon name="check" /></button>
            <label class="swatch is-custom" class:is-on={accent === "custom"} style="--sw-c:{me.prefs.accent_custom}" title={t("Colore personalizzato")}>
              <Icon name="check" />
              <input type="color" value={me.prefs.accent_custom || "#4F8CFF"} aria-label={t("Colore personalizzato")} oninput={pickCustom} onclick={() => accent !== "custom" && savePrefs({ accent: "custom" })} />
            </label>
          </div>
        </div>
        <div class="set-block">
          <span class="label" id="font-label">{t("Font dell'interfaccia e degli articoli")}</span>
          <div class="tags" role="group" aria-labelledby="font-label">
            {#each FONTS as [k, label, family] (k)}
              <button type="button" class="tag" style="font-family:{family}" aria-pressed={font === k} onclick={() => savePrefs({ font: k })}>{t(label)}</button>
            {/each}
          </div>
        </div>
        {#if session.features.custom_fonts}
          <div class="set-block own-font">
            <span class="label">{t("Il tuo font")}</span>
            {#if ownFont}<p class="own-font-sample" style="font-family:'Galactic User',var(--font-system)"><b>{ownFont.name}</b> {t("Quel vago esopianeta gira a zig-zag fra cento lune: 0123456789")}</p>{/if}
            <div class="own-font-actions">
              <label class="btn-secondary small file-btn" class:is-busy={fontBusy}><Icon name="upload" />{ownFont ? t("Cambia font") : t("Carica un font")}
                <input type="file" accept=".woff2,.ttf,.otf,font/woff2,font/ttf,font/otf" disabled={fontBusy} onchange={pickFont} />
              </label>
              {#if ownFont}<button type="button" class="btn-secondary small danger" onclick={dropFont}><Icon name="trash" />{t("Togli")}</button>{/if}
            </div>
            {#if !ownFont}<span class="own-font-note">{t("Un file .woff2, .ttf o .otf, al massimo 2 MB. Lo vedi solo tu.")}</span>{/if}
          </div>
          {#if ownFont}
            <div class="set-row"><span>{t("Usalo nell'interfaccia")}</span>
              <button type="button" class="switch" role="switch" aria-checked={!!me.prefs.custom_font_ui} aria-label={t("Usalo nell'interfaccia")} onclick={() => savePrefs({ custom_font_ui: !me.prefs.custom_font_ui })}></button>
            </div>
            <div class="set-row"><span>{t("Usalo negli articoli")}</span>
              <button type="button" class="switch" role="switch" aria-checked={!!me.prefs.custom_font_read} aria-label={t("Usalo negli articoli")} onclick={() => savePrefs({ custom_font_read: !me.prefs.custom_font_read })}></button>
            </div>
          {/if}
        {/if}
        <div class="set-row"><span>{t("Dimensione del testo")}</span>
          <div use:glide class="segmented" style="--cols:3" role="group" aria-label={t("Dimensione del testo")}>
            {#each SIZES as [v, l]}
              <button type="button" aria-pressed={(me.prefs.text_size || 1) === v} onclick={() => savePrefs({ text_size: v })}>{t(l)}</button>
            {/each}
          </div>
        </div>
      </div>
      <p hidden={!shows("aspetto")} class="set-note">
        {accent === "system"
          ? SYSTEM_NOTES[systemAccent]
          : t("Lingua, tema, colore, font e dimensione del testo valgono su tutti i tuoi dispositivi. La variante «Scuro» vale con il tema Scuro e con Auto quando il dispositivo è in modo scuro; «Nero» spegne i pixel degli schermi OLED. L'ultimo pallino dei colori apre il selettore: l'app adatta il colore scelto perché si legga in chiaro e in scuro. «Galactic» usa Plus Jakarta Sans per i titoli, Inter per il resto e Newsreader per gli articoli; «Classico» e «Lora» un serif per titoli e articoli; «Sistema» il font del dispositivo, gli altri lo stesso font ovunque. Sui telefoni Android «Sistema» è sempre Roboto, perché i font scelti nelle impostazioni del telefono non arrivano alle app web: prova «Google Sans» o «Noto Sans».")}
      </p>

      <div hidden={!shows("lettura")} class="set-label" id="set-lettura">{t("Lettura")}</div>
      <div hidden={!shows("lettura")} class="set-group">
        <div class="set-block">
          <span class="label" id="start-label">{t("Preset all'apertura del Notiziario")}</span>
          <div class="tags" role="group" aria-labelledby="start-label">
            {#each [...allPresets().map((p) => [p.id, p.name]), ["last", t("L'ultimo usato")]] as [id, label] (id)}
              <button type="button" class="tag" aria-pressed={startPreset === id} onclick={() => savePrefs({ start_preset: id })}>{label}</button>
            {/each}
          </div>
        </div>
      </div>
      <p hidden={!shows("lettura")} class="set-note">{t("I preset si creano e si cancellano dal pannello Filtri del Notiziario. Se non scegli niente, si parte da «Per te».")}</p>
      <div hidden={!shows("lettura")} class="set-group">
        <div class="set-row"><span>{t("Nascondi le notizie lette")}</span>
          <button type="button" class="switch" role="switch" aria-checked={!!me.prefs.hide_read} aria-label={t("Nascondi le notizie lette")} onclick={toggleHideRead}></button>
        </div>
      </div>
      <p hidden={!shows("lettura")} class="set-note">{t("Il Notiziario mostra solo le notizie da leggere, con qualsiasi preset o filtro. Quelle che leggi restano dove sono finché non aggiorni l'elenco, così non spariscono mentre scorri. Salvati, Cerca ed Edizioni mostrano anche quelle lette.")}</p>
      <div hidden={!shows("lettura")} class="set-group">
        <div class="set-row"><span>{t("Nascondi gli articoli senza testo completo")}</span>
          <button type="button" class="switch" role="switch" aria-checked={!!me.prefs.hide_partial} aria-label={t("Nascondi gli articoli senza testo completo")} onclick={toggleHidePartial}></button>
        </div>
      </div>
      <p hidden={!shows("lettura")} class="set-note">{t("Alcuni siti mettono nel feed solo un estratto e non lasciano leggere qui il resto. Con questa opzione i loro articoli non compaiono nel Notiziario, nelle Edizioni e nelle notifiche. Gli articoli salvati restano visibili e quelli appena arrivati si vedono subito, mentre il server prova a scaricare il testo completo.")}</p>
      <!-- Vale solo con il layout da computer: altrove l'articolo si apre sempre a pagina intera (#58). -->
      {#if wide}
        <div hidden={!shows("lettura")} class="set-group">
          <div class="set-row"><span>{t("Articolo sul computer")}</span>
            <div use:glide class="segmented" style="--cols:2" role="group" aria-label={t("Articolo sul computer")}>
              {#each [["colonne", t("Accanto")], ["pagina", t("Pagina intera")]] as [k, l]}
                <button type="button" aria-pressed={(me.prefs.reader_layout || "colonne") === k} onclick={() => savePrefs({ reader_layout: k })}>{l}</button>
              {/each}
            </div>
          </div>
        </div>
        <p hidden={!shows("lettura")} class="set-note">{t("Sul computer l'articolo può stare accanto all'elenco, sempre visibile, oppure aprirsi a pagina intera sopra l'elenco, con più spazio per leggere; «Indietro» o Esc riportano all'elenco. Nelle finestre strette si apre sempre a pagina intera.")}</p>
      {/if}

      <div hidden={!shows("server")} class="set-label" id="set-server">{t("Server")}</div>
      <div hidden={!shows("server")} class="set-group">
        <div class="set-row"><span>{t("Indirizzo")}</span><span class="val">{location.host}</span></div>
        <div class="set-row"><span>{t("Controllo delle fonti")}</span><span class="val">{t("da 15 min a 24 h")}</span></div>
        <div class="set-row"><span>{t("Ultimo controllo")}</span><span class="val">{lastCheck ? timeAgoLong(lastCheck) : "—"}</span></div>
      </div>

      <div hidden={!shows("server")} class="set-label">{t("Dati")}</div>
      <div hidden={!shows("server")} class="set-group"><a class="link-row" href="/api/opml/export" download><Icon name="download" />{t("Esporta le fonti (OPML)")}</a></div>
      <p hidden={!shows("server")} class="set-note">{t("Sola lettura: niente commenti né voti, solo il link all'articolo originale.")}</p>
      <div hidden={!shows("info")} class="set-label" id="set-info">{t("Informazioni")}</div>
      <div hidden={!shows("info")} class="set-group">
        <div class="set-row"><span>{t("Versione dell'app")}</span><span class="val">{APP_VERSION || "—"}</span></div>
        {#if session.version && session.version !== APP_VERSION}
          <div class="set-row"><span>{t("Versione del server")}</span><span class="val">{session.version}</span></div>
        {/if}
        {#if native}
          <div class="set-row"><span>{t("App Android")}</span><span class="val">{native.version || "—"}</span></div>
          <div class="set-row"><span>{t("Server")}</span><span class="val">{native.url?.replace(/^https?:\/\//, "")}</span></div>
          <button type="button" class="link-row" onclick={() => ask(t("L'app torna alla schermata iniziale per scegliere un altro indirizzo."), { title: t("Cambiare server?"), action: t("Cambia server"), danger: false }).then((ok) => ok && changeServer())}><Icon name="devices" />{t("Cambia server")}</button>
        {/if}
        {#if pwa.ready}
          <button type="button" class="link-row" onclick={applyUpdate}><Icon name="refresh" />{t("Aggiorna alla nuova versione")}</button>
        {:else}
          <button type="button" class="link-row" disabled={pwa.checking} onclick={() => checkForUpdate(true)}><Icon name="refresh" />{pwa.checking ? t("Cerco aggiornamenti…") : t("Cerca aggiornamenti")}</button>
        {/if}
      </div>
      <p hidden={!shows("info")} class="set-note">
        {pwa.ready
          ? t("La nuova versione è già scaricata: con «Aggiorna» l'app si ricarica e la usa subito.")
          : pwa.checked && !pwa.checking
            ? t("L'app è aggiornata. Le versioni nuove arrivano da sole: l'app le cerca quando la riapri e ogni ora.")
            : t("Le versioni nuove arrivano da sole: l'app le cerca quando la riapri e ogni ora. Solo icona e nome sulla schermata Home restano quelli dell'installazione: per cambiarli togli l'app dalla Home e aggiungila di nuovo.")}
      </p>
    {:else if page === "password"}
      <form class="form-stack" onsubmit={changePassword}>
        {#if !identities || identities.has_password}
          <div class="field"><label for="pw-cur">{t("Password attuale")}</label><input class="input" id="pw-cur" type="password" autocomplete="current-password" bind:value={pw.current} /></div>
        {:else}
          <p class="set-note top">{t("Sei entrato con il provider e non hai ancora una password: sceglila per poter entrare anche con nome utente e password.")}</p>
        {/if}
        <div class="field"><label for="pw-new">{t("Nuova password")}</label><input class="input" id="pw-new" type="password" autocomplete="new-password" minlength="8" bind:value={pw.next} /></div>
        <div class="field"><label for="pw-rep">{t("Ripeti la nuova password")}</label><input class="input" id="pw-rep" type="password" autocomplete="new-password" minlength="8" bind:value={pw.repeat} /></div>
        <p class="hint">{t("Almeno 8 caratteri. Una frase di più parole è facile da ricordare e difficile da indovinare.")}</p>
        {#if pwError}<p class="form-error" role="alert">{pwError}</p>{/if}
        <button type="submit" class="btn-primary" disabled={(identities?.has_password !== false && !pw.current) || pw.next.length < 8}><Icon name="check" />{t("Cambia password")}</button>
      </form>
    {:else if page === "identities"}
      {#if identities}
        {#if identities.identities.length}
          <div class="set-group">
            {#each identities.identities as i (i.id)}
              <div class="set-row"><span class="feed-name"><b>{i.username || i.email || t("Account collegato")}</b><small>{i.email ? i.email + " · " : ""}{i.issuer}</small></span>
                <button type="button" class="icon-btn" aria-label={t("Scollega questo account")} onclick={() => unlinkIdentity(i)}><Icon name="close" /></button>
              </div>
            {/each}
          </div>
        {:else}
          <p class="set-note top">{t("Nessun account del provider collegato.")}</p>
        {/if}
        <div class="set-group mt">
          <a class="link-row" href="/api/auth/oidc/start?link=1&remember=1" onclick={(e) => followProvider(e, { link: true })}><Icon name="plus" />{t("Collega un account")}</a>
        </div>
        <p class="set-note">{t("Dopo averlo collegato puoi entrare con «{label}» oltre che con la password. Ti porta alla pagina del provider e poi torna qui.", { label: session.oidc.label })}</p>
      {:else}
        <p class="loading">{t("Carico gli account…")}</p>
      {/if}
    {:else if page === "sessions"}
      <div class="set-group">
        {#each sessions as s (s.id)}
          <div class="set-row"><span>{device(s.user_agent)}{#if s.current} <span class="type-tag">{t("questo")}</span>{/if}<br /><small class="muted">{t("ultimo uso {when}", { when: timeAgoLong(s.last_seen_at) })} · {expiry(s)}</small></span>
            {#if !s.current}<button type="button" class="icon-btn" aria-label={t("Scollega questo dispositivo")} onclick={() => endSession(s)}><Icon name="close" /></button>{/if}
          </div>
        {/each}
      </div>
      <p class="set-note">{t("Se perdi un telefono, scollegalo da qui: dovrà rientrare con la password. Ogni utilizzo sposta in avanti la scadenza.")}</p>
    {/if}
  {/if}
</Page>
