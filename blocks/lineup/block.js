export default ({html, css, ease, prog}) => ({
  css: css`
    .t{position:absolute;left:var(--hx);top:calc(var(--hy) + 40px);width:170px;height:200px;margin:-100px -85px;border-radius:24px;background:#14161ff5;border:2px solid #ffffff2b;box-shadow:0 18px 40px #000a;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;color:#fff}
    .t b{font:italic 700 74px/1 Playfair;color:var(--accent)}.t span{font:600 25px/1.1 Inter;text-align:center;padding:0 8px}
  `,
  html: p => html`<div class="fill bye" data-box>${p.items.map((x, i) => html`<div class="t"><b>${String(i + 1).padStart(2, '0')}</b><span>${x}</span></div>`)}</div>`,
  ready: root => ({t: [...root.querySelectorAll('.t')]}), busy: p => [[0, .7 + p.items.length * .05]],
  seek(root, t, p, {mem, spec}) { const n = mem.t.length, R = Math.max(420, Math.min(spec.head[1] - 260, 470)), sp = Math.min(150, n * 24); mem.t.forEach((e, i) => { const k = ease.back(prog(t, i * .05, .55)), a = (n > 1 ? -sp / 2 + sp * i / (n - 1) : 0) * k; e.style.transform = `rotate(${a}deg) translateY(${-R * k}px)`; e.style.opacity = prog(t, i * .05, .15); }); },
});
