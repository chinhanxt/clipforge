export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;padding-bottom:calc(20px*var(--fit))}
    .l{display:flex;flex-wrap:wrap;justify-content:center;font-size:calc(var(--size,100px)*var(--fit));line-height:1.02;paint-order:stroke fill;-webkit-text-stroke:calc(10px*var(--fit)) #050a18;text-shadow:0 10px 30px #000b}
    .t{padding:0 .1em;animation:dash .24s var(--at) var(--out) backwards}.t.k{color:var(--accent)}
    .u{position:absolute;left:0;right:0;bottom:0;height:calc(12px*var(--fit));background:#050a18a0;transform:skewX(-24deg);overflow:hidden}
    .u::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,var(--accent2),var(--accent) 60%);transform-origin:0 0;animation:growx var(--run) linear backwards}
    @keyframes dash{from{opacity:0;transform:translateX(-90px) skewX(22deg)}}
  `,
  html: p => html`<div class="p"><div class="o" data-fit=".45,1" data-lines="2" data-box style="--run:${p.words.at(-1).at + p.words.at(-1).len}s"><div class="l dis" data-text>
    ${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}" style="--at:${Math.max(0, w.at - .05)}s">${w.w}</span>`)}</div><div class="u"></div></div></div>`,
});
