<script>
  // Profilo (#64, #76, #78): chi sei (nome e avatar modificabili; toccando la scheda le impostazioni
  // dell'account, #103), scorciatoie per Salvati, Fonti, Interessi, Impostazioni e Amministrazione, e
  // le statistiche di lettura. Le sezioni delle Impostazioni sono nel loro sottomenù (#102).
  import Avatar from "../components/Avatar.svelte";
  import { t } from "../lib/i18n.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Stats from "../components/Stats.svelte";
  import { data, goPage, goTab, loadStats, openSheet, session } from "../lib/store.svelte.js";

  let { active } = $props();
  const me = $derived(session.user);

  $effect(() => {
    if (active) loadStats();
  });

  const openAccount = () => goPage("impostazioni", "account");
</script>

<section class="view profilo-view" class:is-entering={active} hidden={!active} aria-label={t("Profilo")}>
  {#if me}
    <div class="profilo-grid">
      <div class="profilo-side">
        <div class="me-card glass">
          <button type="button" class="me-edit" onclick={() => openSheet("profile")} aria-label={t("Cambia nome e avatar")}>
            <Avatar user={me} size="lg" /><span class="me-pen"><Icon name="edit" /></span>
          </button>
          <!-- Tutta la scheda apre l'account (#103): il pulsante nel titolo si allarga sulla scheda (::after). -->
          <div class="me-text">
            <h1><button type="button" class="me-account" onclick={openAccount} aria-label="{me.display_name}: account, password, dispositivi">{me.display_name}</button></h1>
            <span class="me-who">@{me.username}{#if me.is_admin}<span class="me-role">{t("Amministratore")}</span>{/if}</span>
          </div>
          <span class="me-go" aria-hidden="true"><Icon name="chevron" /></span>
        </div>

        <nav class="shortcuts" aria-label={t("Le tue sezioni")}>
          <button type="button" class="shortcut glass" onclick={() => goTab("salvati")}><Icon name="bookmark" /><span>{t("Salvati")}</span>{#if data.counts.salvati}<b>{data.counts.salvati}</b>{/if}</button>
          <button type="button" class="shortcut glass" onclick={() => goTab("fonti")}><Icon name="rss" /><span>{t("Fonti")}</span><b>{data.sources.length}</b></button>
          <button type="button" class="shortcut glass" onclick={() => goTab("interessi")}><Icon name="spark" /><span>{t("Interessi")}</span></button>
          <button type="button" class="shortcut glass" onclick={() => goPage("impostazioni")}><Icon name="sliders" /><span>{t("Impostazioni")}</span></button>
          {#if me.is_admin}
            <button type="button" class="shortcut glass" onclick={() => goPage("amministrazione")}><Icon name="shield" /><span>{t("Amministrazione")}</span></button>
          {/if}
        </nav>
      </div>

      <div class="profilo-main">
        <Stats wide />
      </div>
    </div>
  {/if}
</section>
