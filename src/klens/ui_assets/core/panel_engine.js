(function (root, factory) {
  const svgMod =
    root.KLensSvg || (typeof require === "function" ? require("./svg_dom.js") : null);
  const glyphMod =
    root.KLensGlyphs || (typeof require === "function" ? require("./glyphs.js") : null);
  const mod = factory(svgMod, glyphMod);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensPanelEngine = mod;
  root.KLensPanels = mod.Panels;
})(typeof globalThis !== "undefined" ? globalThis : window, function (Svg, Glyphs) {
  const U = Svg.util;
  const el = Svg.el;

  function hystereticBound(currentMax, observedMax, minBound) {
    const floor = Math.max(1e-9, U.safeNum(minBound, 1.0));
    const obs = Math.max(0, U.safeNum(observedMax, 0));
    const hasCurrent =
      currentMax != null && Number.isFinite(Number(currentMax)) && Number(currentMax) > 0;
    let bound = hasCurrent ? Math.max(floor, Number(currentMax)) : floor;
    let guard = 0;
    while (obs > bound * 0.96 && guard < 64) {
      bound *= 1.5;
      guard++;
    }
    return bound;
  }

  function prefersReducedMotion() {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return false;
    try {
      return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    } catch (_) {
      return false;
    }
  }

  class SpringTracker {
    constructor(opts) {
      const cfg = opts || {};
      this.virtual = Boolean(cfg.virtual);
      this.omega = Math.max(1, U.safeNum(cfg.omega, 14));
      this.epsilon = Math.max(1e-4, U.safeNum(cfg.epsilon, 0.05));
      this.onFrame = typeof cfg.onFrame === "function" ? cfg.onFrame : null;
      this._items = new Map();
      this._rafId = null;
      this._lastTs = null;
    }

    _canAnimate() {
      return (
        !this.virtual &&
        typeof requestAnimationFrame === "function" &&
        !prefersReducedMotion()
      );
    }

    setTarget(entityId, target, onUpdate) {
      const key = String(entityId);
      const tx = U.safeNum(target && target.x, 0);
      const ty = U.safeNum(target && target.y, 0);
      const cb = typeof onUpdate === "function" ? onUpdate : null;
      const existing = this._items.get(key);

      if (!existing || this.virtual || prefersReducedMotion()) {
        const state = {
          x: tx,
          y: ty,
          vx: 0,
          vy: 0,
          tx,
          ty,
          settled: true,
          onUpdate: cb,
        };
        this._items.set(key, state);
        if (cb) cb(tx, ty, true);
        return { x: tx, y: ty, settled: true };
      }

      existing.tx = tx;
      existing.ty = ty;
      if (cb) existing.onUpdate = cb;

      const dist = Math.hypot(tx - existing.x, ty - existing.y);
      if (dist <= this.epsilon && Math.hypot(existing.vx, existing.vy) <= this.epsilon) {
        existing.x = tx;
        existing.y = ty;
        existing.vx = 0;
        existing.vy = 0;
        existing.settled = true;
        if (existing.onUpdate) existing.onUpdate(tx, ty, true);
        return { x: tx, y: ty, settled: true };
      }

      existing.settled = false;
      if (this._canAnimate()) {
        this._schedule();
      } else if (typeof requestAnimationFrame !== "function") {
        return { x: existing.x, y: existing.y, settled: false };
      }
      return { x: existing.x, y: existing.y, settled: false };
    }

    step(dtSec) {
      const dt = U.clamp(U.safeNum(dtSec, 1 / 60), 0.001, 0.05);
      const w = this.omega;
      const expTerm = Math.exp(-w * dt);
      let anyMoving = false;

      this._items.forEach((s) => {
        if (s.settled) return;
        const dx = s.x - s.tx;
        const dy = s.y - s.ty;
        const txTerm = s.vx + w * dx;
        const tyTerm = s.vy + w * dy;
        const nextDx = (dx + txTerm * dt) * expTerm;
        const nextDy = (dy + tyTerm * dt) * expTerm;
        const nextVx = (s.vx - w * txTerm * dt) * expTerm;
        const nextVy = (s.vy - w * tyTerm * dt) * expTerm;

        if (
          Math.abs(nextDx) <= this.epsilon &&
          Math.abs(nextDy) <= this.epsilon &&
          Math.abs(nextVx) <= this.epsilon &&
          Math.abs(nextVy) <= this.epsilon
        ) {
          s.x = s.tx;
          s.y = s.ty;
          s.vx = 0;
          s.vy = 0;
          s.settled = true;
        } else {
          s.x = s.tx + nextDx;
          s.y = s.ty + nextDy;
          s.vx = nextVx;
          s.vy = nextVy;
          anyMoving = true;
        }
        if (s.onUpdate) s.onUpdate(s.x, s.y, s.settled);
      });

      if (this.onFrame) this.onFrame(anyMoving);
      return anyMoving;
    }

    _schedule() {
      if (this._rafId != null || !this._canAnimate()) return;
      this._lastTs = null;
      const tick = (ts) => {
        this._rafId = null;
        const dt = this._lastTs != null ? (ts - this._lastTs) / 1000 : 1 / 60;
        this._lastTs = ts;
        if (this.step(dt)) {
          this._rafId = requestAnimationFrame(tick);
        } else {
          this._lastTs = null;
        }
      };
      this._rafId = requestAnimationFrame(tick);
    }

    get(entityId) {
      const s = this._items.get(String(entityId));
      if (!s) return null;
      return { x: s.x, y: s.y, tx: s.tx, ty: s.ty, settled: s.settled };
    }

    remove(entityId) {
      this._items.delete(String(entityId));
    }

    clear() {
      this._cancelRaf();
      this._items.clear();
    }

    destroy() {
      this.clear();
    }

    _cancelRaf() {
      if (this._rafId != null && typeof cancelAnimationFrame === "function") {
        cancelAnimationFrame(this._rafId);
      }
      this._rafId = null;
      this._lastTs = null;
    }
  }

  function sanitizeId(raw) {
    return String(raw || "panel").replace(/[^a-zA-Z0-9_-]+/g, "-");
  }

  function ensureLayer(panelGroup, layerName) {
    const found = Svg.findChildByAttr(panelGroup, "data-layer", layerName);
    if (found) return found;
    return el(panelGroup, "g", { "data-layer": layerName });
  }

  function applyTranslate(node, x, y) {
    if (x === 0 && y === 0) {
      Svg.setAttr(node, "transform", null);
    } else {
      Svg.setAttr(node, "transform", "translate(" + U.r2(x) + "," + U.r2(y) + ")");
    }
  }

  function createLayeredPanel(parent, opts) {
    const cfg = opts || {};
    const id = String(cfg.id || "panel");
    const rect = {
      x: U.safeNum(cfg.x, 0),
      y: U.safeNum(cfg.y, 0),
      width: Math.max(0, U.safeNum(cfg.width, 0)),
      height: Math.max(0, U.safeNum(cfg.height, 0)),
    };
    const isVirtual = Svg.isVirtualNode(parent) || (typeof document === "undefined" && !parent);
    const ctx = Svg.contextFor(parent, { virtual: isVirtual });
    const spring =
      cfg.spring instanceof SpringTracker
        ? cfg.spring
        : cfg.spring === true
          ? new SpringTracker({ virtual: isVirtual })
          : null;

    let group = parent ? Svg.findChildByAttr(parent, "data-panel-id", id) : null;
    if (!group) {
      group = el(parent, "g", {
        className: "k-layered-panel",
        "data-panel-id": id,
      });
    }
    applyTranslate(group, rect.x, rect.y);

    const clipId = "klens-clip-" + sanitizeId(id);
    let clipRectNode = null;
    const syncClip = function () {
      if (cfg.clip && rect.width > 0 && rect.height > 0) {
        let defsNode = Svg.findChildByAttr(group, "data-panel-clip-defs", "true");
        if (!defsNode) {
          defsNode = el(group, "defs", { "data-panel-clip-defs": "true" });
          const cp = el(defsNode, "clipPath", { id: clipId });
          clipRectNode = el(cp, "rect", {
            x: 0,
            y: 0,
            width: U.r2(rect.width),
            height: U.r2(rect.height),
          });
        } else if (clipRectNode) {
          Svg.setAttr(clipRectNode, "width", U.r2(rect.width));
          Svg.setAttr(clipRectNode, "height", U.r2(rect.height));
        }
        Svg.setAttr(group, "clip-path", "url(#" + clipId + ")");
      } else {
        Svg.setAttr(group, "clip-path", null);
      }
    };
    syncClip();

    const frameLayer = ensureLayer(group, "frame");
    const inkLayer = ensureLayer(group, "ink");
    const entitiesLayer = ensureLayer(group, "entities");

    const inkCache = new Map();
    const entityCache = new Map();
    let frameMounted = Svg.getAttr(frameLayer, "data-frame-sig") != null;

    const mountFrame = function (arg0, arg1) {
      let sig;
      let builderFn;
      if (typeof arg0 === "function") {
        builderFn = arg0;
        sig =
          arg1 !== undefined
            ? String(arg1)
            : U.r2(rect.width) + "x" + U.r2(rect.height) + ":" + Svg.THEME.name;
      } else {
        sig = String(arg0 == null ? "" : arg0);
        builderFn = arg1;
      }
      if (typeof builderFn !== "function") return false;
      const prevSig = Svg.getAttr(frameLayer, "data-frame-sig");
      if (frameMounted && prevSig === sig) return false;
      Svg.clearChildren(frameLayer);
      Svg.setAttr(frameLayer, "data-frame-sig", sig);
      builderFn(frameLayer, ctx, rect);
      frameMounted = true;
      return true;
    };

    const appendInk = function (key, builderFn) {
      const k = String(key);
      let existing = inkCache.get(k) || Svg.findChildByAttr(inkLayer, "data-ink-key", k);
      if (existing) {
        inkCache.set(k, existing);
        return existing;
      }
      const slot = el(inkLayer, "g", { "data-ink-key": k });
      if (typeof builderFn === "function") {
        builderFn(slot, ctx, rect);
      }
      inkCache.set(k, slot);
      return slot;
    };

    const clearInk = function () {
      Svg.clearChildren(inkLayer);
      inkCache.clear();
    };

    const syncEntity = function (entityId, pos, builderFn) {
      const eid = String(entityId);
      const tx = U.safeNum(pos && pos.x, 0);
      const ty = U.safeNum(pos && pos.y, 0);
      let node = entityCache.get(eid) || Svg.findChildByAttr(entitiesLayer, "data-entity-id", eid);
      const isNew = !node;

      if (isNew) {
        node = el(entitiesLayer, "g", {
          "data-entity-id": eid,
          transform: "translate(" + U.r2(tx) + "," + U.r2(ty) + ")",
        });
        entityCache.set(eid, node);
      }

      if (spring && !isVirtual) {
        spring.setTarget(eid, { x: tx, y: ty }, function (cx, cy) {
          Svg.setAttr(node, "transform", "translate(" + U.r2(cx) + "," + U.r2(cy) + ")");
        });
      } else {
        Svg.setAttr(node, "transform", "translate(" + U.r2(tx) + "," + U.r2(ty) + ")");
      }

      if (typeof builderFn === "function") {
        const contentKey = pos && pos.contentKey != null ? String(pos.contentKey) : null;
        const prevKey = Svg.getAttr(node, "data-content-key");
        if (isNew || contentKey == null || prevKey !== contentKey) {
          Svg.clearChildren(node);
          if (contentKey != null) Svg.setAttr(node, "data-content-key", contentKey);
          builderFn(node, ctx, { isNew, x: tx, y: ty, rect });
        }
      }

      return node;
    };

    const pruneEntities = function (activeIds) {
      const keep = new Set();
      if (activeIds instanceof Set) {
        activeIds.forEach((v) => keep.add(String(v)));
      } else if (Array.isArray(activeIds)) {
        for (let i = 0; i < activeIds.length; i++) keep.add(String(activeIds[i]));
      }
      const list = isVirtual
        ? entitiesLayer.children.slice()
        : Array.prototype.slice.call(entitiesLayer.childNodes || []);
      for (let i = 0; i < list.length; i++) {
        const child = list[i];
        const eid = Svg.getAttr(child, "data-entity-id");
        if (eid != null && !keep.has(eid)) {
          Svg.removeChildNode(entitiesLayer, child);
          entityCache.delete(eid);
          if (spring) spring.remove(eid);
        }
      }
    };

    const setBounds = function (next) {
      if (!next) return;
      if (next.x != null) rect.x = U.safeNum(next.x, rect.x);
      if (next.y != null) rect.y = U.safeNum(next.y, rect.y);
      if (next.width != null) rect.width = Math.max(0, U.safeNum(next.width, rect.width));
      if (next.height != null) rect.height = Math.max(0, U.safeNum(next.height, rect.height));
      applyTranslate(group, rect.x, rect.y);
      syncClip();
    };

    return {
      id,
      group,
      frameLayer,
      inkLayer,
      entitiesLayer,
      rect,
      isVirtual,
      mountFrame,
      appendInk,
      clearInk,
      syncEntity,
      pruneEntities,
      setBounds,
    };
  }

  function createPanelRegistry() {
    const store = new Map();

    function normKey(lensId, panelId) {
      return (
        String(lensId || "")
          .trim()
          .toLowerCase() +
        "::" +
        String(panelId || "")
          .trim()
          .toLowerCase()
      );
    }

    function register(lensId, panelId, renderFn, meta) {
      const lid = String(lensId || "").trim().toLowerCase();
      const pid = String(panelId || "").trim().toLowerCase();
      if (!lid || !pid || typeof renderFn !== "function") {
        throw new Error("KLensPanels.register requires (lensId, panelId, renderFn)");
      }
      store.set(normKey(lid, pid), {
        lensId: lid,
        panelId: pid,
        render: renderFn,
        meta: meta && typeof meta === "object" ? Object.assign({}, meta) : {},
      });
    }

    function unregister(lensId, panelId) {
      return store.delete(normKey(lensId, panelId));
    }

    function getEntry(lensId, panelId) {
      return store.get(normKey(lensId, panelId)) || null;
    }

    function get(lensId, panelId) {
      const entry = getEntry(lensId, panelId);
      return entry ? entry.render : null;
    }

    function list(lensId) {
      if (lensId != null && String(lensId).trim() !== "") {
        const lid = String(lensId).trim().toLowerCase();
        const out = [];
        store.forEach((entry) => {
          if (entry.lensId === lid) out.push(entry.panelId);
        });
        return out;
      }
      const all = [];
      store.forEach((entry) => {
        all.push({
          lensId: entry.lensId,
          panelId: entry.panelId,
          meta: Object.assign({}, entry.meta),
        });
      });
      return all;
    }

    function clear() {
      store.clear();
    }

    function renderSinglePanel(lensId, panelId, bundle, state, cfg) {
      const entry = getEntry(lensId, panelId);
      if (!entry) {
        throw new Error(
          "No atomic panel registered for lens='" + lensId + "' panel='" + panelId + "'"
        );
      }
      const opts = cfg && typeof cfg === "object" ? cfg : {};
      const exec = function () {
        const T = Svg.THEME;
        const width = Math.max(200, U.safeNum(opts.width, entry.meta.width || 640));
        const height = Math.max(160, U.safeNum(opts.height, entry.meta.height || 440));
        const pad = U.safeNum(opts.padding, 24);
        const ctx = Svg.createContext({ virtual: Boolean(opts.virtual) });
        const svg = ctx.svgRoot(width, height, {
          "data-lens": entry.lensId,
          "data-panel": entry.panelId,
        });

        let topY = pad;
        const heading = opts.title || entry.meta.title || entry.panelId;
        const letter = opts.letter != null ? opts.letter : entry.meta.letter || "";
        const rightNote =
          opts.rightNote != null ? opts.rightNote : entry.meta.rightNote || entry.lensId.toUpperCase();

        if (opts.showHeader !== false && Glyphs && typeof Glyphs.drawSectionHeader === "function") {
          topY = Glyphs.drawSectionHeader(svg, pad, pad, width - pad * 2, letter, heading, rightNote);
        }

        const footerReserve = opts.showColophon !== false && height >= 260 ? 32 : pad;
        const innerX = pad;
        const innerY = topY + 6;
        const innerW = Math.max(80, width - pad * 2);
        const innerH = Math.max(60, height - innerY - footerReserve);

        el(svg, "rect", {
          x: U.r2(innerX),
          y: U.r2(innerY),
          width: U.r2(innerW),
          height: U.r2(innerH),
          fill: T.strata,
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        const panel = createLayeredPanel(svg, {
          id: entry.lensId + "-" + entry.panelId,
          x: innerX,
          y: innerY,
          width: innerW,
          height: innerH,
          clip: Boolean(opts.clip),
        });

        const result = entry.render(
          panel,
          bundle || {},
          state || {},
          Object.assign({}, opts, {
            width: innerW,
            height: innerH,
            rect: panel.rect,
            svg,
            ctx,
          })
        );

        if (result && result !== panel && result !== svg && (result.__vnode || result.nodeType)) {
          Svg.appendChild(panel.frameLayer, result);
        }

        if (
          opts.showColophon !== false &&
          height >= 260 &&
          Glyphs &&
          typeof Glyphs.drawColophon === "function"
        ) {
          const left =
            opts.colophonLeft || "KLENS ARCHIVAL OBSERVATORY · " + entry.lensId.toUpperCase();
          const right = opts.colophonRight || "PANEL · " + entry.panelId.toUpperCase();
          Glyphs.drawColophon(svg, width, height, left, right);
        }

        return svg;
      };

      if (opts.theme) {
        return Svg.withTheme(opts.theme, exec);
      }
      return exec();
    }

    return {
      register,
      unregister,
      get,
      getEntry,
      list,
      clear,
      renderSinglePanel,
    };
  }

  const Panels = createPanelRegistry();

  return {
    hystereticBound,
    SpringTracker,
    createLayeredPanel,
    createPanelRegistry,
    Panels,
  };
});
