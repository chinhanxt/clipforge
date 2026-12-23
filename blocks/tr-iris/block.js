export default ({html, css, ease, prog}) => ({
  css: css`.s{position:absolute;inset:0;background:var(--c)}`,
  html: () => html`<div class="s" style="--c:var(--accent2)"></div><div class="s" style="--c:var(--accent)"></div><div class="s" style="--c:var(--trans,#0b0f2a)"></div>`,
  ready: root => ({s: [...root.querySelectorAll('.s')]}),
  seek(root, t, p, {dur, w, h, mem}) {
    const R = Math.hypot(w, h) / 2 + 20, k = t / dur;
    mem.s.forEach((s, i) => {
      if (k < .5) { const r = R * ease.inout(prog(k, i * .06, .36)); s.style.clipPath = `circle(${r}px at 50% 50%)`; }
      else { const r = R * ease.inout(prog(k, .52 + (2 - i) * .06, .34)); s.style.clipPath = `path(evenodd,'M0 0H${w}V${h}H0ZM${w / 2 - r} ${h / 2}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z')`; }
    });
  },
});
