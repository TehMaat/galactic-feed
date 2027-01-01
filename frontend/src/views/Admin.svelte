<script>
  import { locale, t, tn } from "../lib/i18n.svelte.js";
  import { glide } from "../lib/glide.js";
  // Pannello di amministrazione, solo per gli amministratori: tutta la configurazione
  // dell'istanza dall'interfaccia. Ogni impostazione mostra da dove arriva il valore
  // (scelto qui, variabile d'ambiente o predefinito) e si può riportare al predefinito.
  // Restano variabili d'ambiente solo quelle che servono prima dell'avvio (vedi «Stato del sistema»).
  import { navigate } from "../lib/motion.js";
  import Icon from "../components/Icon.svelte";
  import Page from "../components/Page.svelte";
  import AiSettings from "../sheets/AiSettings.svelte";
  import { api } from "../lib/api.js";
  import { ACCENTS, DARK_STYLES, LIGHT_STYLES, COUNTRIES, FONTS, SIZES, bytesLabel, countryName, durationLabel, flag, initials, timeAgoLong } from "../lib/format.js";
  import { ask, loadInterests, loadSources, refreshUserFont, session, toast, ui } from "../lib/store.svelte.js";

  let { active } = $props();

  // main · users · user · access · sources · presets · ai · defaults · status
  let page = $state("main");
  let users = $state([]);
  let invites = $state([]);
  let newLink = $state(null);
  let current = $state(null); // utente scelto nella pagina «user»
  let instance = $state(null); // impostazioni dell'istanza
  let defaults = $state(null); // { prefs, chosen } per i nuovi utenti
  let status = $state(null);
  let newTime = $state("19:00");
  let feeds = $state(null); // feed seguiti, con la nazione (#20)
  let oidcCfg = $state(null); // accesso con il provider (#22), come lo restituisce il server
  let oidcForm = $state(null); // le modifiche in corso
  let oidcBusy = $state(false);
  let oidcTest = $state(null); // { ok, message }
  let presets = $state(null); // gruppi di parole pronti
  let openPreset = $state(null);
  let presetWord = $state("");
  let newPreset = $state("");

  const me = $derived(session.user);
  const TITLES = {
    main: t("Amministrazione"),
    users: t("Utenti e inviti"),
    user: t("Utente"),
    access: t("Sessioni"),
    oidc: t("Accesso con OIDC"),
    fcm: t("Notifiche immediate"),
    sources: t("Fonti e archivio"),
    presets: t("Gruppi di parole pronti"),
    feeds: t("Nazione delle fonti"),
    ai: "AI",
    defaults: t("Nuovi utenti"),
    status: t("Stato del sistema"),
  };
  const SECTIONS = [
    ["users", "user", t("Utenti e inviti"), t("Invita, disattiva, nuove password")],
    ["oidc", "key", t("Accesso con OIDC"), t("Authentik, Authelia, Keycloak, Pocket ID…")],
    ["access", "devices", t("Sessioni"), t("Durata delle sessioni e di «Ricordami»")],
    ["sources", "rss", t("Fonti e archivio"), t("Conservazione, controlli, rete locale")],
    ["presets", "folder", t("Gruppi di parole pronti"), t("Proposti a tutti negli Interessi")],
    ["ai", "spark", "AI", t("Fornitore, modello e limite giornaliero")],
    ["fcm", "bell", t("Notifiche immediate"), t("App Android, con il tuo progetto Firebase")],
    ["defaults", "sliders", t("Predefiniti per i nuovi utenti"), t("Tema, colore, font, Edizione")],
    ["status", "devices", t("Stato del sistema"), t("Versione, spazio, errori recenti")],
  ];

  // A ogni apertura: la sottopagina chiesta (per esempio «ai» dalle Impostazioni) o il menu.
  $effect(() => {
    ui.pageTick;
    if (active) go(typeof ui.pageArg === "string" ? ui.pageArg : "main");
  });

  // Le sottopagine entrano da destra; «Indietro» le anima in Page (#104).
  function go(p) {
    navigate(p === "main" ? null : "push", () => goNow(p));
  }

  function goNow(p) {
    page = p;
    newLink = null;
    if (p === "users") loadUsers();
    if (["users", "access", "sources", "status", "ai"].includes(p)) loadInstance();
    if (p === "main") loadOidc();
    if (p === "defaults") loadDefaults();
    if (p === "presets") loadPresets();
    if (p === "feeds") loadFeeds();
    if (p === "oidc") loadOidc();
    if (p === "status") loadStatus();
    if (p === "fcm") loadFcm();
  }

  function back() {
    go(page === "user" ? "users" : page === "feeds" ? "sources" : "main");
  }

  // ---- Notifiche immediate nell'app Android (#101) ----
  let fcm = $state(null);
  let fcmBusy = $state(false);
  let fcmError = $state("");
  let fcmOk = $state(false);
  async function loadFcm() {
    fcmError = "";
    fcmOk = false;
    try {
      fcm = await api("/admin/fcm");
    } catch (err) {
      toast(err.message);
    }
  }

  async function saveFcm(body, message) {
    fcmBusy = true;
    fcmError = "";
    fcmOk = false;
    try {
      fcm = await api("/admin/fcm", { method: "PUT", body });
      toast(message);
    } catch (err) {
      fcmError = err.message;
    } finally {
      fcmBusy = false;
    }
  }

  async function pickFcm(kind, e) {
    const file = e.target.files?.[0];
    e.target.value = ""; // così lo stesso file si può scegliere di nuovo
    if (!file) return;
    if (file.size > 20000) return (fcmError = t("Questo file è troppo grande per essere quello di Firebase."));
    await saveFcm({ [kind]: await file.text() }, t("File salvato"));
  }

  async function testFcm() {
    fcmBusy = true;
    fcmError = "";
    fcmOk = false;
    try {
      await api("/admin/fcm/test", { method: "POST" });
      fcmOk = true;
    } catch (err) {
      fcmError = err.message;
    } finally {
      fcmBusy = false;
    }
  }

  // ---- Accesso con un provider OIDC (#22) ----
  async function loadOidc() {
    try {
      oidcCfg = await api("/admin/oidc");
      oidcForm = { ...oidcCfg, client_secret: "" };
      oidcTest = null;
    } catch (err) {
      toast(err.message);
    }
  }

  async function saveOidc(e) {
    e?.preventDefault?.();
    oidcBusy = true;
    const keys = ["enabled", "issuer", "client_id", "scopes", "label", "auto_create", "link_email", "link_username", "admin_claim", "admin_value", "password_login", "rp_logout", "app_browser"];
    const body = Object.fromEntries(keys.map((k) => [k, oidcForm[k]]));
    if (oidcForm.client_secret) body.client_secret = oidcForm.client_secret;
    try {
      oidcCfg = await api("/admin/oidc", { method: "PUT", body });
      oidcForm = { ...oidcCfg, client_secret: "" };
      toast(t("Accesso con il provider salvato"));
    } catch (err) {
      toast(err.message);
    } finally {
      oidcBusy = false;
    }
  }

  async function testOidc() {
    await saveOidc();
    oidcBusy = true;
    try {
      oidcTest = await api("/admin/oidc/test", { method: "POST" });
    } catch (err) {
      oidcTest = { ok: false, message: err.message };
    } finally {
      oidcBusy = false;
    }
  }

  // ---- Nazione delle fonti condivise (#20) ----
  async function loadFeeds() {
    try {
      feeds = (await api("/admin/feeds")).feeds;
    } catch (err) {
      toast(err.message);
    }
  }

  async function setFeedCountry(f, value) {
    const country = value === "__auto" ? null : value;
    try {
      feeds = (await api(`/admin/feeds/${f.id}`, { method: "PATCH", body: { country } })).feeds;
      toast(country === null ? t("{title}: nazione automatica", { title: f.title }) : country === "" ? t("{title}: nessuna nazione", { title: f.title }) : `${f.title}: ${countryName(country)}`);
      loadSources();
    } catch (err) {
      toast(err.message);
    }
  }

  // ---- Impostazioni dell'istanza ----
  async function loadInstance() {
    try {
      instance = (await api("/admin/settings")).settings;
    } catch (err) {
      toast(err.message);
    }
  }

  async function saveInstance(key, value, message) {
    try {
      instance = (await api("/admin/settings", { method: "PATCH", body: { [key]: value } })).settings;
      toast(message);
      if (key === "default_interval") loadSources();
      if (key === "ai_sources") loadInterests();
      if (key in session.features) {
        session.features[key] = instance[key].value;
        refreshUserFont();
      }
    } catch (err) {
      toast(err.message);
    }
  }

  function valueLabel(opt, value) {
    if (opt.kind === "bool") return value ? "sì" : "no";
    if (opt.kind === "timezone") return value;
    return durationLabel(value, opt.unit);
  }

  function originNote(opt) {
    const fallback = valueLabel(opt, opt.env_value ?? opt.default);
    if (opt.origin === "gui") return opt.env_value != null ? t("Scelto qui. Senza questa scelta: {fallback} (variabile {env}).", { fallback, env: opt.env }) : t("Scelto qui. Senza questa scelta: {fallback}.", { fallback });
    if (opt.origin === "env") return t("Dalla variabile d'ambiente {env}: cambiandolo qui vale la scelta fatta qui.", { env: opt.env });
    return t("Valore predefinito.");
  }

  function choicesOf(opt) {
    return opt.choices.includes(opt.value) ? opt.choices : [...opt.choices, opt.value].sort((a, b) => a - b);
  }

  // Fusi orari: quelli che il browser conosce, oppure i più comuni.
  const ZONES = (() => {
    try {
      return Intl.supportedValuesOf("timeZone");
    } catch {
      return ["Europe/Rome", "Europe/London", "Europe/Paris", "Europe/Berlin", "Europe/Madrid", "America/New_York", "America/Los_Angeles", "Asia/Tokyo", "UTC"];
    }
  })();
  const zonesWith = (z) => (ZONES.includes(z) ? ZONES : [z, ...ZONES]);

  // ---- Utenti e inviti ----
  async function loadUsers() {
    try {
      const [u, i] = await Promise.all([api("/admin/users"), api("/admin/invites")]);
      users = u.users;
      invites = i.invites.filter((x) => x.status === "valido");
    } catch (err) {
      toast(err.message);
    }
  }

  async function invite() {
    try {
      const r = await api("/admin/invites", { method: "POST", body: {} });
      newLink = r.invite;
      await loadUsers();
    } catch (err) {
      toast(err.message);
    }
  }

  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      toast(t("Link copiato"));
    } catch {
      toast(t("Copia non riuscita: tieni premuto sul link per copiarlo"));
    }
  }

  async function share(link) {
    try {
      await navigator.share({ title: "Galactic Feed", text: t("Ti invito su Galactic Feed"), url: link });
    } catch {
      /* condivisione annullata */
    }
  }

  async function revoke(inv) {
    await api(`/admin/invites/${inv.id}`, { method: "DELETE" });
    toast(t("Invito annullato"));
    loadUsers();
  }

  // Come entra un utente: account locale (password), provider OIDC o tutti e due.
  function accessLabel(u) {
    if (u.has_password && u.linked_identities) return t("password e OIDC");
    if (u.linked_identities) return "OIDC";
    return "password";
  }

  function openUser(u) {
    current = u;
    newLink = null;
    page = "user";
  }

  async function updateUser(changes, message) {
    try {
      const r = await api(`/admin/users/${current.id}`, { method: "PATCH", body: changes });
      current = r.user;
      toast(message);
      loadUsers();
    } catch (err) {
      toast(err.message);
    }
  }

  async function resetLink() {
    try {
      const r = await api(`/admin/users/${current.id}/reset`, { method: "POST" });
      newLink = r.invite;
    } catch (err) {
      toast(err.message);
    }
  }

  async function removeUser() {
    if (!(await ask(t("Fonti, interessi e salvati di questo utente spariscono."), { title: t("Eliminare l'account di {name}?", { name: current.display_name }) }))) return;
    try {
      await api(`/admin/users/${current.id}`, { method: "DELETE" });
      toast(t("Utente eliminato"));
      go("users");
    } catch (err) {
      toast(err.message);
    }
  }

  // ---- Predefiniti per i nuovi utenti ----
  async function loadDefaults() {
    try {
      defaults = await api("/admin/defaults");
    } catch (err) {
      toast(err.message);
    }
  }

  async function saveDefault(changes) {
    // Si mandano tutte le scelte già fatte più quella nuova: il server le sostituisce in blocco.
    const chosen = Object.fromEntries(defaults.chosen.map((k) => [k, defaults.prefs[k]]));
    try {
      defaults = await api("/admin/defaults", { method: "PUT", body: { ...chosen, ...changes } });
      toast(t("Predefinito salvato: vale per i nuovi utenti"));
    } catch (err) {
      toast(err.message);
    }
  }

  async function resetDefaults() {
    try {
      defaults = await api("/admin/defaults", { method: "PUT", body: {} });
      toast(t("Tornati i valori predefiniti dell'app"));
    } catch (err) {
      toast(err.message);
    }
  }

  function addDefaultTime() {
    const times = defaults.prefs.edition_times;
    if (!newTime || times.includes(newTime)) return;
    saveDefault({ edition_times: [...times, newTime] });
  }

  function removeDefaultTime(time) {
    const times = defaults.prefs.edition_times;
    if (times.length === 1) return toast(t("Serve almeno un orario"));
    saveDefault({ edition_times: times.filter((x) => x !== time) });
  }

  // ---- Gruppi di parole pronti ----
  async function loadPresets() {
    try {
      presets = (await api("/admin/presets")).presets;
    } catch (err) {
      toast(err.message);
    }
  }

  async function presetRequest(path, options, message) {
    try {
      presets = (await api(path, options)).presets;
      if (message) toast(message);
      return true;
    } catch (err) {
      toast(err.message);
      return false;
    }
  }

  function patchPreset(p, changes, message) {
    return presetRequest(`/admin/presets/${p.id}`, { method: "PATCH", body: changes }, message);
  }

  function addPresetWord(e, p) {
    e.preventDefault();
    const word = presetWord.trim();
    if (!word) return;
    presetWord = "";
    patchPreset(p, { words: [...p.words, word] }, t("«{word}» aggiunta a {name}", { word, name: p.name }));
  }

  function renamePreset(p, value) {
    const name = value.trim();
    if (name && name !== p.name) patchPreset(p, { name }, t("Rinominato in {name}", { name }));
  }

  async function removePreset(p) {
    if (!p.builtin && !(await ask(t("Chi l'ha già preso tiene la sua copia."), { title: t("Eliminare il gruppo pronto «{name}»?", { name: p.name }) }))) return;
    if (await presetRequest(`/admin/presets/${p.id}`, { method: "DELETE" }, p.builtin ? t("{name} nascosto", { name: p.name }) : t("{name} eliminato", { name: p.name }))) openPreset = null;
  }

  async function createPreset(e) {
    e.preventDefault();
    const name = newPreset.trim();
    if (!name) return;
    if (await presetRequest("/admin/presets", { method: "POST", body: { name, words: [] } }, t("Gruppo «{name}» creato: aggiungi le parole", { name }))) {
      newPreset = "";
      openPreset = presets.find((x) => x.name.toLowerCase() === name.toLowerCase())?.id ?? null;
    }
  }

  // ---- Stato del sistema ----
  async function loadStatus() {
    try {
      status = await api("/admin/status");
    } catch (err) {
      toast(err.message);
    }
  }
