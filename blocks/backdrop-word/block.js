export default ({html, css, chars}) => ({
  css: css`
    .z{color:var(--c,#fff)}
    .x{font-size:min(calc(330px*var(--fit)),calc(var(--sky)*.9));line-height:1.05;color:var(--c);opacity:.94;text-shadow:0 20px 70px #000a}
    .serif{font-family:Playfair;font-weight:700;text-transform:none;letter-spacing:-.03em}
    .c{animation:dr .7s calc(var(--i)*.045s) var(--out) backwards}@keyframes dr{from{opacity:0;transform:translateY(-260px)}}
  `,
  html: p => html`<div class="z sky bye" style="--c:${p.color || '#F4EFE2'}"><div class="x dis ${p.font === 'serif' ? 'serif' : ''}" data-fit=".2,1" data-nowrap data-box>${chars(p.text)}</div></div>`,
});
