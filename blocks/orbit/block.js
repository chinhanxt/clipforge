export default ({html, css, ease, prog, pic}) => ({
  css: css`.p{position:absolute;border-radius:22px;background-size:cover;background-position:center;box-shadow:0 20px 50px #000a;border:3px solid #ffffff30}.p{width:210px;height:310px;left:var(--hx);top:calc(var(--hy) + 60px);margin:-155px -105px}`,
  html: (p, c) => html`<div class="fill bye">${[...Array(Math.round(p.count || 6))].map((_, i) => html`<div class="p" style="${pic(c, i)}"></div>`)}</div>`,
  ready: root => ({p: [...root.querySelectorAll('.p')]}),
  seek(root, t, p, {mem, spec}) { const n = mem.p.length, k = ease.out(prog(t, 0, .7)); mem.p.forEach((e, i) => { const a = t * 1.5 + i * 6.2832 / n, z = Math.sin(a), s = (.82 + .24 * z) * (.4 + .6 * k); e.style.visibility = (z < 0) === (spec.part === 'back') ? 'visible' : 'hidden'; e.style.zIndex = 50 + Math.round(z * 40); e.style.transform = `translate(${Math.cos(a) * 410 * k}px,${z * 300 * k}px) rotate(${Math.cos(a) * 9}deg) scale(${s})`; }); },
});
