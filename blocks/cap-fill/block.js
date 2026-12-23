export default ({html, css}) => ({
  css: css`
    .p{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .l{display:flex;flex-wrap:wrap;justify-content:center;font-size:calc(var(--size,112px)*var(--fit));line-height:1.02;filter:var(--cap-glow,drop-shadow(0 4px 2px #0009) drop-shadow(0 12px 26px #000a))}
    .t{margin:0 .13em;color:#0000;-webkit-text-stroke:calc(3.5px*var(--fit)) var(--ink);background:linear-gradient(var(--ink),var(--ink)) 0 0/100% 100% no-repeat;-webkit-background-clip:text;background-clip:text;
      animation:mark var(--len) var(--at) linear backwards,grow .2s var(--g) var(--out) backwards}
    .t.k{background-image:linear-gradient(var(--accent),var(--accent));-webkit-text-stroke-color:var(--accent)}
  `,
  html: p => html`<div class="p"><div class="l dis" data-fit=".4,1" data-lines="2" data-text data-box>
    ${p.words.map((w, i) => html`<span class="t${w.k ? ' k' : ''}" style="--g:${i * .03}s;--at:${w.at}s;--len:${w.len}s">${w.w}</span>`)}</div></div>`,
});
