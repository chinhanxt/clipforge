export default ({html, css, rand}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .l{display:flex;flex-wrap:wrap;justify-content:center;font-size:calc(var(--size,122px)*var(--fit));line-height:1.06;letter-spacing:.02em;
      paint-order:stroke fill;-webkit-text-stroke:calc(20px*var(--fit)) #14101f;text-shadow:calc(7px*var(--fit)) calc(9px*var(--fit)) 0 #14101f}
    .t{margin:0 .1em;rotate:var(--r);animation:boing .42s var(--at) linear backwards}
    .t.k{color:var(--accent);font-size:1.14em}
    @keyframes boing{0%{opacity:0;transform:scale(.2)}22%{opacity:1;transform:scale(1.28,.86)}44%{transform:scale(.88,1.14)}66%{transform:scale(1.07,.95)}100%{transform:none}}
  `,
  html: (p, {spec}) => {
    const r = rand(spec.id);
    return html`<div class="p"><div class="l dis" data-fit=".45,1" data-lines="2" data-text data-box>
      ${p.words.map(w => html`<span class="t${w.k ? ' k' : ''}" style="--r:${(r() * 9 - 4.5).toFixed(1)}deg;--at:${Math.max(0, w.at - .06)}s">${w.w}</span>`)}</div></div>`;
  },
});
