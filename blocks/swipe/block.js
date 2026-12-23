export default ({html, css}) => ({
  css: css`.l{position:absolute;bottom:470px;padding:12px 30px 16px;border-radius:40px;background:#000a;font:700 40px Inter;animation:fade .3s .3s backwards}`,
  html: p => html`<div class="fill bye">${p.a && html`<div class="l" style="left:60px">${p.a}</div>`}${p.b && html`<div class="l" style="right:60px">${p.b}</div>`}</div>`,
});
