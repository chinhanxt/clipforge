export default ({html, css, logo}) => ({
  css: css`.d{position:absolute;left:150px;right:150px;top:var(--hy);border-top:10px dashed #fff;transform-origin:0 50%;animation:wipe .5s .3s var(--io) backwards;filter:drop-shadow(0 3px 8px #000)}
    .t{position:absolute;top:var(--hy);width:190px;margin-top:-95px;text-align:center;font:700 34px Inter;text-shadow:0 3px 14px #000;animation:pin .45s var(--a) var(--back) backwards}.t i{display:grid;place-items:center;width:190px;height:190px;border-radius:44px;background:#fff;color:var(--c);box-shadow:0 18px 44px #0009;margin-bottom:14px;font:900 110px Inter}.t svg{width:112px;height:112px;fill:currentColor}
    @keyframes pin{from{opacity:0;transform:scale(.4)}}`,
  html: (p, c) => c.spec.part === 'back' ? html`<div class="fill bye"><div class="d"></div></div>` : html`<div class="fill bye" data-box>${[p.a, p.b].map((x, i) => { const l = logo(x); return html`<div class="t" style="${i ? 'right' : 'left'}:50px;--a:${i * .16}s;--c:${l ? l.hex : '#111'}"><i>${l ? l.svg : x[0].toUpperCase()}</i>${l ? l.title : x}</div>`; })}</div>`,
});
