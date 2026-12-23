export default ({html, css, ease, prog, pic}) => ({
  css: css`.p{position:absolute;border-radius:22px;background-size:cover;background-position:center;box-shadow:0 20px 50px #000a;border:3px solid #ffffff30}.p{width:270px;height:560px;left:50%;top:1240px;margin:-180px -135px;border:12px solid #0b0c10;border-radius:46px}
    .h{position:absolute;left:0;right:0;top:190px;text-align:center;font-size:84px;display:flex;flex-direction:column;align-items:center;gap:6px;animation:rise .5s var(--out) backwards}.h div:nth-child(2){background:#fff;color:#0b0c10;padding:2px 26px 8px}`,
  html: (p, c) => html`<div class="fill bye"><div class="h dis" data-box>${p.lines.map(x => html`<div>${x}</div>`)}</div>${[...Array(4)].map((_, i) => html`<div class="p" style="${pic(c, i)}"></div>`)}</div>`,
  ready: root => ({p: [...root.querySelectorAll('.p')]}), busy: () => [[0, 1]],
  seek(root, t, p, {mem}) { mem.p.forEach((e, i) => { const k = ease.back(prog(t, .1 + i * .07, .6)), a = -24 + 16 * i; e.style.transform = `translate(${(i - 1.5) * 215 * k}px,${600 * (1 - k) + Math.abs(i - 1.5) * 44}px) rotate(${a * k}deg)`; }); },
});
