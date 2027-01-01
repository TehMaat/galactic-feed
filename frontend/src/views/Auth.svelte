<script>
  import { locale, t } from "../lib/i18n.svelte.js";
  // Primo avvio, accesso, invito e nuova password: stesso stile della testata del mockup.
  import { onMount } from "svelte";
  import Icon from "../components/Icon.svelte";
  import { api } from "../lib/api.js";
  import { paintStars } from "../lib/art.js";
  import { checkSession, enter, followProvider, session } from "../lib/store.svelte.js";

  let stars = $state();
  let busy = $state(false);
  let error = $state("");
  let f = $state({ code: "", display_name: "", username: "", password: "", repeat: "", remember: false });

  const mode = $derived(session.phase);
  // Accesso con il provider (#22): pulsante sopra il modulo; senza password, solo il pulsante.
  const oidcOn = $derived(mode === "login" && session.oidc?.enabled);
  const passwordOn = $derived(mode !== "login" || session.oidc?.password_login !== false);
  const oidcHref = $derived(`/api/auth/oidc/start?remember=${f.remember ? 1 : 0}`);
  const linkBroken = $derived((mode === "invite" || mode === "reset") && !session.invite);

  onMount(() => {
    const paint = () => stars && paintStars(stars, 214);
    paint();
    window.addEventListener("resize", paint);
    return () => window.removeEventListener("resize", paint);
  });

  async function submit(e) {
    e.preventDefault();
    error = "";
    if ((mode === "reset" || mode === "setup" || mode === "invite") && f.password !== f.repeat) {
      error = t("Le due password non coincidono.");
      return;
    }
    busy = true;
    try {
      let r;
      if (mode === "setup") {
        r = await api("/auth/setup", { method: "POST", body: { code: f.code.trim(), username: f.username.trim(), display_name: f.display_name.trim(), password: f.password } });
      } else if (mode === "login") {
        r = await api("/auth/login", { method: "POST", body: { username: f.username.trim(), password: f.password, remember: f.remember }, quiet401: true });
      } else if (mode === "invite") {
        r = await api(`/invites/${session.token}/accept`, { method: "POST", body: { username: f.username.trim(), display_name: f.display_name.trim(), password: f.password } });
      } else {
        r = await api(`/invites/${session.token}/accept`, { method: "POST", body: { password: f.password } });
      }
      enter(r.user, { goHome: true });
    } catch (err) {
      error = err.message;
    } finally {
      busy = false;
    }
  }

  function toLogin() {
    history.replaceState({ gf: true }, "", "/");
    session.token = null;
    session.invite = null;
    session.inviteError = "";
    session.phase = "loading";
    checkSession();
  }

  const date = new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "long" }).format(new Date());
  const greeting = (() => {
    const h = new Date().getHours();
    return h < 13 ? t("Buongiorno.") : h < 18 ? t("Buon pomeriggio.") : t("Buonasera.");
  })();
</script>

