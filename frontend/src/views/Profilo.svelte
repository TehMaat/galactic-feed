<script>
  // Profilo (#64, #76, #78): chi sei (nome e avatar modificabili; toccando la scheda le impostazioni
  // dell'account, #103), scorciatoie per Salvati, Fonti, Interessi, Impostazioni e Amministrazione, e
  // le statistiche di lettura. Le sezioni delle Impostazioni sono nel loro sottomenù (#102).
  import Avatar from "../components/Avatar.svelte";
  import Icon from "../components/Icon.svelte";
  import Stats from "../components/Stats.svelte";
  import { data, loadStats, openPage, openSheet, session, switchTab } from "../lib/store.svelte.js";

  let { active } = $props();
  const me = $derived(session.user);

  $effect(() => {
    if (active) loadStats();
  });

  const openAccount = () => openPage("impostazioni", "account");
</script>

<section class="view profilo-view" class:is-entering={active} hidden={!active} aria-label="Profilo">
  {#if me}
    <div class="profilo-grid">
      <div class="profilo-side">
        <div class="me-card glass">
          <button type="button" class="me-edit" onclick={() => openSheet("profile")} aria-label="Cambia nome e avatar">
            <Avatar user={me} size="lg" /><span class="me-pen"><Icon name="edit" /></span>
          </button>
          <!-- Tutta la scheda apre l'account (#103): il pulsante nel titolo si allarga sulla scheda (::after). -->
          <div class="me-text">
            <h1><button type="button" class="me-account" onclick={openAccount} aria-label="{me.display_name}: account, password, dispositivi">{me.display_name}</button></h1>
            <span class="me-who">@{me.username}{#if me.is_admin}<span class="me-role">Amministratore</span>{/if}</span>
          </div>
          <span class="me-go" aria-hidden="true"><Icon name="chevron" /></span>
        </div>

        <nav class="shortcuts" aria-label="Le tue sezioni">
          <button type="button" class="shortcut glass" onclick={() => switchTab("salvati")}><Icon name="bookmark" /><span>Salvati</span>{#if data.counts.salvati}<b>{data.counts.salvati}</b>{/if}</button>
          <button type="button" class="shortcut glass" onclick={() => switchTab("fonti")}><Icon name="rss" /><span>Fonti</span><b>{data.sources.length}</b></button>
          <button type="button" class="shortcut glass" onclick={() => switchTab("interessi")}><Icon name="spark" /><span>Interessi</span></button>
          <button type="button" class="shortcut glass" onclick={() => openPage("impostazioni")}><Icon name="sliders" /><span>Impostazioni</span></button>
          {#if me.is_admin}
            <button type="button" class="shortcut glass" onclick={() => openPage("amministrazione")}><Icon name="shield" /><span>Amministrazione</span></button>
          {/if}
        </nav>
      </div>

      <div class="profilo-main">
        <Stats wide />
      </div>
    </div>
  {/if}
</section>
