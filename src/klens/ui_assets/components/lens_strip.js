(function (global) {
  "use strict";

  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function installLightDismissFallback(dialogEl) {
    if (!dialogEl) return;
    if ("closedBy" in HTMLDialogElement.prototype) return;
    let pointerDownOutside = false;
    dialogEl.addEventListener("pointerdown", (e) => {
      if (e.target !== dialogEl) {
        pointerDownOutside = false;
        return;
      }
      const rect = dialogEl.getBoundingClientRect();
      const inside =
        rect.top <= e.clientY &&
        e.clientY <= rect.top + rect.height &&
        rect.left <= e.clientX &&
        e.clientX <= rect.left + rect.width;
      pointerDownOutside = !inside;
    });
    dialogEl.addEventListener("pointerup", (e) => {
      if (!pointerDownOutside || e.target !== dialogEl) {
        pointerDownOutside = false;
        return;
      }
      const rect = dialogEl.getBoundingClientRect();
      const inside =
        rect.top <= e.clientY &&
        e.clientY <= rect.top + rect.height &&
        rect.left <= e.clientX &&
        e.clientX <= rect.left + rect.width;
      pointerDownOutside = false;
      if (!inside && dialogEl.open) {
        dialogEl.close();
      }
    });
  }

  function exportSvgElement(svgEl, filename) {
    if (!svgEl) return false;
    let markup = "";
    if (global.KLensSvg && typeof global.KLensSvg.serialize === "function") {
      markup = global.KLensSvg.serialize(svgEl);
    } else if (typeof XMLSerializer !== "undefined") {
      markup = new XMLSerializer().serializeToString(svgEl);
    } else {
      markup = svgEl.outerHTML || "";
    }
    if (!markup) return false;
    const blob = new Blob([markup], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || "klens_lens.svg";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return true;
  }

  function mount(hostEl, bundle, store, helpers) {
    const onCopyText = (helpers && helpers.copyText) || function () {};
    const GROUPS = (global.KLensDoi && global.KLensDoi.VIEW_GROUPS) || [
      { id: "space", label: "Space" },
      { id: "participants", label: "Participants" },
      { id: "tensions", label: "Tensions" },
      { id: "certify", label: "Certify" },
    ];

    hostEl.innerHTML = `
      <div class="lens-strip-scroll scroll-thin" role="navigation" aria-label="KLens analytical lenses"></div>
      <div class="lens-strip-actions">
        <button type="button" class="views-drawer-btn" id="klens-btn-views" aria-haspopup="dialog">
          <span>Views (20)</span>
          <kbd class="kbd-cap">⌘K</kbd>
        </button>
      </div>
    `;

    const stripScrollEl = hostEl.querySelector(".lens-strip-scroll");
    const viewsBtn = hostEl.querySelector("#klens-btn-views");

    const viewsDialog = document.createElement("dialog");
    viewsDialog.id = "klens-views-dialog";
    viewsDialog.className = "klens-dialog views-dialog";
    viewsDialog.setAttribute("closedby", "any");
    viewsDialog.setAttribute("aria-labelledby", "klens-views-title");
    viewsDialog.innerHTML = `
      <div class="dlg-frame">
        <div class="dlg-hdr">
          <div>
            <h2 id="klens-views-title" class="dlg-title">All 20 KLens Views</h2>
            <p class="dlg-sub">Fixed 4-group analytical atlas · 8 interactive Tier-A lenses + 12 CLI Tier-B styles</p>
          </div>
          <button type="button" class="dlg-close" data-close-dialog aria-label="Close views drawer">✕</button>
        </div>
        <div class="dlg-search-row">
          <input type="search" class="dlg-search-input" id="klens-views-filter" placeholder="Filter views by name, group, or residue…" aria-label="Filter views" />
        </div>
        <div class="dlg-body scroll-thin" id="klens-views-grid"></div>
      </div>
    `;
    document.body.appendChild(viewsDialog);
    installLightDismissFallback(viewsDialog);

    const provDialog = document.createElement("dialog");
    provDialog.id = "klens-provenance-dialog";
    provDialog.className = "klens-dialog prov-dialog";
    provDialog.setAttribute("closedby", "any");
    provDialog.setAttribute("aria-labelledby", "klens-prov-title");
    provDialog.innerHTML = `
      <div class="dlg-frame">
        <div class="dlg-hdr">
          <div>
            <h2 id="klens-prov-title" class="dlg-title">Provenance &amp; Research Canon</h2>
            <p class="dlg-sub">Linked literature, 3-way descriptor applicability, and exact CLI reproducibility</p>
          </div>
          <button type="button" class="dlg-close" data-close-dialog aria-label="Close provenance sheet">✕</button>
        </div>
        <div class="dlg-body scroll-thin" id="klens-prov-body"></div>
      </div>
    `;
    document.body.appendChild(provDialog);
    installLightDismissFallback(provDialog);

    const viewsFilterInput = viewsDialog.querySelector("#klens-views-filter");
    const viewsGridEl = viewsDialog.querySelector("#klens-views-grid");
    const provBodyEl = provDialog.querySelector("#klens-prov-body");

    const STRIP_SHORT_LABELS = {
      dynamics: "Wells",
      paths: "Paths",
      footprints: "Footprints",
      triad: "Triad",
      flow: "Flow",
      conformal: "Conformal",
      rigor: "Rigor",
      integrity: "Integrity",
    };

    function shortResidue(str) {
      const s = String(str || "").trim();
      if (s.length <= 13) return s;
      return s.slice(0, 12).trimEnd() + "…";
    }

    function renderStrip() {
      const st = store.getState();
      const lenses = global.KLensDoi ? global.KLensDoi.computeLensDoi(bundle, st) : [];
      const tierA = lenses.filter((l) => l.tier === "A");

      const parts = [];
      GROUPS.forEach((grp) => {
        const items = tierA.filter((l) => l.group === grp.id);
        if (items.length === 0) return;
        const chips = items
          .map((item) => {
            const isAct = st.activeLens === item.key;
            const barPct = Math.round(Math.max(12, Math.min(100, item.doi * 72)));
            const chipName = STRIP_SHORT_LABELS[item.key] || item.label;
            const chipRes = shortResidue(item.residue);
            const tip = item.residue ? `${item.label} · ${item.residue}` : item.label;
            return `
              <button type="button" class="lens-chip${isAct ? " active" : ""}${item.emphasized ? " emphasized" : ""}" data-lens-key="${escapeHtml(item.key)}" title="${escapeHtml(tip)}" aria-pressed="${isAct ? "true" : "false"}">
                <span class="lc-top">
                  <span class="lc-name">${escapeHtml(chipName)}</span>
                  ${chipRes ? `<span class="lc-residue">${escapeHtml(chipRes)}</span>` : ""}
                </span>
                <span class="lc-doi-track" aria-hidden="true"><span class="lc-doi-fill" style="width:${barPct}%"></span></span>
              </button>
            `;
          })
          .join("");
        parts.push(`
          <div class="lens-group" data-group="${escapeHtml(grp.id)}">
            <span class="lens-group-lbl">${escapeHtml(grp.label)}</span>
            <div class="lens-group-chips">${chips}</div>
          </div>
        `);
      });

      stripScrollEl.innerHTML = parts.join("");
    }

    function renderViewsDialog() {
      const st = store.getState();
      const q = (viewsFilterInput.value || "").trim().toLowerCase();
      const allViews = global.KLensDoi ? global.KLensDoi.computeLensDoi(bundle, st) : [];

      const parts = [];
      GROUPS.forEach((grp) => {
        const items = allViews.filter((v) => {
          if (v.group !== grp.id) return false;
          if (!q) return true;
          return (
            v.key.toLowerCase().includes(q) ||
            v.label.toLowerCase().includes(q) ||
            grp.label.toLowerCase().includes(q) ||
            (v.residue && v.residue.toLowerCase().includes(q))
          );
        });
        if (items.length === 0) return;

        const cards = items
          .map((v) => {
            const isTierA = v.tier === "A";
            const isAct = st.activeLens === v.key;
            if (isTierA) {
              return `
                <button type="button" class="vw-card is-tier-a${isAct ? " active" : ""}" data-select-lens="${escapeHtml(v.key)}">
                  <div class="vw-card-top">
                    <span class="vw-name">${escapeHtml(v.label)}</span>
                    <span class="vw-badge live">${isAct ? "Active" : "Interactive"}</span>
                  </div>
                  <div class="vw-card-sub">
                    <span class="vw-key">--style ${escapeHtml(v.key)}</span>
                    ${v.residue ? `<span class="vw-res">${escapeHtml(v.residue)}</span>` : ""}
                  </div>
                </button>
              `;
            }
            return `
              <div class="vw-card is-tier-b">
                <div class="vw-card-top">
                  <span class="vw-name">${escapeHtml(v.label)}</span>
                  <span class="vw-badge cli">CLI / Phase 2</span>
                </div>
                <div class="vw-card-sub">
                  <span class="vw-key">--style ${escapeHtml(v.key)}</span>
                  <button type="button" class="vw-copy-cli" data-copy-style="${escapeHtml(v.key)}">Copy CLI</button>
                </div>
              </div>
            `;
          })
          .join("");

        parts.push(`
          <section class="vw-group">
            <h3 class="vw-group-title">${escapeHtml(grp.label)}</h3>
            <div class="vw-cards-grid">${cards}</div>
          </section>
        `);
      });

      viewsGridEl.innerHTML =
        parts.length > 0 ? parts.join("") : `<div class="ctx-empty">No matching views.</div>`;
    }

    function renderProvenanceDialog() {
      const prov = (bundle && bundle.provenance) || {};
      const papers = Array.isArray(prov.applicable_papers) ? prov.applicable_papers : [];
      const applicability = prov.descriptor_applicability || {};
      const tiers = prov.descriptor_tiers || {};
      const cliCmd = store.buildCliCommand();

      const papersHtml =
        papers.length > 0
          ? papers
              .map((p) => {
                if (typeof p === "string") {
                  return `<li class="prov-paper"><span class="prov-id">arXiv:${escapeHtml(p)}</span></li>`;
                }
                return `
                  <li class="prov-paper">
                    <span class="prov-id">${escapeHtml(p.id || "")}</span>
                    <div class="prov-paper-info">
                      <strong>${escapeHtml(p.title || p.short || p.id)}</strong>
                      ${p.authors ? `<span class="prov-authors">${escapeHtml(p.authors)}</span>` : ""}
                    </div>
                  </li>
                `;
              })
              .join("")
          : `<li class="prov-empty">No papers attached to this bundle.</li>`;

      const appKeys = Object.keys(applicability);
      const appRows =
        appKeys.length > 0
          ? appKeys
              .map((k) => {
                const raw = String(applicability[k] || "");
                let badgeTxt = raw;
                let badgeCls = "neutral";
                if (raw === "not_applicable") {
                  badgeTxt = "n/a";
                  badgeCls = "na";
                } else if (raw === "computed_active") {
                  badgeTxt = "Active";
                  badgeCls = "active";
                } else if (raw === "computed_zero") {
                  badgeTxt = "0 (computed)";
                  badgeCls = "zero";
                }
                const tier = tiers[k] ? `<span class="prov-tier">${escapeHtml(tiers[k])}</span>` : "";
                return `
                  <div class="prov-app-row">
                    <span class="prov-metric-name">${escapeHtml(k)}</span>
                    <div class="prov-app-badges">${tier}<span class="prov-status ${badgeCls}">${escapeHtml(badgeTxt)}</span></div>
                  </div>
                `;
              })
              .join("")
          : `<div class="prov-empty">Descriptor applicability metadata not present.</div>`;

      provBodyEl.innerHTML = `
        <section class="prov-section">
          <h3 class="prov-sec-title">Reproducible CLI Command</h3>
          <div class="prov-cli-box">
            <code class="prov-cli-code">${escapeHtml(cliCmd)}</code>
            <button type="button" class="prov-copy-btn" data-action="copy-active-cli">Copy CLI</button>
          </div>
        </section>
        <section class="prov-section">
          <h3 class="prov-sec-title">Descriptor Applicability (Not Applicable ≠ 0)</h3>
          <div class="prov-app-list">${appRows}</div>
        </section>
        <section class="prov-section">
          <h3 class="prov-sec-title">Applicable Literature (${papers.length})</h3>
          <ul class="prov-paper-list">${papersHtml}</ul>
        </section>
      `;
    }

    function openViewsDialog() {
      renderViewsDialog();
      if (!viewsDialog.open) {
        viewsDialog.showModal();
      }
      viewsFilterInput.focus();
    }

    function openProvenanceDialog() {
      renderProvenanceDialog();
      if (!provDialog.open) {
        provDialog.showModal();
      }
    }

    stripScrollEl.addEventListener("click", (e) => {
      const chip = e.target.closest("[data-lens-key]");
      if (!chip) return;
      store.setActiveLens(chip.dataset.lensKey);
    });

    viewsBtn.addEventListener("click", openViewsDialog);
    viewsFilterInput.addEventListener("input", renderViewsDialog);

    viewsDialog.addEventListener("click", (e) => {
      if (e.target.closest("[data-close-dialog]")) {
        viewsDialog.close();
        return;
      }
      const sel = e.target.closest("[data-select-lens]");
      if (sel) {
        store.setActiveLens(sel.dataset.selectLens);
        viewsDialog.close();
        return;
      }
      const cp = e.target.closest("[data-copy-style]");
      if (cp) {
        const styleKey = cp.dataset.copyStyle;
        const cmd = `klens plot --style ${styleKey}`;
        onCopyText(cmd, `Copied: ${cmd}`);
      }
    });

    provDialog.addEventListener("click", (e) => {
      if (e.target.closest("[data-close-dialog]")) {
        provDialog.close();
        return;
      }
      if (e.target.closest('[data-action="copy-active-cli"]')) {
        onCopyText(store.buildCliCommand(), "Copied CLI command");
      }
    });

    let lastRound = -1;
    store.subscribe((st, meta) => {
      if (meta.hoverOnly) return;
      if (meta.playingTick && st.time.now === lastRound) return;
      lastRound = st.time.now;
      renderStrip();
      if (viewsDialog.open) renderViewsDialog();
      if (provDialog.open) renderProvenanceDialog();
    });

    renderStrip();

    return {
      render: renderStrip,
      openViewsDialog,
      openProvenanceDialog,
      closeDialogs() {
        if (viewsDialog.open) viewsDialog.close();
        if (provDialog.open) provDialog.close();
      },
      hasOpenDialog() {
        return viewsDialog.open || provDialog.open;
      },
      exportSvgElement,
    };
  }

  global.KLensLensStrip = {
    mount,
    exportSvgElement,
  };
})(window);
