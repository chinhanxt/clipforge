// Toolkit handed to every block: safe HTML, text splitting, numbers, easing, icons. No imports needed in a block file.
import {ICONS} from './icons.js';
import {LOGOS} from './logos.js';

class Raw { constructor(s) { this.s = s; } toString() { return this.s; } }
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const flat = v => v == null || v === false || v === true ? '' : Array.isArray(v) ? v.map(flat).join('') : v instanceof Raw ? v.s : esc(v);
const raw = s => new Raw(s);
const html = (st, ...v) => raw(st.reduce((a, s, i) => a + s + (i < v.length ? flat(v[i]) : ''), ''));      // values are escaped
const css = String.raw;

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, k) => a + (b - a) * k;
const prog = (t, a, d) => clamp((t - a) / d);
const ease = {
  out: x => 1 - (1 - x) ** 4,
  expo: x => x >= 1 ? 1 : 1 - 2 ** (-10 * x),
  inout: x => x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2,
  back: x => 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2,
};
const rand = seed => { let s = 0; for (const c of String(seed)) s = (s * 31 + c.charCodeAt(0)) >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32); };

// "GTA 6 is *9% done*" -> [{w, em}]. *stars* mark the words a style may emphasise.
function tokens(text) {
  const out = [];
  let em = false, glue = false;
  for (const part of String(text ?? '').split(/(\*)/)) {
    if (part === '*') { em = !em; continue; }
    part.split(/\s+/).forEach((w, i) => {                    // '"*Wow*!"' stays one word: marks may touch punctuation
      if (!w) { glue = false; return; }
      const last = out.at(-1);
      if (!i && glue && last && /^[^\p{L}\p{N}]+$/u.test(w)) last.w += w;
      else if (!i && glue && last && /^[^\p{L}\p{N}]+$/u.test(last.w)) { last.w += w; last.em = em; }
      else out.push({w, em});
      glue = true;
    });
  }
  return out;
}
const plain = text => String(text ?? '').replace(/\*/g, '');
// words(text) -> <span class="w em" style="--i:3"><i>word</i></span> ... ; the inner <i> lets a line mask its words
const words = (text, from = 0) => raw(tokens(text).map((x, i) => `<span class="w${x.em ? ' em' : ''}" style="--i:${from + i}"><i>${esc(x.w)}</i></span>`).join(' '));
const chars = (text, from = 0) => raw([...String(text ?? '')].map((c, i) => `<span class="c" style="--i:${from + i}">${c === ' ' ? '&nbsp;' : esc(c)}</span>`).join(''));

// Split into at most `max` lines of similar length, keeping *marks* attached to their words. -> [[{w, em}]]
function lines(text, max = 3, per = 16) {
  const ws = tokens(text), len = a => a.reduce((n, x) => n + x.w.length + 1, -1), total = len(ws);
  const n = Math.min(max, ws.length, Math.max(1, Math.ceil(total / per)));
  let best = [ws], cost = Infinity;
  const go = (from, left, acc) => {
    if (left === 1) {
      const all = [...acc, ws.slice(from)], c = Math.max(...all.map(len)) + (len(all.at(-1)) < 4 ? 3 : 0);
      if (c < cost) { cost = c; best = all; }
      return;
    }
    for (let i = from + 1; i <= ws.length - left + 1; i++) go(i, left - 1, [...acc, ws.slice(from, i)]);
  };
  if (ws.length <= 16) go(0, n, []);
  return best;
}
const span = (ws, from = 0) => raw(ws.map((x, i) => `<span class="w${x.em ? ' em' : ''}" style="--i:${from + i}"><i>${esc(x.w)}</i></span>`).join(' '));

// "$44,000" -> prefix "$", n 44000, suffix "" ...; count() writes the value on its way up at progress k (0..1)
function number(text) {
  const m = /^(.*?)(-?\d[\d.,]*)(.*)$/.exec(String(text ?? '').trim());
  if (!m) return null;
  let d = m[2].replace(/[.,]$/, '');
  const tail = m[2].slice(d.length) + m[3];
  const group = /^\d{1,3}([.,]\d{3})+$/.test(d) ? d.match(/[.,]/)[0] : '';
  const dec = group ? '' : (d.match(/[.,](\d+)$/) || [])[1] || '';
  return {pre: m[1], n: parseFloat(group ? d.replace(/[.,]/g, '') : d.replace(',', '.')), suf: tail, dec: dec.length, sep: dec ? d.match(/[.,]/)[0] : '.', group};
}
function count(text, k) {
  const v = number(text);
  if (!v) return String(text ?? '');
  let s = (v.n * k).toFixed(v.dec);
  if (v.sep === ',') s = s.replace('.', ',');
  if (v.group) s = s.replace(/\B(?=(\d{3})+$)/g, v.group);
  return v.pre + s + v.suf;
}

const icon = (name, cls = '') => raw(`<svg class="ic ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ICONS.sparkles}</svg>`);

export const kit = {html, raw, css, esc, clamp, lerp, prog, ease, rand, tokens, plain, words, chars, lines, span, number, count, icon, icons: Object.keys(ICONS)};

// Background with a rounded window, for frame blocks: .bg is everything outside the picture, .edge its outline.
kit.window = ({hole: [x, y, w, h]}, {w: W, h: H}, r = 0) => raw(`<div class="bg" style="clip-path:path(evenodd,'M0 0H${W}V${H}H0ZM${x + r} ${y}H${x + w - r}A${r} ${r} 0 0 1 ${x + w} ${y + r}V${y + h - r}A${r} ${r} 0 0 1 ${x + w - r} ${y + h}H${x + r}A${r} ${r} 0 0 1 ${x} ${y + h - r}V${y + r}A${r} ${r} 0 0 1 ${x + r} ${y}Z')"></div><div class="edge" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px;border-radius:${r}px"></div>`);

// Picture number i of the clip (frames of the footage) as an inline style; a soft gradient when there is none.
kit.pic = ({comp}, i) => { const m = comp.media || [], n = m.length; return raw(n ? `background-image:url('${esc(m[i % n])}')${i >= n ? `;filter:${['saturate(1.4)', 'grayscale(1)', 'sepia(.5)', 'hue-rotate(35deg)'][(i / n | 0) % 4]}` : ''}` : `background-image:linear-gradient(${120 + i * 40}deg,hsl(${i * 47 % 360} 55% 42%),hsl(${(i * 47 + 60) % 360} 60% 18%))`); };
// "YouTube" -> {title, hex, svg} or null
kit.logo = name => { const k = String(name).toLowerCase().replace(/[^a-z0-9]/g, ''), l = LOGOS[k] || LOGOS[Object.keys(LOGOS).find(q => q.replace(/[^a-z0-9]/g, '') === k || LOGOS[q][0].toLowerCase().replace(/[^a-z0-9]/g, '') === k)]; return l ? {title: l[0], hex: l[1], svg: raw(`<svg viewBox="0 0 24 24"><path d="${l[2]}"/></svg>`)} : null; };
