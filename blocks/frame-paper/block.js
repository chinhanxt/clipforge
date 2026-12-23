export default ({html, css, window, rand, raw}) => ({
  css: css`
    .bg{position:absolute;inset:0;background:radial-gradient(120% 60% at 50% 0,#fff8 0,#0000 70%),linear-gradient(#ece3d0,#e2d6bd)}
    svg{position:absolute;inset:0;width:100%;height:100%}
    .edge{position:absolute;box-shadow:0 0 0 16px #fffdf6,0 0 0 17px #00000018,0 22px 40px 12px #0005}
    .tp{position:absolute;width:190px;height:58px;background:#f2dc8bd9;box-shadow:0 3px 8px #0003;animation:rise .4s steps(4) backwards}
  `,
  html: (p, c) => {
    const [x, y, w, h] = p.hole, r = rand('paper');
    const f = Array.from({length: 150}, () => { const a = r() * c.w, b = r() * c.h, k = 6 + r() * 26, z = r() * 6.28; return b > y - 20 && b < y + h + 20 ? '' : `<path d="M${a.toFixed(0)} ${b.toFixed(0)}q${(Math.cos(z) * k).toFixed(0)} ${(Math.sin(z) * k).toFixed(0)} ${(Math.cos(z + .7) * k * 1.6).toFixed(0)} ${(Math.sin(z + .7) * k * 1.6).toFixed(0)}"/>`; }).join('');
    return html`${window(p, c, 0)}${raw(`<svg viewBox="0 0 ${c.w} ${c.h}" fill="none" stroke="#7a6a4a" stroke-width="1.6" opacity=".3">${f}</svg>`)}
      <div class="tp" style="left:${c.w / 2 - 95}px;top:${y - 40}px;rotate:-2deg"></div>`;
  },
});
