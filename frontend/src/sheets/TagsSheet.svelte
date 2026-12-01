<script>
  import { t, tn } from "../lib/i18n.svelte.js";
  // Gestione dei tag delle fonti (#17): crea, rinomina, cambia colore, ordina, sceglie quali
  // chip mostrare nei Filtri del Notiziario, unisce due tag, elimina.
  import Icon from "../components/Icon.svelte";
  import Sheet from "../components/Sheet.svelte";
  import { api } from "../lib/api.js";
  import { folderColor } from "../lib/format.js";
  import { ask, data, loadCounts, loadSources, session, savePrefs, toast, ui, dropFilterKey } from "../lib/store.svelte.js";

  let open = $state(null);
  let newName = $state("");

  $effect(() => {
    if (ui.sheet === "tags") open = null;
  });

  async function request(path, options, message) {
    try {
      const r = await api(path, options);
      data.tags = r.tags;
      if (message) toast(message);
      await loadSources();
      loadCounts();
      return true;
    } catch (err) {
      toast(err.message);
      return false;
    }
  }

  const patch = (tag, body, message) => request(`/tags/${tag.id}`, { method: "PATCH", body }, message);

  function rename(tag, value) {
    const name = value.trim();
    if (name && name !== tag.name) patch(tag, { name }, t("Rinominato in #{name}", { name }));
  }

  function move(tag, delta) {
    const ids = data.tags.map((x) => x.id);
    const i = ids.indexOf(tag.id);
    const j = i + delta;
    if (j < 0 || j >= ids.length) return;
    [ids[i], ids[j]] = [ids[j], ids[i]];
    request("/tags/order", { method: "PUT", body: { ids } });
  }

  async function merge(tag, intoId) {
    const into = data.tags.find((x) => x.id === Number(intoId));
    if (!into || !(await ask(t("Le fonti di #{tag} prendono #{into}.", { tag: tag.name, into: into.name }), { title: t("Unire #{tag} a #{into}?", { tag: tag.name, into: into.name }), action: t("Unisci"), danger: false }))) return;
    if (await request(`/tags/${tag.id}/merge`, { method: "POST", body: { into: into.id } }, t("#{tag} unito a #{into}", { tag: tag.name, into: into.name }))) {
      dropFilterKey(`t:${tag.id}`);
      open = null;
    }
  }

  async function remove(tag) {
    if (!(await ask(t("Le fonti restano, senza questo tag."), { title: t("Eliminare il tag #{name}?", { name: tag.name }) }))) return;
    if (await request(`/tags/${tag.id}`, { method: "DELETE" }, t("#{name} eliminato", { name: tag.name }))) {
      dropFilterKey(`t:${tag.id}`);
      open = null;
    }
  }

  async function create(e) {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    if (await request("/tags", { method: "POST", body: { name } }, t("Tag #{name} creato: aggiungilo alle fonti dalla loro scheda", { name }))) newName = "";
  }
</script>

<Sheet name="tags" title={t("Tag delle fonti")}>
  <p class="set-note top">{t("Ogni fonte può avere più tag. I tag accesi compaiono tra gli interessi nei Filtri del Notiziario, nell'ordine di questa lista.")}</p>
  {#if data.tags.length}
    <div class="set-group">
      {#each data.tags as tag, i (tag.id)}
        <div class="preset">
          <div class="set-row">
            <button type="button" class="preset-name" aria-expanded={open === tag.id} onclick={() => (open = open === tag.id ? null : tag.id)}>
              <b><span class="hash-c" style="--topic-c:{folderColor(tag.color)}">#</span>{tag.name}</b><small>{tn(tag.sources, "1 fonte", "{n} fonti")}</small>
            </button>
            <button type="button" class="switch" role="switch" aria-checked={tag.in_feed} aria-label={t("Mostra #{name} nei Filtri del Notiziario", { name: tag.name })}
              onclick={() => patch(tag, { in_feed: !tag.in_feed }, tag.in_feed ? t("#{name} non è più nei Filtri", { name: tag.name }) : t("#{name} nei Filtri del Notiziario", { name: tag.name }))}></button>
          </div>
          {#if open === tag.id}
            <div class="tag-edit">
              <input class="input" value={tag.name} aria-label={t("Nome del tag")} maxlength="30" onchange={(e) => rename(tag, e.target.value)} />
              <div class="color-pick" role="group" aria-label={t("Colore di #{name}", { name: tag.name })}>
                {#each data.colors as c (c)}
                  <button type="button" style="--topic-c:{folderColor(c)}" aria-pressed={tag.color === c} aria-label={c} onclick={() => patch(tag, { color: c })}></button>
                {/each}
              </div>
              <div class="tags">
                <button type="button" class="tag" disabled={i === 0} onclick={() => move(tag, -1)}>{t("Su")}</button>
                <button type="button" class="tag" disabled={i === data.tags.length - 1} onclick={() => move(tag, 1)}>{t("Giù")}</button>
                {#if data.tags.length > 1}
                  <select class="input small-select" aria-label={t("Unisci #{name} a un altro tag", { name: tag.name })} onchange={(e) => merge(tag, e.target.value)}>
                    <option value="">{t("Unisci con…")}</option>
                    {#each data.tags.filter((x) => x.id !== tag.id) as o (o.id)}<option value={o.id}>#{o.name}</option>{/each}
                  </select>
                {/if}
              </div>
              <button type="button" class="link-row danger" onclick={() => remove(tag)}><Icon name="trash" />{t("Elimina il tag")}</button>
            </div>
          {/if}
        </div>
      {/each}
    </div>
  {:else}
    <p class="hint">{t("Ancora nessun tag. Li propone l'app quando aggiungi una fonte, oppure li scegli tu nella scheda di ogni fonte.")}</p>
  {/if}
  <form class="add-inline mt" onsubmit={create}>
    <input bind:value={newName} placeholder={t("Nuovo tag")} autocomplete="off" aria-label={t("Nome del nuovo tag")} maxlength="30" />
    <button type="submit">{t("Crea")}</button>
  </form>
  <div class="set-group mt">
    <div class="set-row"><span>{t("Proponi i tag delle fonti nuove")}</span>
      <button type="button" class="switch" role="switch" aria-checked={session.user?.prefs?.auto_tags !== false} aria-label={t("Proponi i tag delle fonti nuove")}
        onclick={() => savePrefs({ auto_tags: session.user?.prefs?.auto_tags === false })}></button>
    </div>
  </div>
  <p class="set-note">{t("L'app guarda i titoli e le categorie degli articoli recenti e propone fino a tre tag. Le tue modifiche non vengono mai annullate.")}</p>
</Sheet>
