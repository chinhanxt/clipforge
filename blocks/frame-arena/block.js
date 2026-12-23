export default ({html, css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:repeating-linear-gradient(102deg,#ffffff0a 0 26px,#0000 26px 78px),radial-gradient(70% 26% at 50% 4%,#2f62d8 0,#0000 100%),radial-gradient(70% 26% at 50% 98%,#2f62d8 0,#0000 100%),#061636}
    .u{position:absolute;left:-40px;right:-40px;height:18px;background:repeating-linear-gradient(115deg,var(--accent) 0 60px,#fff 60px 78px);animation:growx .6s var(--io) backwards}
  `,
  html: (p, c) => html`${window(p, c, 0)}<div class="u" style="top:${p.hole[1] - 18}px;transform-origin:0 0"></div><div class="u" style="top:${p.hole[1] + p.hole[3]}px;transform-origin:100% 0"></div>`,
});