<div class="auth">
  <div class="auth-col">
    <section class="masthead">
      <canvas class="stars" bind:this={stars} aria-hidden="true"></canvas>
      <p class="mast-kicker"><Icon name="orbit" /> galactic feed</p>
      {#if mode === "setup"}
        <h1 class="mast-title">{t("Primo avvio.")}<br />{t("Creiamo l'amministratore.")}</h1>
        <p class="mast-date">{t("Il primo account può invitare gli altri.")}</p>
      {:else if mode === "login"}
        <h1 class="mast-title">{greeting}<br />{t("Entra per leggere.")}</h1>
        <p class="mast-date">{date}</p>
      {:else if mode === "invite"}
        <h1 class="mast-title">{t("Un invito")}<br />{t("per te.")}</h1>
        <p class="mast-date">{session.invite?.invited_by ? t("Da {name}, su Galactic Feed.", { name: session.invite.invited_by }) : t("Su Galactic Feed.")}</p>
      {:else}
        <h1 class="mast-title">{t("Una nuova")}<br />{t("password.")}</h1>
        <p class="mast-date">{session.invite?.username ? t("Per l'account @{username}.", { username: session.invite.username }) : t("Scegline una che ricordi.")}</p>
      {/if}
    </section>

    {#if mode === "login" && session.oidcError}
      <p class="form-error panel" role="alert">{session.oidcError}</p>
    {/if}
    {#if oidcOn}
      <div class="panel form-stack">
        <a class="btn-primary oidc-btn" href={oidcHref} onclick={(e) => followProvider(e, { remember: f.remember })}><Icon name="key" />{session.oidc.label}</a>
        {#if !passwordOn}
          <label class="check">
            <input type="checkbox" bind:checked={f.remember} />
            <span>{t("Ricordami su questo dispositivo")}<small>{t("Senza la casella, chiudendo il browser dovrai rientrare.")}</small></span>
          </label>
          <p class="hint center">{t("L'accesso con password è spento. Se il provider non risponde, l'amministratore può riaccenderlo dal server.")}</p>
        {:else}
          <p class="hint center">{t("Oppure entra con nome utente e password.")}</p>
        {/if}
      </div>
    {/if}
    {#if linkBroken}
      <section class="panel">
        <p class="form-error" role="alert">{session.inviteError || t("Questo link non è valido.")}</p>
        <button type="button" class="btn-secondary" onclick={toLogin}>{t("Vai all'accesso")}</button>
      </section>
    {:else if passwordOn}
      <form class="panel form-stack" onsubmit={submit}>
        {#if mode === "setup"}
          <div class="field">
            <label for="code">{t("Codice di primo avvio")}</label>
            <input class="input mono" id="code" bind:value={f.code} inputmode="numeric" autocomplete="one-time-code" autocapitalize="characters" spellcheck="false" maxlength="12" placeholder="ABCDE23456" required />
            <p class="hint">{t("Lo trovi nel log del server:")} <code>docker compose logs galactic-feed</code></p>
          </div>
        {/if}
        {#if mode === "setup" || mode === "invite"}
          <div class="field">
            <label for="name">{t("Il tuo nome")}</label>
            <input class="input" id="name" bind:value={f.display_name} autocomplete="name" placeholder={t("Come ti chiamano")} maxlength="60" />
          </div>
        {/if}
        {#if mode !== "reset"}
          <div class="field">
            <label for="username">{t("Nome utente")}</label>
            <input class="input" id="username" bind:value={f.username} autocomplete="username" autocapitalize="off" spellcheck="false" required />
            {#if mode !== "login"}<p class="hint">{t("Da 3 a 32 caratteri: lettere, numeri, punto o trattino.")}</p>{/if}
          </div>
        {/if}
        <div class="field">
          <label for="password">{mode === "reset" ? t("Nuova password") : t("Password")}</label>
          <input class="input" id="password" type="password" bind:value={f.password} autocomplete={mode === "login" ? "current-password" : "new-password"} required minlength={mode === "login" ? undefined : 8} />
        </div>
        {#if mode === "login"}
          <label class="check">
            <input type="checkbox" bind:checked={f.remember} />
            <span>{t("Ricordami su questo dispositivo")}<small>{t("Senza la casella, chiudendo il browser dovrai rientrare.")}</small></span>
          </label>
        {/if}
        {#if mode !== "login"}
          <div class="field">
            <label for="repeat">{t("Ripeti la password")}</label>
            <input class="input" id="repeat" type="password" bind:value={f.repeat} autocomplete="new-password" required minlength="8" />
            <p class="hint">{t("Almeno 8 caratteri.")}</p>
          </div>
        {/if}
        {#if error}<p class="form-error" role="alert">{error}</p>{/if}
        <button type="submit" class="btn-primary" disabled={busy}>
          {busy ? t("Un momento…") : mode === "setup" ? t("Crea l'account") : mode === "login" ? t("Entra") : mode === "invite" ? t("Crea il mio account") : t("Salva la password")}
        </button>
        {#if mode === "login"}
          <p class="hint center">{t("Password dimenticata? Chiedi all'amministratore un link per sceglierne una nuova.")}</p>
        {/if}
      </form>
    {/if}
    {#if session.version}<p class="auth-foot">Galactic Feed {session.version}</p>{/if}
  </div>
</div>
