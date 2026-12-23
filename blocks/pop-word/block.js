export default ({html, css}) => ({
  css: css`
    .z{color:var(--c,#fff)}
    .x{font-size:min(calc(400px*var(--fit)),calc(var(--sky)*.9));line-height:1;color:var(--c);padding:0 10px;text-shadow:0 14px 60px #0009;animation:pw .42s var(--back) backwards,bye .2s calc(var(--d) - .2s) var(--in) forwards}
    @keyframes pw{from{opacity:0;transform:scale(.4) translateY(180px)}}
  `,
  html: p => html`<div class="z sky" style="--c:${p.color || 'var(--accent)'}"><div class="x dis" data-fit=".25,1" data-nowrap data-box>${p.text}</div></div>`,
});
