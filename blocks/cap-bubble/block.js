export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .l{display:flex;flex-wrap:wrap;justify-content:center;gap:calc(12px*var(--fit));font-size:calc(var(--size,72px)*var(--fit));line-height:1}
    .t{padding:.16em .36em .2em;border-radius:1em;background:var(--paper);color:var(--paper-ink);box-shadow:0 8px 0 #0000001f,0 16px 34px #0005;animation:pop .4s var(--at) var(--back) backwards}
    .t.k{background:var(--accent);color:var(--accent-ink)}
    @keyframes pop{from{opacity:0;transform:scale(.3) translateY(60px)}}
  `,
  html: p => html`<div class="p"><div class="l dis" data-fit=".5,1" data-box>${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}" style="--at:${Math.max(0, w.at - .06)}s">${w.w}</span>`)}</div></div>`,
});
