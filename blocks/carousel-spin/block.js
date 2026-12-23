export default ({html, css, ease, prog, clamp, pic}) => ({
  css: css`.p{position:absolute;border-radius:22px;background-size:cover;background-position:center;box-shadow:0 20px 50px #000a;border:3px solid #ffffff30}.p{width:250px;height:370px;left:var(--hx);top:calc(var(--hy) + var(--hw)*1.5);margin:-185px -125px}`,
  html: (p, c) => html`<div class="fill bye">${[...Array(Math.round(p.count || 9))].map((_, i) => html`<div class="p" style="${pic(c, i)}"></div>`)}</div>`,
  ready: root => ({p: [...root.querySelectorAll('.p')]}),
  seek(root, t, p, {mem, spec, dur}) { const n = mem.p.length, r = ease.out(clamp(t / (dur * .85))) * 9.4; mem.p.forEach((e, i) => { const a = r + i * 6.2832 / n, z = Math.cos(a), s = .62 + .4 * (z + 1) / 2; e.style.visibility = (z < 0) === (spec.part === 'back') ? 'visible' : 'hidden'; e.style.zIndex = 50 + Math.round(z * 40); e.style.filter = `brightness(${.55 + .45 * (z + 1) / 2})`; e.style.transform = `translate(${Math.sin(a) * 470}px,${z * 70 - 40}px) scale(${s}) scaleX(${Math.max(.18, Math.abs(z) * .55 + .45)})`; e.style.opacity = prog(t, 0, .2); }); },
});
