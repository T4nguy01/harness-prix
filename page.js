export function mount(el, ctx) {
  const fr = ctx.lang !== "en";
  const t = (f, e) => (fr ? f : e);
  const colon = t(" : ", ": "); // espace avant les deux-points en français seulement
  const locale = fr ? "fr-FR" : "en-GB";
  const eur = (n) => Number(n).toLocaleString(locale, { style: "currency", currency: "EUR" });
  const when = (at) => new Date(at * 1000).toLocaleString(locale, { dateStyle: "short", timeStyle: "short" });
  const SHOP_NOTE = t("Recherche dans chaque boutique : le bouton ouvre la recherche dans votre navigateur ; aucun prix n'est lu automatiquement.",
    "Search in each shop: the button opens the search in your browser; no price is read automatically.");
  const ERRORS = {
    bad_query: t("Requête trop courte.", "Search text is too short."),
    bad_watch: t("Un mot-clé et un prix maximum supérieur à 0 € sont requis.", "A keyword and a maximum price above €0 are required."),
    too_many: t("10 alertes au maximum.", "10 alerts at most."),
    unknown_watch: t("Alerte introuvable.", "Alert not found."),
    price_unavailable: t("Suivi de prix indisponible : aucune boutique n'est lue.", "Price tracking unavailable: no shop is read."),
    network: t("Erreur de connexion. Rechargez la page pour réessayer.", "Connection error. Reload the page to try again."),
  };
  const errText = (r) => ERRORS[r.error] || r.message || r.error || t("Erreur inconnue.", "Unknown error.");

  el.innerHTML = `
    <style>
      .px,.px *{box-sizing:border-box;min-width:0}
      .px{overflow-wrap:anywhere}
      .px [hidden]{display:none!important}
      .px .ui-btn,.px .ui-input,.px .ui-select{min-height:44px;max-width:100%}
      .px .ui-btn{min-width:44px;white-space:normal;height:auto}
      .px .ui-input,.px .ui-select{width:100%}
      .px .ui-badge{white-space:normal;height:auto}
      .px :focus-visible{outline:2px solid var(--primary);outline-offset:2px}
      .px-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
      .px-box{padding:14px;margin-bottom:14px}
      .px-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:10px}
      .px-tabs{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
      .px-tabs .ui-btn{flex:1 1 120px;text-align:center}
      .px-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:10px}
      .px-deal{display:flex;flex-direction:column;gap:6px;padding:12px}
      .px-deal img{width:100%;height:140px;object-fit:contain;border-radius:8px}
      .px-deal a{display:inline-flex;align-items:center;min-height:44px;margin-top:auto}
      .px-deal .px-price{font-weight:700;font-size:1.15em}
      .px h2.ui-h2{margin:0 0 4px}
      .px [data-dmsg],.px [data-pan=deals]>p{margin:12px 0}
      .px [data-history] p,.px [data-history] ul{margin:0}
      .px-actions{margin-left:auto}
      .px-shops{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,200px),1fr));gap:8px;margin-bottom:14px}
      .px-shops .ui-btn{display:flex;align-items:center;justify-content:center;text-align:center}
      .px .px-fbtn{display:none;width:100%}
      @media (max-width:600px){
        .px .px-fbtn{display:flex;align-items:center;justify-content:center}
        .px [data-filters]:not([data-open]){display:none}
        .px [data-filters]{margin-top:10px}
      }
      .px [data-err]:empty{padding:0;border:0;margin:0}
      .px-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}

    </style>
    <div class="ui-page px">
      <div class="px-row" style="flex-wrap:nowrap;gap:12px">
        <div class="ui-icon-box ui-lg" data-ic aria-hidden="true"></div>
        <div><h1 class="ui-h1" style="margin:0">${t("Meilleur prix", "Best price")}</h1>
          <p class="ui-muted" style="margin:0">${t("Les bons plans du moment, et un bouton de recherche par boutique.", "Current deals, and one search button per shop.")}</p></div>
      </div>

      <div class="px-tabs" role="tablist" aria-label="Sections">
        <button type="button" class="ui-btn" role="tab" id="px-tab-deals" aria-controls="px-pan-deals" data-tab="deals">${t("Bons plans", "Deals")}</button>
        <button type="button" class="ui-btn" role="tab" id="px-tab-product" aria-controls="px-pan-product" data-tab="product">${t("Chercher un produit", "Find a product")}</button>
      </div>

      <section id="px-pan-deals" role="tabpanel" aria-labelledby="px-tab-deals" data-pan="deals" style="margin-top:12px">
        <form class="ui-card px-box" data-dform role="search">
          <label class="ui-field" style="margin-bottom:10px"><span class="ui-label">${t("Mots-clés du titre", "Keywords in the title")}</span><input class="ui-input" name="q" maxlength="120" autocomplete="off" enterkeyhint="search"></label>
          <button type="button" class="ui-btn ui-outline px-fbtn" data-fbtn aria-expanded="false" aria-controls="px-filters">${t("Filtres", "Filters")}</button>
          <div class="px-grid" id="px-filters" data-filters>
            <label class="ui-field"><span class="ui-label">${t("Boutique", "Shop")}</span><select class="ui-select" name="shop"></select></label>
            <label class="ui-field"><span class="ui-label">${t("Catégorie", "Category")}</span><select class="ui-select" name="category"></select></label>
            <label class="ui-field"><span class="ui-label">${t("Prix maximum en euros", "Maximum price in euros")}</span><input class="ui-input" name="max" type="number" inputmode="decimal" min="0.01" step="0.01"></label>
            <label class="ui-field"><span class="ui-label">${t("Date de publication", "Publication date")}</span>
              <select class="ui-select" name="hours">
                <option value="">${t("Toutes les dates", "Any date")}</option>
                <option value="0.5">${t("Depuis 30 minutes", "Last 30 minutes")}</option>
                <option value="1">${t("Depuis 1 heure", "Last hour")}</option>
                <option value="3">${t("Depuis 3 heures", "Last 3 hours")}</option>
                <option value="24">${t("Depuis 24 heures", "Last 24 hours")}</option>
              </select></label>
            <label class="ui-field"><span class="ui-label">${t("Trier par", "Sort by")}</span>
              <select class="ui-select" name="dsort">
                <option value="date">${t("Les plus récents", "Newest")}</option>
                <option value="price">${t("Prix croissant", "Lowest price first")}</option>
                <option value="price_desc">${t("Prix décroissant", "Highest price first")}</option>
              </select></label>
          </div>
        </form>
        <p class="ui-small ui-muted" data-dmsg role="status"></p>
        <div class="px-cards" data-dlist></div>
        <p class="ui-small ui-muted">${t("Source :", "Source:")} <a class="ui-link" href="https://www.dealabs.com" target="_blank" rel="noopener noreferrer">Dealabs</a>. ${t("Le flux ne contient que les dernières offres publiées, sans ancien prix ni remise.", "The feed only holds the latest deals, with no former price or discount.")}</p>
        <form class="ui-card px-box" data-aform>
          <b>${t("Alerte par mot-clé", "Keyword alert")}</b>
          <div class="px-row" style="align-items:end;margin-top:8px">
            <label class="ui-field" style="flex:1 1 180px"><span class="ui-label">${t("Mot-clé du titre", "Keyword in the title")}</span><input class="ui-input" name="kw" maxlength="120" required autocomplete="off"></label>
            <label class="ui-field" style="flex:1 1 140px"><span class="ui-label">${t("Prix maximum en euros", "Maximum price in euros")}</span><input class="ui-input" name="amax" type="number" inputmode="decimal" min="0.01" step="0.01" required></label>
            <button type="submit" class="ui-btn">${t("Créer l'alerte", "Create alert")}</button>
          </div>
          <p class="ui-small ui-muted" data-amsg role="status" style="margin:6px 0 0"></p>
        </form>
      </section>

      <section id="px-pan-product" role="tabpanel" aria-labelledby="px-tab-product" data-pan="product" style="margin-top:12px">
        <form class="ui-card px-box" data-form role="search">
          <div class="px-row">
            <label class="px-sr" for="px-q">${t("Produit à chercher", "Product to search")}</label>
            <input class="ui-input" id="px-q" name="q" autocomplete="off" enterkeyhint="search" maxlength="120" required placeholder="${t("Exemple : Nintendo Switch 2", "Example: Nintendo Switch 2")}" style="flex:1 1 200px;width:auto">
            <button type="submit" class="ui-btn" data-go>${t("Chercher", "Search")}</button>
          </div>
          <p class="ui-small ui-muted" style="margin:8px 0 0">${SHOP_NOTE}</p>
        </form>
        <p class="ui-callout ui-error" data-err role="alert" style="margin:0 0 8px"></p>
        <div data-results hidden>
          <h2 class="ui-h2">${t("Recherche en boutique", "Shop search")}</h2>
          <div class="px-shops" data-shops></div>
          <h2 class="ui-h2">${t("Offres Dealabs correspondantes", "Matching Dealabs deals")}</h2>
          <p class="ui-small ui-muted" data-pdmsg></p>
          <div class="px-cards" data-pdlist></div>
          <section class="ui-card px-box" data-history style="margin-top:12px" aria-label="${t("Prix enregistrés", "Recorded prices")}"></section>
        </div>
      </section>

      <section data-watches hidden style="margin-top:20px">
        <h2 class="ui-h2">${t("Alertes", "Alerts")}</h2>
        <p class="ui-small ui-muted">${t("Vérifiées par la tâche planifiée décrite dans le fichier README ; sans elle, aucune notification n'arrive. Elle vous prévient quand un bon plan correspond à votre mot-clé sous le prix maximum.", "Checked by the scheduled task described in the README; without it, no notification is sent. It tells you when a deal matches your keyword under the maximum price.")}</p>
        <p class="ui-small" data-wlmsg role="status"></p>
        <div class="ui-stack" data-wlist style="gap:8px"></div>
      </section>
    </div>`;

  const $ = (s) => el.querySelector(s);
  const form = $("[data-form]"), dform = $("[data-dform]"), aform = $("[data-aform]");
  $("[data-ic]").append(ctx.icon("search"));
  $("[data-go]").prepend(ctx.icon("search"));
  let alive = true, dseq = 0, pseq = 0, typing = null;

  const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const button = (cls, text, onclick) => { const b = mk("button", "ui-btn " + cls, text); b.type = "button"; b.onclick = onclick; return b; };
  const badge = (text, cls = "ui-outline") => mk("span", "ui-badge " + cls, text);
  const safeUrl = (u) => (u && u.startsWith("https://") ? u : "");
  const link = (cls, text, url) => { const a = mk("a", cls, text); a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; return a; };
  const api = async (path, opts) => {
    try { return await ctx.api(path, opts); }
    catch (e) { console.error("[prix]", e); return { error: "network" }; }
  };
  // Garde le focus clavier quand une liste est reconstruite
  const keepFocus = (fn) => {
    const key = el.contains(document.activeElement) ? document.activeElement.dataset.key : null;
    fn();
    if (key) [...el.querySelectorAll("[data-key]")].find((n) => n.dataset.key === key)?.focus({ preventScroll: true });
  };

  const fill = (select, all, values) => {
    const cur = select.value;
    select.replaceChildren(...[["", all], ...values.map((v) => [v, v])].map(([v, label]) => { const o = mk("option", null, label); o.value = v; return o; }));
    select.value = values.includes(cur) ? cur : "";
  };
  const dealCard = (x) => {
    const card = mk("article", "ui-card px-deal");
    const img = safeUrl(x.image);
    if (img) { const i = mk("img"); Object.assign(i, { src: img, alt: "", loading: "lazy", referrerPolicy: "no-referrer" }); i.onerror = () => i.remove(); card.append(i); }
    card.append(mk("b", null, x.title),
      mk("div", "px-price", x.price == null ? t("prix non indiqué", "price not given") : eur(x.price)),
      mk("div", "ui-small ui-muted", [x.shop || t("boutique non indiquée", "shop not given"), x.date ? when(x.date) : ""].filter(Boolean).join(" · ")));
    const url = safeUrl(x.link);
    if (url) { const a = link("ui-link", t("Voir l'offre sur Dealabs", "View the deal on Dealabs"), url); a.setAttribute("aria-label", `${a.textContent}${colon}${x.title}`); card.append(a); }
    return card;
  };

  const loadDeals = async () => {
    clearTimeout(typing);
    const n = ++dseq, msg = $("[data-dmsg]");
    if (!$("[data-dlist]").childElementCount) msg.textContent = t("Chargement des bons plans…", "Loading deals…");
    const q = new URLSearchParams({ q: dform.q.value.trim(), shop: dform.shop.value, category: dform.category.value, max_price: dform.max.value, hours: dform.hours.value, sort: dform.dsort.value });
    const r = await api("deals?" + q);
    if (!alive || n !== dseq) return;
    if (!r.deals) {
      if (!dform.shop.length) { fill(dform.shop, t("Toutes les boutiques", "All shops"), []); fill(dform.category, t("Toutes les catégories", "All categories"), []); }
      $("[data-dlist]").replaceChildren();
      msg.textContent = t("Impossible de charger les bons plans. Rechargez la page pour réessayer.", "Could not load the deals. Reload the page to try again.");
      return;
    }
    const chosen = dform.shop.value + "|" + dform.category.value;
    fill(dform.shop, t("Toutes les boutiques", "All shops"), r.shops);
    fill(dform.category, t("Toutes les catégories", "All categories"), r.categories);
    if (chosen !== dform.shop.value + "|" + dform.category.value) return loadDeals(); // la valeur choisie a quitté le flux
    $("[data-dlist]").replaceChildren(...r.deals.map(dealCard));
    const read = r.fetched ? when(r.fetched) : "";
    let text = !r.total ? t("Aucun bon plan disponible pour le moment.", "No deal available for now.")
      : !r.deals.length ? t("Aucun bon plan ne correspond. Utilisez moins de mots ou retirez un filtre.", "No deal matches. Use fewer words or remove a filter.")
      : t(`Offres affichées : ${r.deals.length} sur ${r.total}. Flux lu le ${read}.`, `Deals shown: ${r.deals.length} of ${r.total}. Feed read on ${read}.`);
    if (r.error) text += " " + t("Erreur : Dealabs ne répond pas, nouvel essai dans 30 minutes au plus tôt.", "Error: Dealabs is not answering, next attempt in 30 minutes at the earliest.");
    msg.textContent = text;
  };

  const renderHistory = (p) => {
    const nodes = [mk("b", null, t("Prix enregistrés des bons plans", "Recorded deal prices")),
      mk("p", "ui-small ui-muted", t("Source : Dealabs. Les titres peuvent désigner des produits différents.", "Source: Dealabs. Titles may refer to different products."))];
    if (!p.count) nodes.push(mk("p", "ui-small ui-muted", t("Aucun prix enregistré pour cette recherche.", "No recorded price for this search.")));
    else {
      nodes.push(mk("p", null, t(`Plus bas prix enregistré : ${eur(p.low.price)}, le ${when(p.low.at)}`, `Lowest recorded price: ${eur(p.low.price)}, on ${when(p.low.at)}`)));
      const ul = mk("ul", "ui-small");
      p.history.forEach((x) => {
        const li = mk("li", null, `${when(x.at)}${colon}${eur(x.price)}${x.shop ? " · " + x.shop : ""} · `);
        const url = safeUrl(x.link);
        li.append(url ? link("ui-link", x.title, url) : x.title);
        ul.append(li);
      });
      nodes.push(ul);
    }
    $("[data-history]").replaceChildren(...nodes);
  };
  const search = async (q) => {
    const n = ++pseq, err = $("[data-err]");
    err.textContent = "";
    form.q.value = q;
    const p = await api("product?q=" + encodeURIComponent(q));
    if (!alive || n !== pseq) return;
    $("[data-results]").hidden = !p.shops; // Dealabs en panne : boutons et historique restent affichés
    if (!p.shops) { err.textContent = errText(p); return; }
    $("[data-shops]").replaceChildren(...p.shops.filter((s) => safeUrl(s.url)).map((s) =>
      link("ui-btn ui-outline", t(`Chercher chez ${s.name}`, `Search on ${s.name}`), s.url)));
    $("[data-pdlist]").replaceChildren(...p.deals.map(dealCard));
    $("[data-pdmsg]").textContent = (p.deals.length ? t("Source : Dealabs.", "Source: Dealabs.") : t("Aucune offre Dealabs en cours pour cette recherche.", "No current Dealabs deal for this search."))
      + (p.error ? " " + t("Erreur : Dealabs ne répond pas.", "Error: Dealabs is not answering.") : "");
    renderHistory(p);
  };

  const watchRequest = (body) => api("watches", { method: "POST", body });
  const watchNode = (w) => {
    const card = mk("div", "ui-card"); card.style.padding = "12px 14px";
    const send = async (body, done) => {
      const r = await watchRequest(body);
      if (!alive) return;
      $("[data-wlmsg]").textContent = r.error ? errText(r) : done;
      if (!r.error) renderWatches(r.watches);
    };
    const head = mk("div", "px-row");
    const deal = w.kind === "deal";
    const name = deal ? button("ui-ghost", w.query, () => { dform.reset(); dform.q.value = w.query; showTab("deals"); dform.scrollIntoView({ block: "nearest" }); }) : mk("b", null, w.query);
    name.style.cssText = "flex:1 1 160px;justify-content:flex-start;text-align:left";
    if (deal) { name.dataset.key = "wq:" + w.id; name.setAttribute("aria-label", t("Voir les bons plans : ", "See deals: ") + w.query); }
    const del = button("ui-outline", t("Supprimer", "Delete"), () => {
      if (window.confirm(t(`Supprimer « ${w.query} » ?`, `Delete “${w.query}”?`))) send({ delete: w.id }, t("Supprimé.", "Deleted."));
    });
    del.dataset.key = "wd:" + w.id;
    del.setAttribute("aria-label", t("Supprimer : ", "Delete: ") + w.query);
    if (!deal) {
      head.append(badge(t("Suivi de prix indisponible", "Price tracking unavailable"), "ui-warning"), name, del);
      card.append(head, mk("div", "ui-small ui-muted", t("Aucune boutique n'est lue : ce suivi n'est plus vérifié.", "No shop is read: this item is no longer checked.")));
      return card;
    }
    const pause = button("ui-outline", w.paused ? t("Reprendre", "Resume") : t("Mettre en pause", "Pause"),
      () => send({ id: w.id, paused: !w.paused }, w.paused ? t("Alerte reprise.", "Alert resumed.") : t("Alerte en pause.", "Alert paused.")));
    pause.dataset.key = "wp:" + w.id;
    pause.setAttribute("aria-label", `${pause.textContent}${colon}${w.query}`);
    const actions = mk("div", "px-row px-actions");
    actions.append(pause, del);
    head.append(badge(t("Bon plan", "Deal")), name, ...(w.paused ? [badge(t("En pause", "Paused"), "ui-warning")] : []), actions);
    const lb = w.last_best;
    const last = lb ? t("Dernière offre : ", "Last deal: ") + eur(lb.total) + (lb.seller ? t(" chez ", " at ") + lb.seller : "")
      : w.last_check ? t("Aucune offre correspondante au dernier passage", "No matching deal at the last check") : t("Pas encore vérifié", "Not checked yet");
    const info = mk("div", "ui-small ui-muted", `${t("Prix maximum", "Maximum price")} ${eur(w.threshold)} · ${last}`);
    const url = safeUrl(lb?.url);
    if (url) { const a = link("ui-link", t("Voir l'offre", "View deal"), url); a.style.cssText = "display:flex;width:fit-content;align-items:center;min-height:44px"; info.append(a); }
    const edit = mk("form", "px-row"); edit.style.alignItems = "end";
    const label = mk("label", "ui-field"); label.style.flex = "1 1 140px";
    const thr = mk("input", "ui-input"); Object.assign(thr, { type: "number", min: "0.01", step: "0.01", required: true, value: w.threshold }); thr.dataset.key = "wt:" + w.id;
    label.append(mk("span", "ui-label", t("Prix maximum en euros", "Maximum price in euros")), thr);
    const ok = mk("button", "ui-btn", t("Enregistrer", "Save")); ok.type = "submit"; ok.dataset.key = "ws:" + w.id;
    edit.append(label, ok);
    edit.addEventListener("submit", (e) => { e.preventDefault(); send({ id: w.id, threshold: thr.value }, t("Alerte modifiée.", "Alert updated.")); });
    card.append(head, info, edit);
    return card;
  };
  const renderWatches = (ws) => {
    $("[data-watches]").hidden = !ws.length && !$("[data-wlmsg]").textContent;
    keepFocus(() => $("[data-wlist]").replaceChildren(...ws.map(watchNode)));
  };
  const loadWatches = async () => {
    const r = await api("watches");
    if (!alive) return;
    if (r.watches) return renderWatches(r.watches);
    $("[data-watches]").hidden = false;
    $("[data-wlmsg]").textContent = errText(r);
  };

  const showTab = (name) => {
    el.querySelectorAll("[data-tab]").forEach((b) => {
      const on = b.dataset.tab === name;
      b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1;
      b.classList.toggle("ui-outline", !on);
    });
    el.querySelectorAll("[data-pan]").forEach((p) => { p.hidden = p.dataset.pan !== name; });
    try { localStorage.setItem("prix.tab", name); } catch (_) {}
    if (name === "deals") loadDeals();
  };
  el.querySelectorAll("[data-tab]").forEach((b) => {
    b.addEventListener("click", () => showTab(b.dataset.tab));
    b.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      const name = b.dataset.tab === "deals" ? "product" : "deals";
      showTab(name); $(`[data-tab=${name}]`).focus();
    });
  });
  dform.addEventListener("change", loadDeals);
  $("[data-fbtn]").addEventListener("click", (e) => {
    e.currentTarget.setAttribute("aria-expanded", String($("[data-filters]").toggleAttribute("data-open")));
  });
  dform.q.addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(loadDeals, 300); });
  dform.addEventListener("submit", (e) => { e.preventDefault(); loadDeals(); });
  aform.addEventListener("submit", async (e) => {
    e.preventDefault();
    const r = await watchRequest({ kind: "deal", query: aform.kw.value, threshold: aform.amax.value });
    if (!alive) return;
    $("[data-amsg]").textContent = r.error ? errText(r) : t("Alerte enregistrée. Elle sera vérifiée par la tâche planifiée.", "Alert saved. The scheduled task will check it.");
    if (!r.error) { aform.reset(); renderWatches(r.watches); }
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); const q = form.q.value.trim(); if (q) search(q); });

  let tab = "deals";
  try { if (localStorage.getItem("prix.tab") === "product") tab = "product"; } catch (_) {}
  loadWatches(); showTab(tab);
  return () => { alive = false; clearTimeout(typing); };
}
