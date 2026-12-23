export default ({html, css, icon}) => ({
  css: css`
    .o{position:absolute;left:0;bottom:0;max-width:100%;display:flex;align-items:center;gap:calc(20px*var(--fit));padding:calc(16px*var(--fit)) calc(34px*var(--fit)) calc(18px*var(--fit)) calc(16px*var(--fit));background:var(--paper);color:var(--paper-ink);border-radius:calc(var(--radius)*1.2);box-shadow:var(--shadow);font-size:calc(44px*var(--fit));line-height:1.14;animation:left .5s var(--out) backwards,bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .i{display:grid;place-items:center;flex:none;width:1.75em;height:1.75em;border-radius:calc(var(--radius)*.8);background:var(--accent);color:var(--accent-ink);animation:punch .4s .16s var(--out) backwards}
  `,
  html: p => html`<div class="o" data-fit=".5,1" data-lines="2" data-box>${p.icon && html`<div class="i">${icon(p.icon)}</div>`}<span data-text>${p.text}</span></div>`,
});
