<script>
  import { t } from "../lib/i18n.svelte.js";
  // Nuova cartella, oppure modifica (nome, colore) ed eliminazione di una cartella esistente.
  import Icon from "../components/Icon.svelte";
  import Sheet from "../components/Sheet.svelte";
  import { api } from "../lib/api.js";
  import { folderColor } from "../lib/format.js";
  import { ask, closeSheet, data, loadAll, loadSources, toast, ui } from "../lib/store.svelte.js";

  const COLOR_NAMES = { indaco: t("Indaco"), blu: t("Blu"), verde: t("Verde"), viola: t("Viola"), rosa: t("Rosa"), ambra: t("Ambra"), azzurro: t("Azzurro"), grigio: t("Grigio") };
  let folder = $state(null);
  let name = $state("");
  let color = $state(null);

  $effect(() => {
    if (ui.sheet === "folder") {
      // Si legge solo la copia, non «folder»: l'effetto scrive «folder», e rileggerlo lo farebbe
      // ripartire all'infinito, riportando il nome a quello iniziale a ogni tasto (#33).
      const copy = ui.sheetArg ? { ...ui.sheetArg } : null;
      folder = copy;
      name = copy?.name || "";
      color = copy?.color || null;
    }
  });

  async function save(e) {
    e.preventDefault();
    try {
      if (folder) {
        await api(`/folders/${folder.id}`, { method: "PATCH", body: { name, color } });
        toast(t("Cartella aggiornata"));
      } else {
        await api("/folders", { method: "POST", body: { name, color } });
        toast(t("Cartella {name} creata", { name: name.trim() }));
      }
      closeSheet();
      await loadSources();
    } catch (err) {
      toast(err.message);
    }
  }

  async function remove() {
    if (!(await ask(t("Le sue fonti restano, senza cartella."), { title: t("Eliminare la cartella «{name}»?", { name: folder.name }) }))) return;
    try {
      await api(`/folders/${folder.id}`, { method: "DELETE" });
      toast(t("Cartella eliminata"));
      closeSheet();
      await loadAll();
    } catch (err) {
      toast(err.message);
    }
  }
</script>

<Sheet name="folder" title={folder ? t("Cartella") : t("Nuova cartella")}>
  <form class="form-stack" onsubmit={save}>
    <div class="field">
      <label for="folder-name">{t("Nome")}</label>
      <input class="input" id="folder-name" bind:value={name} maxlength="40" placeholder={t("Spazio, Tech, Italia…")} />
    </div>
    <div class="field">
      <span class="label">{t("Colore")}</span>
      <div class="tags">
        {#each data.colors as c}
          <button type="button" class="tag" aria-pressed={color === c} onclick={() => (color = c)}><span class="dot" style="--topic-c:{folderColor(c)}"></span>{COLOR_NAMES[c] || c}</button>
        {/each}
      </div>
    </div>
    <button type="submit" class="btn-primary" disabled={!name.trim()}><Icon name="check" />{folder ? t("Salva") : t("Crea la cartella")}</button>
    {#if folder}
      <button type="button" class="btn-secondary danger" onclick={remove}><Icon name="trash" />{t("Elimina la cartella")}</button>
    {/if}
  </form>
</Sheet>
