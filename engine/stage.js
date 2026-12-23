// ClipForge Stage: shows a compiled composition (comp.json) at any time t, always the same pixels for the same t.
// One file, three jobs: live preview in the studio, looping demos in the style gallery, frame capture in the export.
//
// comp.items = [{id, block, at, dur, rect:[x,y,w,h], z, props}]  times in seconds on the clip's timeline.
// A block is blocks/<id>/block.json (what it is, its props) + block.js (how it looks), see docs/BLOCKS.md.
import {BASE_CSS, TOKENS} from './base.js';
import {kit} from './kit.js';

const BASE = new URL('..', import.meta.url).href;
const blocks = new Map();
let baseSheet;

const sheet = text => { const s = new CSSStyleSheet(); s.replaceSync(text); return s; };

export function loadBlock(id, v = '') {
  if (!blocks.has(id)) blocks.set(id, (async () => {
    const def = (await import(`${BASE}blocks/${id}/block.js${v && '?v=' + v}`)).default(kit);
    return {...def, sheet: sheet(def.css || '')};
  })().catch(e => { blocks.delete(id); throw new Error(`block "${id}": ${e.message}`); }));
  return blocks.get(id);
}
export const forgetBlock = id => blocks.delete(id);          // after a block file changed on disk

export class Stage {
  constructor(el) {
    baseSheet ||= sheet(BASE_CSS);
    this.el = el;
    this.items = [];
    this.t = -1;
  }

