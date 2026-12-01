<script>
  // Finestra di conferma dell'app (vedi ask() in store.svelte.js).
  import Icon from "./Icon.svelte";
  import { t } from "../lib/i18n.svelte.js";
  import { answer, confirmation } from "../lib/store.svelte.js";

  let okButton = $state();
  $effect(() => {
    if (confirmation.open) setTimeout(() => okButton?.focus(), 30);
  });

  function onKey(e) {
    if (!confirmation.open) return;
    if (e.key === "Escape") {
      e.stopPropagation();
      e.preventDefault();
      answer(false);
    }
  }
</script>

<svelte:window onkeydowncapture={onKey} />

{#if confirmation.open}
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
  <div class="confirm-scrim" onclick={() => answer(false)}></div>
  <div class="confirm" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title" aria-describedby="confirm-text">
    <h3 id="confirm-title">{confirmation.title}</h3>
    <div id="confirm-text">
      {#each [confirmation.message].flat() as text}<p>{text}</p>{/each}
    </div>
    <div class="confirm-actions" class:is-single={confirmation.info}>
      {#if !confirmation.info}<button type="button" class="btn-secondary" onclick={() => answer(false)}>{t("Annulla")}</button>{/if}
      <button type="button" bind:this={okButton} class={confirmation.danger ? "btn-primary is-danger" : "btn-primary"} onclick={() => answer(true)}>
        {#if confirmation.danger}<Icon name="trash" />{/if}{confirmation.action}
      </button>
    </div>
  </div>
{/if}
