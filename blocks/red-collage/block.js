export default ({html, css}) => ({
  css: css`.t{font:400 min(calc(480px*var(--fit)),calc(var(--sky)*.9))/1.05 Anton;color:#F01818;text-shadow:0 0 70px #f018;animation:punch .3s var(--out) backwards}
    .l{position:absolute;left:64px;bottom:440px;font:900 calc(118px*var(--fit))/1.04 Inter;letter-spacing:-.05em;text-shadow:0 8px 30px #000}.l div{animation:st .22s calc(.35s + var(--i)*.28s) var(--in) backwards}.l div:nth-child(2){color:#F01818}@keyframes st{from{opacity:0;transform:scale(1.7)}}`,
  html: (p, c) => c.spec.part === 'back' ? html`<div class="fill bye"><div class="t sky"><div data-fit=".25,1" data-nowrap data-box>${p.text.toUpperCase()}</div></div></div>` : html`<div class="fill bye"><div class="l" data-fit=".5,1" data-box>${p.lines.map((x, i) => html`<div style="--i:${i}">${x}</div>`)}</div></div>`,
});
