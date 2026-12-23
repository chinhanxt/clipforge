export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .l{font-size:calc(var(--size,74px)*var(--fit));line-height:1.18;text-align:center;text-wrap:balance;text-shadow:0 2px 4px #0009,0 4px 26px #000c}
    .t{display:inline-block;animation:blur .34s var(--at) var(--out) backwards}
    .t.k{font-family:var(--serif);font-style:italic;font-weight:600;font-stretch:100%;color:var(--accent);font-size:1.12em;line-height:1;text-transform:none;letter-spacing:-.01em}
  `,
  html: p => html`<div class="p"><div class="l dis" data-fit=".5,1" data-lines="2" data-text data-box>
    ${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}" style="--at:${Math.max(0, w.at - .08)}s">${w.w}</span> `)}</div></div>`,
});
