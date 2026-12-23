export default ({html, css, ease, prog, count, pic}) => ({
  css: css`.g{position:absolute;inset:-40px;display:grid;grid-template-columns:repeat(4,1fr);gap:14px;rotate:-4deg;scale:1.12}
    .p{height:390px;border-radius:18px;background-size:cover;background-position:center;filter:brightness(.62);animation:grow .4s calc(var(--i)*.03s) var(--back) backwards}
    .n{position:absolute;left:0;right:0;top:calc(var(--hy) + var(--hw)*1.7);display:flex;flex-direction:column;align-items:center;text-shadow:0 8px 40px #000}.n b{font:900 calc(150px*var(--fit))/1 Inter;letter-spacing:-.05em}.n span{font:600 44px Inter}`,
  html: (p, c) => c.spec.part === 'back' ? html`<div class="g bye">${[...Array(20)].map((_, i) => html`<div class="p" style="--i:${(i * 7) % 20};${pic(c, i)}"></div>`)}</div>` : html`<div class="n bye" data-fit=".4,1" data-box><b class="num" data-nowrap>${p.value}</b><span>${p.label}</span></div>`,
  ready: root => ({n: root.querySelector('b')}), busy: () => [[0, 1.8]],
  seek(root, t, p, {mem}) { if (mem.n) mem.n.textContent = count(p.value, ease.out(prog(t, .2, 1.5))); },
});
