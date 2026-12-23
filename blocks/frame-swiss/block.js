export default ({html, css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:linear-gradient(90deg,#0000 0 135px,#0c0c0c1c 135px 137px,#0000 137px 405px,#0c0c0c1c 405px 407px,#0000 407px 675px,#0c0c0c1c 675px 677px,#0000 677px 945px,#0c0c0c1c 945px 947px,#0000 947px),#f3f1ec}
    .c{position:absolute;right:0;width:133px;background:var(--accent);transform-origin:0 0;animation:growy .6s var(--io) backwards}
  `,
  html: (p, c) => { const [, y, , h] = p.hole; return html`${window(p, c, 0)}<div class="c" style="top:0;height:${y}px"></div><div class="c" style="top:${y + h}px;height:${c.h - y - h}px"></div>`; },
});
