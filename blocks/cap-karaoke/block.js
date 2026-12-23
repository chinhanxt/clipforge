export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .l{display:flex;flex-wrap:wrap;justify-content:center;font-size:calc(var(--size,86px)*var(--fit));line-height:1.14;
      paint-order:stroke fill;-webkit-text-stroke:calc(15px*var(--fit)) #07090f;stroke-linejoin:round;text-shadow:0 calc(7px*var(--fit)) 0 #07090f,0 14px 34px #000b}
    .t{padding:0 .12em;animation:rise .18s var(--g) var(--out) backwards,act var(--len) var(--at) linear}
    @keyframes act{0%{color:var(--accent);transform:scale(1.16)}30%,99.9%{color:var(--accent);transform:scale(1.07)}}
  `,
  html: p => html`<div class="p"><div class="l dis" data-fit=".5,1" data-lines="2" data-text data-box>
    ${p.words.map((w, i) => html`<span class="t" style="--g:${i * .025}s;--at:${w.at}s;--len:${w.len}s">${w.w}</span>`)}</div></div>`,
});
