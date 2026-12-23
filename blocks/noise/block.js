export default ({html, css, rand, ease, prog, pic}) => ({
  css: css`.p{position:absolute;border-radius:22px;background-size:cover;background-position:center;box-shadow:0 20px 50px #000a;border:3px solid #ffffff30}.p{width:290px;height:420px;left:var(--hx);top:var(--ht);margin:-250px -145px}`,
  html: (p, c) => html`<div class="fill bye">${[...Array(Math.round(p.count || 12))].map((_, i) => html`<div class="p" style="${pic(c, i)}"></div>`)}</div>`,
  ready: root => { const r = rand('pile'); return {p: [...root.querySelectorAll('.p')].map((e, i) => ({e, x: (r() - .5) * 720, y: (r() - .62) * 560, a: (r() - .5) * 38}))}; },
  busy: p => [[0, (p.count || 12) * .16 + .4]],
  seek(root, t, _, {mem}) { mem.p.forEach((q, i) => { const k = ease.back(prog(t, i * .16, .35)); q.e.style.opacity = prog(t, i * .16, .08); q.e.style.transform = `translate(${q.x}px,${q.y}px) rotate(${q.a}deg) scale(${.5 + .5 * k})`; }); },
});
