export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .l{display:flex;gap:0 .22em;justify-content:center;font-size:calc(var(--size,170px)*var(--fit));line-height:1.08;white-space:nowrap;transform:skewX(var(--skew));
      paint-order:stroke fill;-webkit-text-stroke:calc(18px*var(--fit)) #05070f;text-shadow:0 calc(12px*var(--fit)) 0 #05070f,0 26px 50px #000a}
    .t{display:inline-block;animation:hit .2s var(--at) var(--out) backwards}
    .t.k{color:var(--accent)}
    @keyframes hit{0%{opacity:0;transform:scale(1.7) rotate(-3deg)}60%{opacity:1;transform:scale(.95)}100%{transform:none}}
  `,
  html: p => html`<div class="p"><div class="l dis" data-fit=".4,1" data-lines="1" data-text data-nowrap data-box>
    ${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}" style="--at:${Math.max(0, w.at - .04)}s">${w.w}</span>`)}</div></div>`,
});
