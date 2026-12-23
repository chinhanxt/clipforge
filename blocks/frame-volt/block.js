export default ({html, css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:radial-gradient(#ffffff14 2px,#0000 2.6px) 0 0/34px 34px,linear-gradient(112deg,#0000 0 16%,#8103fc 16.1% 23%,#0000 23.1% 27%,#8103fc66 27.1% 29%,#0000 29.1% 71%,#8103fc66 71.1% 73%,#0000 73.1% 77%,#8103fc 77.1% 85%,#0000 85.1%),linear-gradient(#0b0716,#160a2c 50%,#0b0716)}
    .k{position:absolute;width:150px;height:150px;border:solid var(--accent);animation:lock .5s var(--out) backwards}
    .a{border-width:12px 0 0 12px;--x:-90px;--y:-90px}.z{border-width:0 12px 12px 0;--x:90px;--y:90px}
    @keyframes lock{from{opacity:0;transform:translate(var(--x),var(--y))}}
  `,
  html: (p, c) => { const [x, y, w, h] = p.hole; return html`${window(p, c, 0)}<div class="k a" style="left:${Math.max(14, x - 6)}px;top:${y - 6}px"></div><div class="k z" style="left:${Math.min(c.w - 164, x + w - 144)}px;top:${y + h - 144}px"></div>`; },
});
