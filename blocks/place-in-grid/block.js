export default ({html, css, ease, prog, clamp, icon, pic}) => ({
  css: css`.p{position:absolute;width:324px;height:576px;border-radius:26px;background-size:cover;background-position:center;box-shadow:0 14px 34px #0008}
    .p b{position:absolute;left:18px;bottom:14px;font:700 34px Inter;color:#fff;text-shadow:0 2px 8px #000;display:flex;gap:8px;align-items:center}`,
  html: (p, c) => html`<div class="fill bye">${[0, 1, 2, 3, 5, 6, 7, 8].map((q, i) => html`<div class="p" style="left:${36 + q % 3 * 342}px;top:${78 + (q / 3 | 0) * 594}px;${pic(c, i)}"><b>${icon('play')}${p.views[i % p.views.length]}</b></div>`)}</div>`,
  ready: root => ({p: [...root.querySelectorAll('.p')]}), busy: () => [[0, 1.6]],
  seek(root, t, p, {mem}) { mem.p.forEach((e, i) => { const k = prog(t, .45 + i * .07, .3); e.style.transform = `scale(${ease.back(k)})`; e.style.opacity = clamp(k * 5); }); },
});
