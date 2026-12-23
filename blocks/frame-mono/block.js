export default ({html, css, window}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:repeating-linear-gradient(#0000 0 3px,#0006 3px 6px),linear-gradient(#3dffa21a 2px,#0000 2px) 0 0/100% 60px,linear-gradient(90deg,#3dffa21a 2px,#0000 2px) 0 0/60px 100%,radial-gradient(80% 50% at 50% 50%,#0c2a1e,#030806)}
    .q{position:absolute;width:86px;height:86px;border:solid var(--accent);border-width:8px 0 0 8px}
  `,
  html: (p, c) => { const [x, y, w, h] = p.hole; return html`${window(p, c, 0)}${[[x + 22, y + 22, 0], [x + w - 108, y + 22, 90], [x + w - 108, y + h - 108, 180], [x + 22, y + h - 108, 270]].map(([a, b, r]) => html`<div class="q" style="left:${a}px;top:${b}px;rotate:${r}deg"></div>`)}`; },
});
