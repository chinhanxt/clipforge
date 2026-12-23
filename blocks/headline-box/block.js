export default ({html, css}) => ({
  css: css`.o{position:absolute;left:0;right:0;top:180px;display:flex;flex-direction:column;align-items:center;gap:8px;font:800 calc(92px*var(--fit))/1.12 Inter;letter-spacing:-.045em;text-shadow:0 6px 30px #000b}.o div{animation:rise .4s var(--out) backwards}.o div+div{background:#fff;color:#101114;padding:0 .24em .08em;text-shadow:none;animation:wipe .4s .18s var(--out) backwards}`,
  html: p => html`<div class="fill bye"><div class="o" data-fit=".5,1" data-box>${p.lines.map(x => html`<div data-nowrap>${x}</div>`)}</div></div>`,
});