</script>

{#snippet linkBox(link)}
  <div class="link-box">
    <input class="input mono" readonly value={link.url} aria-label={t("Link")} onfocus={(e) => e.target.select()} />
    <div class="link-actions">
      <button type="button" class="btn-secondary" onclick={() => copy(link.url)}><Icon name="copy" />{t("Copia")}</button>
      {#if navigator.share}<button type="button" class="btn-secondary" onclick={() => share(link.url)}><Icon name="upload" />{t("Condividi")}</button>{/if}
    </div>
    <p class="set-note">{t("Valido fino a {when} e utilizzabile una volta sola. Mandalo solo alla persona interessata.", { when: new Date(link.expires_at).toLocaleString(locale(), { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" }) })}</p>
  </div>
{/snippet}

<!-- Un'impostazione dell'istanza: valore, origine e ritorno al predefinito. -->
{#snippet option(key, label, note, suffix = "")}
  {@const opt = instance[key]}
  <div class="set-group">
    {#if opt.kind === "bool"}
      <div class="set-row"><span>{label}</span>
        <button type="button" class="switch" role="switch" aria-checked={opt.value} aria-label={label}
          onclick={() => saveInstance(key, !opt.value, `${label}: ${opt.value ? t("no") : t("sì")}`)}></button>
      </div>
    {:else if opt.kind === "timezone"}
      <div class="set-row"><label for="opt-{key}">{label}</label>
        <select class="input" id="opt-{key}" value={opt.value} onchange={(e) => saveInstance(key, e.target.value, t("Fuso orario: {zone}", { zone: e.target.value }))}>
          {#each zonesWith(opt.value) as z}<option value={z}>{z}</option>{/each}
        </select>
      </div>
    {:else}
      <div class="set-row"><label for="opt-{key}">{label}</label>
        <select class="input" id="opt-{key}" value={opt.value} onchange={(e) => saveInstance(key, Number(e.target.value), `${label}: ${durationLabel(Number(e.target.value), opt.unit)}`)}>
          {#each choicesOf(opt) as n}<option value={n}>{durationLabel(n, opt.unit)}{suffix}</option>{/each}
        </select>
      </div>
    {/if}
    {#if opt.origin === "gui"}
      <button type="button" class="set-row as-button" onclick={() => saveInstance(key, null, t("{label}: valore predefinito", { label }))}><span>{t("Torna al valore predefinito")}</span><Icon name="refresh" /></button>
    {/if}
  </div>
  <p class="set-note">{note} {originNote(opt)}</p>
{/snippet}

{#snippet styleChoice(list, value, label, onpick)}
  <div class="theme-styles" role="group" aria-label={label}>
    {#each list as [k, name, bg, card, ink] (k)}
      <button type="button" class="theme-style" aria-pressed={value === k} onclick={() => onpick(k)} style="--ts-bg:{bg};--ts-card:{card};--ts-ink:{ink}">
        <span class="theme-preview" aria-hidden="true"><i></i><i></i></span>{t(name)}
      </button>
    {/each}
  </div>
{/snippet}

{#snippet sectionSub(key, sub)}
  {#if key === "oidc" && oidcCfg}{oidcCfg.enabled ? `${t("Attivo")} · ${tn(oidcCfg.linked_users, "1 utente collegato", "{n} utenti collegati")}` : t("Spento · la password resta sempre")}{:else}{sub}{/if}
{/snippet}

<Page label={t("Amministrazione")} title={TITLES[page]} {active} back={page === "main" ? null : back}
  nav={SECTIONS.map(([k, icon, label]) => [k, icon, label])} current={page === "user" ? "users" : page === "feeds" ? "sources" : page} onnav={go} scrollKey={page}>
  {#if me?.is_admin}
    {#if page === "main"}
      <div class="set-group">
        {#each SECTIONS as [key, icon, label, sub] (key)}
          <button type="button" class="set-row as-button" onclick={() => go(key)}>
            <span class="admin-entry"><Icon name={icon} /><span><b>{label}</b><small>{@render sectionSub(key, sub)}</small></span></span>
            <Icon name="chevron" />
          </button>
        {/each}
      </div>
      <p class="set-note">{t("Valgono per tutta l'istanza e per tutti gli utenti, subito e senza riavviare il server. Le preferenze personali restano nelle Impostazioni di ognuno.")}</p>
    {:else if page === "users"}
      <div class="set-label">{t("Invita")}</div>
      <div class="set-group">
        <button type="button" class="link-row" onclick={invite}><Icon name="plus" />{t("Crea un link d'invito")}</button>
      </div>
      {#if newLink}{@render linkBox(newLink)}{/if}
      {#if invites.length}
        <div class="set-label">{t("Inviti in attesa")}</div>
        <div class="set-group">
          {#each invites as inv (inv.id)}
            <div class="set-row"><span>{inv.kind === "reset" ? t("Nuova password per {user}", { user: inv.target_user }) : t("Invito")}<br /><small class="muted">{t("scade")} {new Date(inv.expires_at).toLocaleString(locale(), { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}</small></span>
              <button type="button" class="icon-btn" aria-label={t("Annulla l'invito")} onclick={() => revoke(inv)}><Icon name="close" /></button></div>
          {/each}
        </div>
      {/if}
      <div class="set-label">{t("Utenti")}</div>
      <div class="set-group">
        {#each users as u (u.id)}
          <button type="button" class="set-row as-button" onclick={() => openUser(u)}>
            <span class="who"><span class="user-av">{initials(u.display_name)}</span><span><b>{u.display_name}</b><br /><small>{u.is_admin ? t("amministratore") : t("utente")} · {accessLabel(u)}{u.disabled ? ` · ${t("disattivato")}` : ""} · {u.last_seen_at ? t("ultimo accesso {when}", { when: timeAgoLong(u.last_seen_at) }) : t("mai entrato")}</small></span></span>
            <Icon name="chevron" />
          </button>
        {/each}
      </div>
      {#if instance}
        <div class="set-label">{t("Link")}</div>
        {@render option("custom_fonts", t("Font personali"), t("Ogni utente può caricare un suo file di font da Impostazioni → Aspetto. Spegnendolo i file restano, ma non si usano."))}
        {@render option("invite_hours", t("Validità dei link"), t("Per gli inviti e per i link che servono a scegliere una nuova password."))}
      {/if}
    {:else if page === "user" && current}
      <div class="set-group">
        <div class="set-row"><span class="who"><span class="user-av">{initials(current.display_name)}</span><span><b>{current.display_name}</b><br /><small>@{current.username} · {current.is_admin ? t("amministratore") : t("utente")} · {accessLabel(current)}{current.disabled ? ` · ${t("disattivato")}` : ""}</small></span></span></div>
      </div>
      {#if current.id === me.id}
        <p class="set-note">{t("Questo sei tu. Un altro amministratore può cambiare i tuoi permessi.")}</p>
      {:else}
        <div class="set-label">{t("Azioni")}</div>
        <div class="set-group">
          <button type="button" class="link-row" onclick={resetLink}><Icon name="key" />{t("Link per una nuova password")}</button>
          <button type="button" class="link-row" onclick={() => updateUser({ is_admin: !current.is_admin }, current.is_admin ? t("Non è più amministratore") : t("Ora è amministratore"))}><Icon name="user" />{current.is_admin ? t("Togli i permessi di amministratore") : t("Rendi amministratore")}</button>
          <button type="button" class="link-row" onclick={() => updateUser({ disabled: !current.disabled }, current.disabled ? t("Account riattivato") : t("Account disattivato"))}><Icon name="eye-off" />{current.disabled ? t("Riattiva l'account") : t("Disattiva l'account")}</button>
          <button type="button" class="link-row danger" onclick={removeUser}><Icon name="trash" />{t("Elimina l'account")}</button>
        </div>
        {#if newLink}{@render linkBox(newLink)}{/if}
        <p class="set-note">{current.linked_identities && !current.has_password
          ? t("Entra con il provider OIDC. Con il link per una nuova password può entrare anche con nome utente e password.")
          : current.linked_identities ? t("Entra con la password oppure con il provider OIDC.") : t("Account locale: entra con nome utente e password.")}
          {current.is_admin && current.admin_via_group ? " " + t("Amministratore grazie al gruppo del provider.") : ""}</p>
      {/if}
    {:else if page === "access"}
      {#if instance}
        <div class="set-label">{t("Con «Ricordami»")}</div>
        {@render option("remember_days", t("La sessione dura"), t("Dall'ultima volta che si usa l'app su quel dispositivo."))}
        <div class="set-label">{t("Senza «Ricordami»")}</div>
        {@render option("session_hours", t("Esce dopo"), t("La sessione finisce anche chiudendo il browser."), " " + t("senza usarla"))}
        <p class="set-note">{t("Le nuove durate valgono subito; le sessioni già aperte si adeguano al prossimo utilizzo.")}</p>
      {:else}
        <p class="loading">{t("Carico le impostazioni…")}</p>
      {/if}
    {:else if page === "oidc"}
      {#snippet oidcSwitch(key, label)}
        <div class="set-row"><span>{label}</span>
          <button type="button" class="switch" role="switch" aria-checked={!!oidcForm[key]} aria-label={label} onclick={() => (oidcForm[key] = !oidcForm[key])}></button>
        </div>
      {/snippet}
      <div class="oidc-intro">
        <Icon name="key" />
        <p>{t("Aggiunge il pulsante «Entra con …» nella pagina di accesso.")} <b>{t("Non sostituisce gli account locali")}</b>{t(": l'amministratore creato al primo avvio e gli utenti invitati continuano a entrare con nome utente e password. Gli utenti del provider sono account a parte, che rendi amministratori da")} <button type="button" class="inline-link" onclick={() => go("users")}>{t("Utenti e inviti")}</button>.</p>
      </div>
      {#if oidcForm}
        <form class="form-stack" onsubmit={saveOidc}>
          <div class="set-group">{@render oidcSwitch("enabled", t("Accesso con il provider"))}</div>
          <div class="field"><label for="oidc-issuer">Issuer</label>
            <input class="input" id="oidc-issuer" bind:value={oidcForm.issuer} placeholder="https://auth.example.org/application/o/galactic-feed/" autocapitalize="off" spellcheck="false" inputmode="url" />
            <p class="hint">{t("L'indirizzo del provider: l'app legge da sola /.well-known/openid-configuration. Funziona con Authentik, Authelia, Keycloak, Pocket ID e gli altri provider OpenID Connect.")}</p></div>
          <div class="field"><label for="oidc-client">Client ID</label>
            <input class="input" id="oidc-client" bind:value={oidcForm.client_id} autocapitalize="off" spellcheck="false" /></div>
          <div class="field"><label for="oidc-secret">Client secret</label>
            <input class="input" id="oidc-secret" type="password" autocomplete="new-password" bind:value={oidcForm.client_secret}
              placeholder={oidcCfg.has_secret ? t("Salvato: lascia vuoto per non cambiarlo") : t("Il segreto del client")} />
            <p class="hint">{t("Salvato cifrato; non viene mai mostrato né restituito.")}</p></div>
          <div class="field"><label for="oidc-redirect">{t("Indirizzo di ritorno (da copiare nel provider)")}</label>
            <input class="input mono" id="oidc-redirect" readonly value={oidcCfg.redirect_uri} onfocus={(e) => e.target.select()} />
            <p class="hint">{t("Si basa su PUBLIC_URL. Nel provider va registrato esattamente così.")}</p></div>
          <div class="field"><label for="oidc-scopes">Scope</label>
            <input class="input" id="oidc-scopes" bind:value={oidcForm.scopes} autocapitalize="off" spellcheck="false" /></div>
          <div class="field"><label for="oidc-label">{t("Testo del pulsante")}</label>
            <input class="input" id="oidc-label" bind:value={oidcForm.label} maxlength="40" placeholder={t("Entra con Authentik")} /></div>

          <span class="sublabel">{t("Utenti")}</span>
          <div class="set-group">
            {@render oidcSwitch("auto_create", t("Crea gli utenti al primo accesso"))}
            {@render oidcSwitch("link_email", t("Collega gli utenti con la stessa email verificata"))}
            {@render oidcSwitch("link_username", t("Collega gli utenti con lo stesso nome utente"))}
          </div>
          <p class="hint">{t("Senza la creazione automatica serve ancora un invito; poi ognuno collega il suo account da Impostazioni → Account collegati. Il collegamento automatico non tocca mai gli amministratori: l'amministratore locale resta un account a parte (se vuoi, lo colleghi a mano dalle sue Impostazioni).")}</p>
          <div class="two-selects">
            <div class="field"><label for="oidc-claim">{t("Claim dei gruppi")}</label><input class="input" id="oidc-claim" bind:value={oidcForm.admin_claim} placeholder="groups" autocapitalize="off" spellcheck="false" /></div>
            <div class="field"><label for="oidc-admin">{t("Gruppo degli amministratori")}</label><input class="input" id="oidc-admin" bind:value={oidcForm.admin_value} placeholder="galactic-admin" autocapitalize="off" spellcheck="false" /></div>
          </div>
          <p class="hint">{t("Facoltativo: chi è nel gruppo diventa amministratore. Uscendo dal gruppo perde solo i permessi che gli aveva dato il gruppo: chi rendi amministratore a mano da Utenti e inviti resta tale.")}</p>

          <span class="sublabel">{t("Uscita")}</span>
          <div class="set-group">
            {@render oidcSwitch("rp_logout", t("Uscendo, esci anche dal provider"))}
          </div>

          <span class="sublabel">{t("App Android")}</span>
          <div class="set-group">
            {@render oidcSwitch("app_browser", t("Entra dal browser del telefono"))}
          </div>
          <p class="hint">{t("Nell'app Android l'accesso si apre nel browser del telefono, dove ci sono già i tuoi accessi e le passkey, e poi torna nell'app. Spento, resta dentro l'app: alcuni provider, come Google, non lo permettono.")}</p>

          <details class="advanced">
            <summary>{t("Avanzate: solo provider")}</summary>
            <div class="set-group">
              {@render oidcSwitch("password_login", t("Accesso anche con nome utente e password"))}
            </div>
            <p class="hint">{t("Lascialo acceso per tenere l'accesso locale. Spento, nella pagina di accesso resta solo il pulsante del provider; serve almeno un amministratore collegato al provider (ora: {n}). Se il provider non risponde:", { n: oidcCfg.linked_admins })} <code>docker compose exec galactic-feed python -m app.emergency</code> {t("riaccende la password, oppure la variabile EMERGENCY_PASSWORD_LOGIN=true.")}{#if oidcCfg.emergency} {t("Adesso è attiva.")}{/if}</p>
          </details>

          <button type="submit" class="btn-primary" disabled={oidcBusy}><Icon name="check" />{t("Salva")}</button>
          <button type="button" class="btn-secondary" disabled={oidcBusy || !oidcForm.issuer || !oidcForm.client_id} onclick={testOidc}><Icon name="refresh" />{t("Prova la configurazione")}</button>
          {#if oidcTest}<p class={oidcTest.ok ? "form-ok" : "form-error"} role="status">{oidcTest.message}</p>{/if}
          <p class="set-note">{tn(oidcCfg.linked_users, "1 utente collegato al provider.", "{n} utenti collegati al provider.")}</p>
        </form>
      {:else}
        <p class="loading">{t("Carico l'accesso con il provider…")}</p>
      {/if}
    {:else if page === "fcm"}
      {#snippet fcmFile(kind, name, value, help)}
        <div class="set-row"><span class="feed-name"><b>{name}</b><small>{value || help}</small></span>
          {#if value}
            <button type="button" class="icon-btn" aria-label={t("Togli {name}", { name })} disabled={fcmBusy} onclick={() => saveFcm({ [kind]: "" }, t("File tolto"))}><Icon name="close" /></button>
          {:else}
            <label class="btn-secondary small file-btn">{t("Scegli")}<input type="file" accept=".json,application/json" aria-label={name} disabled={fcmBusy} onchange={(e) => pickFcm(kind, e)} /></label>
          {/if}
        </div>
      {/snippet}
      {#if fcm}
        <p class="set-note top">{t("Senza, l'app Android controlla le notifiche ogni 15 minuti. Con un tuo progetto Firebase (gratuito) il server sveglia subito i telefoni: Google sa quando, non che cosa dice la notifica.")}</p>
        <div class="set-group">
          <div class="set-row"><span>{t("Notifiche immediate")}</span>
            <button type="button" class="switch" role="switch" aria-checked={fcm.enabled} aria-label={t("Notifiche immediate")} disabled={fcmBusy || (!fcm.enabled && !(fcm.project && fcm.account))} onclick={() => saveFcm({ enabled: !fcm.enabled }, fcm.enabled ? t("Notifiche immediate spente") : t("Notifiche immediate accese"))}></button>
          </div>
        </div>
        <div class="set-label">{t("File di Firebase")}</div>
        <div class="set-group">
          {@render fcmFile("app", "google-services.json", fcm.project, t("Impostazioni progetto → Generali → Le tue app"))}
          {@render fcmFile("key", t("Chiave dell'account di servizio"), fcm.account, t("Impostazioni progetto → Account di servizio → Genera nuova chiave privata"))}
        </div>
        <p class="set-note">{t("Nel progetto aggiungi un'app Android con questo nome di pacchetto:")} <code>{fcm.package}</code>. {t("La chiave si salva cifrata e non torna mai indietro.")}</p>
        {#if fcm.project && fcm.account}
          <button type="button" class="btn-secondary" disabled={fcmBusy} onclick={testFcm}><Icon name="refresh" />{t("Prova la configurazione")}</button>
        {/if}
        {#if fcmError}<p class="form-error" role="alert">{fcmError}</p>{/if}
        {#if fcmOk}<p class="form-ok" role="status">{t("Firebase risponde e accetta la chiave.")}</p>{/if}
        <p class="set-note">{t("Telefoni con le notifiche accese: {n}. Raggiungibili subito: {ready}. Gli altri si aggiungono al loro prossimo controllo, o restano sui 15 minuti se non hanno i servizi di Google.", { n: fcm.phones, ready: fcm.phones_ready })}</p>
      {:else}
        <p class="loading">{t("Carico le impostazioni…")}</p>
      {/if}
    {:else if page === "sources"}
      {#if instance}
        <div class="set-label">{t("Archivio")}</div>
        {@render option("retention_days", t("Conserva gli articoli"), t("Dopo, quelli non salvati si cancellano. I salvati restano sempre."))}
        <div class="set-label">{t("Fonti nuove")}</div>
        {@render option("default_interval", t("Controlla ogni"), t("Proposto per le fonti aggiunte da ora, anche con l'OPML. Ognuno lo può cambiare per le sue fonti."))}
        <div class="set-label">{t("Rete")}</div>
        {@render option("block_private_networks", t("Vieta le fonti nella rete locale"), t("Con il sì non si possono seguire indirizzi della rete di casa (192.168.…, 10.…, localhost)."))}
        <div class="set-label">{t("Nazioni")}</div>
        <div class="set-group">
          <button type="button" class="set-row as-button" onclick={() => go("feeds")}><span>{t("Nazione delle fonti condivise")}</span><Icon name="chevron" /></button>
        </div>
        <p class="set-note">{t("L'app la propone dal dominio e dalla lingua del feed; qui la correggi per tutti. Ognuno può comunque sceglierla per sé.")}</p>
      {:else}
        <p class="loading">{t("Carico le impostazioni…")}</p>
      {/if}
    {:else if page === "feeds"}
      {#if feeds}
        {#if feeds.length}
          <div class="set-group">
            {#each feeds as f (f.id)}
              <div class="set-row"><span class="feed-name"><b>{f.title}</b><small>{tn(f.followers, "1 utente", "{n} utenti")}{f.language ? ` · ${t("lingua {code}", { code: f.language })}` : ""}</small></span>
                <select class="input" aria-label={t("Nazione di {title}", { title: f.title })} value={f.country_admin ?? "__auto"} onchange={(e) => setFeedCountry(f, e.target.value)}>
                  <option value="__auto">{f.country_auto ? `${flag(f.country_auto)} ${countryName(f.country_auto)} (${t("proposta")})` : t("Non riconosciuta")}</option>
                  {#each (f.country_admin && !COUNTRIES.includes(f.country_admin) ? [f.country_admin, ...COUNTRIES] : COUNTRIES) as c (c)}<option value={c}>{flag(c)} {countryName(c)}</option>{/each}
                  <option value="">{t("Nessuna")}</option>
                </select>
              </div>
            {/each}
          </div>
        {:else}
          <p class="set-note">{t("Ancora nessuna fonte seguita.")}</p>
        {/if}
      {:else}
        <p class="loading">{t("Carico le fonti…")}</p>
      {/if}
    {:else if page === "presets"}
      {#if presets}
        <p class="set-note top">{t("Ogni utente li trova negli Interessi e li accende come interesse o per silenziare con un tocco. Le modifiche valgono per chi li prende da adesso: chi li usa già tiene la sua copia.")}</p>
        <div class="set-group">
          {#each presets as p (p.id)}
            <div class="preset" class:is-hidden={p.hidden}>
              <div class="set-row">
                <button type="button" class="preset-name" aria-expanded={openPreset === p.id} onclick={() => (openPreset = openPreset === p.id ? null : p.id)}>
                  <b>{p.name}</b><small>{tn(p.words.length, "1 parola", "{n} parole")}{p.builtin ? ` · ${t("fornito con l'app")}` : ""}</small>
                </button>
                <button type="button" class="switch" role="switch" aria-checked={!p.hidden} aria-label={t("Proponi {name}", { name: p.name })}
                  onclick={() => patchPreset(p, { hidden: !p.hidden }, p.hidden ? t("{name} di nuovo proposto", { name: p.name }) : t("{name} nascosto", { name: p.name }))}></button>
              </div>
              {#if openPreset === p.id}
                <div class="preset-body">
                  <input class="input" value={p.name} aria-label={t("Nome del gruppo")} maxlength="40" onchange={(e) => renamePreset(p, e.target.value)} />
                  <div class="tags">
                    {#each p.words as w (w)}
                      <button type="button" class="tag" aria-label={t("Togli {word}", { word: w })} onclick={() => patchPreset(p, { words: p.words.filter((x) => x !== w) }, t("«{word}» tolta", { word: w }))}>{w}<Icon name="close" /></button>
                    {/each}
                  </div>
                  <form class="add-inline" onsubmit={(e) => addPresetWord(e, p)}>
                    <input bind:value={presetWord} placeholder={t("Parola da aggiungere")} autocomplete="off" aria-label={t("Nuova parola per {name}", { name: p.name })} maxlength="60" />
                    <button type="submit">{t("Aggiungi")}</button>
                  </form>
                  {#if !p.builtin}
                    <button type="button" class="link-row danger" onclick={() => removePreset(p)}><Icon name="trash" />{t("Elimina il gruppo pronto")}</button>
                  {/if}
                </div>
              {/if}
            </div>
          {/each}
        </div>
        <form class="add-inline mt" onsubmit={createPreset}>
          <input bind:value={newPreset} placeholder={t("Nome di un gruppo pronto nuovo")} autocomplete="off" aria-label={t("Nome del nuovo gruppo pronto")} maxlength="40" />
          <button type="submit">{t("Crea")}</button>
        </form>
        <p class="set-note">{t("Quelli forniti con l'app non si cancellano: si spengono e non vengono più proposti.")}</p>
      {:else}
        <p class="loading">{t("Carico i gruppi…")}</p>
      {/if}
    {:else if page === "ai"}
      <AiSettings />
      {#if instance}
        <div class="set-label">{t("Consigli di fonti con ricerca web")}</div>
        {@render option("ai_sources", t("Consigli di fonti"), t("In «Aggiungi una fonte» ognuno può chiedere all'AI siti e canali su un argomento. Con un servizio cloud ogni ricerca web si paga a parte (circa 10 dollari ogni 1.000) e conta sul tetto giornaliero; con un modello locale non c'è la ricerca web."))}
        {#if instance.ai_sources.value}
          {@render option("ai_sources_searches", t("Ricerche web per domanda, al massimo"), t("Più ricerche trovano più fonti, ma costano di più. La stessa domanda entro 24 ore non ne fa altre."))}
        {/if}
        <div class="set-label">{t("Edizione come giornale")}</div>
        {@render option("edition_lead", t("Comincia a scrivere prima dell'orario"), t("I pezzi si scrivono in anticipo, così all'orario l'Edizione è pronta. Un modello locale lento può averne bisogno; un servizio cloud comincia al massimo 15 minuti prima. Quello che manca all'orario si completa dopo."))}
      {/if}
    {:else if page === "defaults"}
      {#if defaults}
        {@const p = defaults.prefs}
        <p class="set-note top">{t("Le preferenze con cui parte chi si iscrive da adesso. Chi ha già un account non cambia; ognuno poi sceglie per sé nelle Impostazioni.")}</p>
        <div class="set-label">{t("Aspetto")}</div>
        <div class="set-group">
          <div class="set-row"><span>{t("Tema")}</span>
            <div use:glide class="segmented" style="--cols:3" role="group" aria-label={t("Tema predefinito")}>
              {#each [["auto", t("Auto")], ["light", t("Chiaro")], ["dark", t("Scuro")]] as [k, l]}
                <button type="button" aria-pressed={p.theme === k} onclick={() => saveDefault({ theme: k })}>{l}</button>
              {/each}
            </div>
          </div>
          <div class="set-block">
            <span class="label">{t("Scuro")}</span>
            {@render styleChoice(DARK_STYLES, p.dark_style, t("Variante del tema scuro predefinita"), (k) => saveDefault({ dark_style: k }))}
          </div>
          <div class="set-block">
            <span class="label">{t("Chiaro")}</span>
            {@render styleChoice(LIGHT_STYLES, p.light_style, t("Variante del tema chiaro predefinita"), (k) => saveDefault({ light_style: k }))}
          </div>
          <div class="set-block">
            <span class="label" id="def-accent">{t("Colore")}</span>
            <div class="swatches" role="group" aria-labelledby="def-accent">
              {#each ACCENTS as c (c.key)}
                <button type="button" class="swatch" style="--sw-l:{c.light};--sw-d:{c.dark}" aria-pressed={p.accent === c.key} aria-label={t(c.name)} title={t(c.name)} onclick={() => saveDefault({ accent: c.key })}><Icon name="check" /></button>
              {/each}
              <button type="button" class="swatch is-system" aria-pressed={p.accent === "system"} aria-label={t("Colore del sistema")} title={t("Colore del sistema")} onclick={() => saveDefault({ accent: "system" })}><Icon name="check" /></button>
            </div>
          </div>
          <div class="set-block">
            <span class="label" id="def-font">{t("Font dell'interfaccia e degli articoli")}</span>
            <div class="tags" role="group" aria-labelledby="def-font">
              {#each FONTS as [k, label, family] (k)}
                <button type="button" class="tag" style="font-family:{family}" aria-pressed={p.font === k} onclick={() => saveDefault({ font: k })}>{t(label)}</button>
              {/each}
            </div>
          </div>
          <div class="set-row"><span>{t("Dimensione del testo")}</span>
            <div use:glide class="segmented" style="--cols:3" role="group" aria-label={t("Dimensione del testo predefinita")}>
              {#each SIZES as [v, l]}
                <button type="button" aria-pressed={p.text_size === v} onclick={() => saveDefault({ text_size: v })}>{t(l)}</button>
              {/each}
            </div>
          </div>
        </div>

        <div class="set-label">{t("Lettura")}</div>
        <div class="set-group">
          <div class="set-row"><span>{t("Unisci i doppioni")}</span>
            <button type="button" class="switch" role="switch" aria-checked={p.dedupe} aria-label={t("Unisci i doppioni")} onclick={() => saveDefault({ dedupe: !p.dedupe })}></button>
          </div>
          <div class="set-row"><span>{t("Tutte le fonti nella card")}</span>
            <button type="button" class="switch" role="switch" aria-checked={p.dedupe && p.card_sources} aria-label={t("Tutte le fonti nella card")} disabled={!p.dedupe} onclick={() => saveDefault({ card_sources: !p.card_sources })}></button>
          </div>
          <div class="set-row"><span>{t("Nascondi le notizie lette")}</span>
            <button type="button" class="switch" role="switch" aria-checked={p.hide_read} aria-label={t("Nascondi le notizie lette")} onclick={() => saveDefault({ hide_read: !p.hide_read })}></button>
          </div>
          <div class="set-row"><span>{t("Nascondi gli articoli senza testo completo")}</span>
            <button type="button" class="switch" role="switch" aria-checked={p.hide_partial} aria-label={t("Nascondi gli articoli senza testo completo")} onclick={() => saveDefault({ hide_partial: !p.hide_partial })}></button>
          </div>
          <div class="set-row"><span>{t("Riassunti automatici")}</span>
            <button type="button" class="switch" role="switch" aria-checked={p.summaries} aria-label={t("Riassunti automatici")} onclick={() => saveDefault({ summaries: !p.summaries })}></button>
          </div>
        </div>

        <div class="set-label">{t("Edizione")}</div>
        <div class="set-group">
          <div class="set-row"><span>{t("Edizione accesa")}</span>
            <button type="button" class="switch" role="switch" aria-checked={p.edition} aria-label={t("Edizione accesa per i nuovi utenti")} onclick={() => saveDefault({ edition: !p.edition })}></button>
          </div>
          <div class="set-block">
            <span class="label">{t("Orari")}</span>
            <div class="tags">
              {#each p.edition_times as time (time)}
                <button type="button" class="tag mono" aria-label={t("Togli l'orario {time}", { time })} onclick={() => removeDefaultTime(time)}>{time}<Icon name="close" /></button>
              {/each}
              {#if p.edition_times.length < 6}
                <span class="time-add">
                  <input type="time" class="input time-input" aria-label={t("Nuovo orario predefinito")} bind:value={newTime} />
                  <button type="button" class="tag" onclick={addDefaultTime}><Icon name="plus" />{t("Orario")}</button>
                </span>
              {/if}
            </div>
          </div>
        </div>
        {#if defaults.chosen.length}
          <div class="set-group mt">
            <button type="button" class="set-row as-button" onclick={resetDefaults}><span>{t("Torna ai predefiniti dell'app")}</span><Icon name="refresh" /></button>
          </div>
        {/if}
        <div class="set-group mt">
          <button type="button" class="set-row as-button" onclick={() => go("presets")}><span>{t("Gruppi di parole pronti")}</span><Icon name="chevron" /></button>
        </div>
        <p class="set-note">{t("I nuovi utenti trovano i gruppi pronti negli Interessi e li accendono con un tocco.")}</p>
      {:else}
        <p class="loading">{t("Carico i predefiniti…")}</p>
      {/if}
    {:else if page === "status"}
      {#if status}
        <div class="set-group">
          <div class="set-row"><span>{t("Versione")}</span><span class="val">{status.version}</span></div>
          <div class="set-row"><span>{t("Utenti")}</span><span class="val">{status.users}</span></div>
          <div class="set-row"><span>{t("Feed")}</span><span class="val">{status.feeds}</span></div>
          <div class="set-row"><span>{t("Articoli")}</span><span class="val">{status.articles}</span></div>
          <div class="set-row"><span>{t("Database")}</span><span class="val">{bytesLabel(status.database_bytes)}</span></div>
          <div class="set-row"><span>{t("Ultimo controllo dei feed")}</span><span class="val">{status.last_fetch_at ? timeAgoLong(status.last_fetch_at) : "—"}</span></div>
          <div class="set-row"><span>{t("Ultimo giro dello scheduler")}</span><span class="val">{status.scheduler_last_run_at ? timeAgoLong(status.scheduler_last_run_at) : "—"}</span></div>
        </div>
        {#if instance}
          <div class="set-label">{t("Orari")}</div>
          {@render option("timezone", t("Fuso orario"), t("Per gli orari dell'Edizione."))}
        {/if}

        <div class="set-label">{t("Errori recenti")}</div>
        {#if status.recent_errors.length || status.ai_error}
          <div class="set-group">
            {#each status.recent_errors as e (e.url)}
              <div class="set-row"><span>{e.title}<br /><small class="muted">{e.error} · {tn(e.followers, "1 utente", "{n} utenti")}</small></span></div>
            {/each}
            {#if status.ai_error}
              <div class="set-row"><span>{t("AI")}<br /><small class="muted">{status.ai_error.message}{status.ai_error.at ? ` · ${timeAgoLong(status.ai_error.at)}` : ""}</small></span></div>
            {/if}
          </div>
          {#if status.feeds_with_errors > status.recent_errors.length}<p class="set-note">{tn(status.feeds_with_errors - status.recent_errors.length, "E un altro feed con errori.", "E altri {n} feed con errori.")}</p>{/if}
        {:else}
          <p class="set-note">{t("Nessun errore: tutti i feed rispondono.")}</p>
        {/if}

        <div class="set-label">{t("Solo all'avvio")}</div>
        <div class="set-group">
          {#each Object.entries(status.environment) as [name, value] (name)}
            <div class="set-row"><span class="mono small">{name}</span><span class="val ellipsis" title={value}>{value}</span></div>
          {/each}
        </div>
        <p class="set-note">{t("Queste si cambiano solo con le variabili d'ambiente nel docker-compose.yml, poi riavviando il container: servono prima che il server parta.")}</p>
      {:else}
        <p class="loading">{t("Carico lo stato…")}</p>
      {/if}
    {/if}
  {/if}
</Page>
