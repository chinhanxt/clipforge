export default ({html, css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:repeating-linear-gradient(90deg,#ffffff09 0 2px,#0000 2px 90px),repeating-linear-gradient(#ffffff09 0 2px,#0000 2px 90px),linear-gradient(#0c1f45,#071230 60%,#0a1836)}
    .u{position:absolute;left:0;height:12px;width:100%;background:linear-gradient(90deg,var(--accent) 38%,#fff 38% 39%,#ffffff2b 39%);transform-origin:0 0;animation:growx .7s var(--io) backwards}
  `,
  html: (p, c) => html`${window(p, c, 0)}<div class="u" style="top:${p.hole[1] - 12}px"></div><div class="u" style="top:${p.hole[1] + p.hole[3]}px;transform:scaleX(-1);animation:none"></div>`,
});