  async load(comp) {
    const defs = await Promise.all(comp.items.map(i => loadBlock(i.block)));
    const old = this.items;
    this.comp = comp;
    const {el} = this;
    el.style.cssText = `position:relative;overflow:hidden;width:${comp.w}px;height:${comp.h}px`;
    const tokens = {...TOKENS, ...comp.tokens};
    for (const [k, v] of Object.entries(tokens)) el.style.setProperty('--' + k, v);
    await loadFonts([tokens, ...comp.items.map(i => i.tokens || {}), ...defs.map(d => ({css: d.css || ''}))]);
    await Promise.all((comp.media || []).map(u => { const m = new Image(); m.src = u; return m.decode().catch(() => {}); }));
    this.items = comp.items.map((spec, i) => this.#mount(spec, defs[i]));
    old.forEach(i => i.host.remove());
    this.seek(Math.max(0, this.t), true);
    return this;
  }

  #mount(spec, def) {
    const host = document.createElement('div');
    const [x, y, w, h] = spec.rect;
    host.dataset.item = spec.id;
    host.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${w}px;height:${h}px;z-index:${spec.z || 0};visibility:hidden;--d:${spec.dur}s;--fit:1`;
    if (spec.head) { const [hx, hy, hw] = spec.head; for (const [k, v] of [['hx', hx], ['hy', hy], ['hw', hw], ['ht', Math.round(hy - hw * .92)]]) host.style.setProperty('--' + k, v + 'px'); }
    for (const [k, v] of Object.entries(spec.tokens || {})) host.style.setProperty('--' + k, v);
    const root = host.attachShadow({mode: 'open'});
    root.adoptedStyleSheets = [baseSheet, def.sheet];
    const p = spec.props || {};
    const ctx = {dur: spec.dur, w, h, comp: this.comp, spec};
    root.innerHTML = String(def.html(p, ctx));
    this.el.append(host);
    fit(host, root);
    ctx.mem = def.ready?.(root, p, ctx) || {};
    const anims = root.getAnimations();
    anims.forEach(a => { a.pause(); a.currentTime = 0; });
    return {spec, def, host, root, p, ctx, anims, on: false};
  }

  seek(t, force) {
    if (t === this.t && !force) return;
    this.t = t;
    for (const i of this.items) {
      const l = t - i.spec.at, on = l >= 0 && l < i.spec.dur;
      if (on !== i.on) { i.on = on; i.host.style.visibility = on ? 'visible' : 'hidden'; }
      if (!on) continue;
      for (const a of i.anims) a.currentTime = l * 1000;
      i.def.seek?.(i.root, l, i.p, i.ctx);
    }
  }

  // Spans [a, b] of the timeline where one item moves. Outside them it looks the same as a moment before.
  #busy(i) {
    const {at, dur} = i.spec, out = [[at, at], [at + dur, at + dur]];
    const add = (a, b) => { a = Math.max(0, a); b = Math.min(dur, b); if (b > a) out.push([at + a, at + b]); };
    for (const a of i.anims) {
      const c = a.effect.getComputedTiming();
      if (c.activeDuration > 0) add(c.delay / 1000, c.endTime === Infinity ? dur : c.endTime / 1000);
    }
    if (i.def.seek) for (const [a, b] of i.def.busy?.(i.p, i.ctx) || [[0, dur]]) add(a, b);
    return out;
  }

  // What the export has to draw: [[frame, [rect, ...]], ...]. A frame that is missing equals the one before it,
  // and a listed frame only changes inside its rects.
  plan(fps = this.comp.fps, n = Math.max(1, Math.round(this.comp.dur * fps))) {
    const {w, h} = this.comp, dirty = new Map([[0, new Set()]]), e = 1e-6;
    this.items.forEach(i => {
      for (const [a, b] of this.#busy(i))
        for (let f = Math.max(0, Math.floor(a * fps - e)), z = Math.min(n - 1, Math.ceil(b * fps - e)); f <= z; f++)
          (dirty.get(f) || dirty.set(f, new Set()).get(f)).add(i);
    });
    const rect = ({spec: {rect: [x, y, W, H], bleed = 60}}) => {
      const a = Math.max(0, Math.floor(x - bleed)), b = Math.max(0, Math.floor(y - bleed));
      return [a, b, Math.min(w, Math.ceil(x + W + bleed)) - a, Math.min(h, Math.ceil(y + H + bleed)) - b];
    };
    return [...dirty].sort((a, b) => a[0] - b[0]).map(([f, set]) => [f, merge([...set].map(rect).filter(r => r[2] > 0 && r[3] > 0))]);
  }

  // Visible content boxes at the current time, in composition pixels (used by checks and by clicking in the studio).
  boxes() {
    const o = this.el.getBoundingClientRect(), k = o.width / this.comp.w || 1, out = [];
    for (const i of this.items) {
      if (!i.on) continue;
      let r = null;
      for (const e of i.root.querySelectorAll('[data-box]')) {
        const b = e.getBoundingClientRect();
        if (!b.width || !b.height) continue;
        r = r ? [Math.min(r[0], b.left), Math.min(r[1], b.top), Math.max(r[2], b.right), Math.max(r[3], b.bottom)] : [b.left, b.top, b.right, b.bottom];
      }
      if (r) out.push({id: i.spec.id, block: i.spec.block, fit: +getComputedStyle(i.host).getPropertyValue('--fit'),
        box: [(r[0] - o.left) / k, (r[1] - o.top) / k, (r[2] - r[0]) / k, (r[3] - r[1]) / k].map(Math.round)});
    }
    return out;
  }

  destroy() { this.items.forEach(i => i.host.remove()); this.items = []; }
}

// Join rectangles that overlap or nearly do, so no pixel is read twice.
function merge(rs) {
  for (let again = true; again;) {
    again = false;
    for (let i = 0; i < rs.length && !again; i++) for (let j = i + 1; j < rs.length; j++) {
      const [a, b] = [rs[i], rs[j]], x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]);
      const u = [x, y, Math.max(a[0] + a[2], b[0] + b[2]) - x, Math.max(a[1] + a[3], b[1] + b[3]) - y];
      const cross = a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
      if (cross || u[2] * u[3] <= 1.15 * (a[2] * a[3] + b[2] * b[3])) { rs.splice(j, 1); rs[i] = u; again = true; break; }
    }
  }
  return rs;
}

// Text sizing: a block writes font sizes as calc(120px*var(--fit)) and marks its content [data-fit="min,max" data-lines="3"].
// The largest scale whose content stays inside the item's rect (and the line limit) wins. Measured with motion switched off.
const still = sheet('*,*::before,*::after{animation:none!important;transform:none!important}');
function fit(host, root) {
  const box = root.querySelector('[data-fit]');
  if (!box) return;
  const [min, max] = (box.dataset.fit || '.45,1').split(',').map(Number), lines = +box.dataset.lines || 0;
  const W = host.clientWidth + 1, H = host.clientHeight + 1, tight = [...root.querySelectorAll('[data-nowrap]')];
  const x = lines && (box.matches('[data-text]') ? box : box.querySelector('[data-text]') || box);
  const room = e => { const q = e === box ? host : e.parentElement, c = getComputedStyle(q); return Math.min(W, q.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight) + 1); };
  const ok = f => {
    host.style.setProperty('--fit', f);
    return box.offsetHeight <= H && box.offsetWidth <= W && tight.every(e => e.offsetWidth <= room(e) && e.scrollWidth <= e.clientWidth + 1)
      && (!lines || Math.round(x.offsetHeight / parseFloat(getComputedStyle(x).lineHeight)) <= lines);
  };
  const sheets = [...root.adoptedStyleSheets];
  root.adoptedStyleSheets = [...sheets, still];
  if (!ok(max)) {
    let lo = min, hi = max;
    for (let i = 0; i < 7; i++) { const m = (lo + hi) / 2; ok(m) ? lo = m : hi = m; }
    ok(lo);
  }
  root.adoptedStyleSheets = sheets;
}

const FONTS = {
  Anton: [['Anton', 400]], Bangers: [['Bangers', 400]], Itim: [['Itim', 400]], 'Paytone One': [['PaytoneOne', 400]],
  'Be Vietnam Pro': [['BeVietnamPro-Bold', 700], ['BeVietnamPro-ExtraBold', 800], ['BeVietnamPro-Black', 900]],
  Inter: [['Inter', '100 900']], 'JetBrains Mono': [['JetBrainsMono', '100 800']], 'Baloo 2': [['Baloo2', '400 800']],
  Bricolage: [['Bricolage', '200 800', '75% 100%']],
  Archivo: [['Archivo', '100 900', '62% 125%'], ['ArchivoItalic', '100 900', '62% 125%', 'italic']],
  Saira: [['Saira', '100 900', '50% 125%'], ['SairaItalic', '100 900', '50% 125%', 'italic']],
  Playfair: [['Playfair', '400 900'], ['PlayfairItalic', '400 900', , 'italic']],
  Newsreader: [['Newsreader', '200 800'], ['NewsreaderItalic', '200 800', , 'italic']],
};
const fontJobs = new Map();
export function loadFonts(sets) {
  const used = sets.flatMap(Object.values).join(' '), want = Object.keys(FONTS).filter(f => used.includes(f));
  return Promise.all([...want, 'Inter'].map(f => {
    if (!fontJobs.has(f)) fontJobs.set(f, Promise.all(FONTS[f].map(([file, weight, stretch, style]) => {
      const face = new FontFace(f, `url(${BASE}engine/fonts/${file}.woff2)`, {weight: String(weight), stretch: stretch || 'normal', style: style || 'normal'});
      document.fonts.add(face);
      return face.load();
    })));
    return fontJobs.get(f);
  }));
}
export const FONT_NAMES = Object.keys(FONTS);
