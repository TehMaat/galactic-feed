<script>
  // Pagina a tutto schermo per le Impostazioni e l'Amministrazione: su telefono e tablet come le altre
  // sezioni, sul computer larga, con l'indice delle sezioni a sinistra (nav) e il contenuto a destra.
  import Icon from "./Icon.svelte";
  import { t } from "../lib/i18n.svelte.js";
  import { docScroll } from "../lib/scroll.js";
  import { navigate } from "../lib/motion.js";

  let { label, title, active, back = null, nav = null, current = null, onnav = null, scrollKey = "", navTop = null, children } = $props();
  let el = $state();

  // Cambiando sottopagina si torna in cima. Su telefono e tablet scorre il documento (#38): lo si sposta
  // solo se questa pagina è quella visibile.
  $effect(() => {
    scrollKey;
    if (!el) return;
    if (!docScroll()) el.scrollTop = 0;
    else if (active) window.scrollTo(0, 0);
  });
</script>

<section bind:this={el} class="view page-view" class:is-entering={active} class:has-nav={!!nav} hidden={!active} aria-label={label}>
  <div class="page-wrap">
    {#if nav}
      <nav class="page-nav" aria-label={t("Sezioni di {page}", { page: label })}>
        <p class="page-nav-title">{label}</p>
        {#if navTop && active}{@render navTop()}{/if}
        {#each nav as [key, icon, text] (key)}
          <button type="button" aria-current={current === key ? "page" : undefined} onclick={() => onnav?.(key)}><Icon name={icon} /><span>{text}</span></button>
        {/each}
      </nav>
    {/if}
    <div class="page-main">
      <header class="page-head">
        {#if back}
          <button type="button" class="back-btn" onclick={() => navigate("pop", back)}><Icon name="back" /><span>{t("Indietro")}</span></button>
        {/if}
        <h2>{title}</h2>
      </header>
      {#if active}{@render children()}{/if}
    </div>
  </div>
</section>
