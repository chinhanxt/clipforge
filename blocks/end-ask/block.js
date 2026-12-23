export default ({html, css, words, icon}) => ({
  css: css`
    .card{width:100%;padding:calc(48px*var(--fit)) calc(50px*var(--fit)) calc(50px*var(--fit));text-align:center;animation-name:var(--enter,grow);animation-duration:.5s;animation-delay:0s}
    .x{font-size:calc(88px*var(--fit));line-height:1.06;text-wrap:balance}.w>i{animation:rise .45s calc(.08s + var(--i)*.05s) var(--out) backwards}.em{color:var(--accent-text,var(--accent))}
    .c{display:inline-flex;align-items:center;gap:.5em;margin-top:.7em;padding:.36em .9em .44em;border-radius:9em;background:var(--accent);color:var(--accent-ink);font-size:calc(44px*var(--fit));animation:punch .45s .42s var(--out) backwards}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1.05" data-lines="4" data-box><div class="x dis" data-text>${words(p.text)}</div>${p.cta && html`<div class="c">${icon('message-circle')}<span>${p.cta}</span></div>`}</div></div>`,
});
