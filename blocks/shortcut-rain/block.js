export default ({html, css, rand}) => ({
  css: css`
    .k{position:absolute;top:0;padding:22px 34px 30px;border-radius:24px;background:linear-gradient(#fff,#dcdfe6);color:#15171d;font:700 56px/1 Inter;box-shadow:0 12px 0 #a9aeba,0 30px 40px #0008}
  `,
  html: p => html`<div class="fill bye">${[...Array(16)].map((_, i) => html`<div class="k">${p.items[i % p.items.length]}</div>`)}</div>`,
  ready: root => { const r = rand('keys'); return {k: [...root.querySelectorAll('.k')].map((e, i) => ({e, x: 40 + (i * 397 % 900), d: r() * 1.1, v: 1000 + r() * 500, a: r() * 90 - 45, w: r() * 70 - 35}))}; },
  seek(root, t, p, {mem}) { for (const q of mem.k) { const s = Math.max(0, t - q.d); q.e.style.transform = `translate(${q.x}px,${-220 + q.v * s + 500 * s * s}px) rotate(${q.a + q.w * s}deg)`; } },
});
