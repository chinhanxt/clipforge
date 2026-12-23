export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;max-width:100%;padding:calc(20px*var(--fit)) calc(34px*var(--fit)) calc(22px*var(--fit));background:var(--panel,#050b09e6);border-left:calc(6px*var(--fit)) solid var(--accent);font-size:calc(var(--size,60px)*var(--fit));line-height:1.24;text-wrap:balance;animation:wipe .2s var(--out) backwards}
    .c{display:inline;opacity:0}.t{white-space:nowrap}.t.k{color:var(--accent)}
    .cur{position:absolute;width:.58em;height:1.05em;background:var(--accent);left:0;top:0}
  `,
  html: p => html`<div class="p"><div class="o dis" data-fit=".5,1" data-lines="2" data-text data-box>
    ${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}">${[...w.w].map((c, i, a) => html`<span class="c" data-t="${(w.at + Math.min(w.len, .4) * i / a.length).toFixed(3)}">${c}</span>`)}</span> `)}<span class="cur"></span></div></div>`,
  ready: root => ({cur: root.querySelector('.cur'), c: [...root.querySelectorAll('.c')].map(e => ({e, t: +e.dataset.t, x: e.offsetLeft + e.offsetWidth, y: e.offsetTop}))}),
  busy: p => p.words.map(w => [w.at, w.at + Math.min(w.len, .4) + .05]),
  seek(root, t, p, {mem: {c, cur}}) {
    let last = c[0];
    for (const q of c) { const on = t >= q.t; q.e.style.opacity = on ? 1 : 0; if (on) last = q; }
    cur.style.transform = `translate(${last.x + 4}px,${last.y}px)`;
  },
});
