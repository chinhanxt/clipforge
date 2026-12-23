export default ({html, css, ease, prog, pic}) => ({
  css: css`.p{position:absolute;border-radius:22px;background-size:cover;background-position:center;box-shadow:0 20px 50px #000a;border:3px solid #ffffff30}.p{width:230px;height:340px;left:var(--hx);top:calc(var(--hy) + 60px);margin:-170px -115px}`,
  html: (p, c) => html`<div class="fill bye">${[...Array(Math.round(p.count || 9))].map((_, i) => html`<div class="p" style="${pic(c, i)}"></div>`)}</div>`,
  ready: root => ({p: [...root.querySelectorAll('.p')]}), busy: p => [[0, (p.count || 9) * .09 + .5]],
  seek(root, t, p, {mem}) { const n = mem.p.length; mem.p.forEach((e, i) => { const k = ease.out(prog(t, i * .09, .45)), a = -78 + 156 * i / (n - 1); e.style.opacity = prog(t, i * .09, .06); e.style.transform = `rotate(${a * k}deg) translateY(${-440 * k}px)`; }); },
});
