export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;max-width:100%;display:flex;align-items:stretch;animation:wipe .3s var(--io) backwards;filter:drop-shadow(0 14px 26px #0008)}
    .b{width:calc(16px*var(--fit));flex:none;background:var(--accent)}
    .l{padding:calc(14px*var(--fit)) calc(30px*var(--fit)) calc(16px*var(--fit)) calc(26px*var(--fit));background:var(--panel,#0b1b3af0);font-size:calc(var(--size,70px)*var(--fit));line-height:1.12;text-wrap:balance}
    .t{opacity:.42;animation:lit .12s var(--at) linear forwards}.t.k{color:var(--hi,#ffd84d)}
    @keyframes lit{to{opacity:1}}
  `,
  html: p => html`<div class="p"><div class="o" data-fit=".5,1" data-lines="2" data-box><div class="b"></div><div class="l dis" data-text>
    ${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}" style="--at:${Math.max(0, w.at - .04)}s">${w.w}</span> `)}</div></div></div>`,
});
