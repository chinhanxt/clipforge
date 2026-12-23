export default ({html, css, words}) => ({
  css: css`
    .card{position:relative;width:100%;padding:calc(52px*var(--fit)) calc(56px*var(--fit)) calc(44px*var(--fit))}
    .q{position:absolute;left:calc(34px*var(--fit));top:calc(-46px*var(--fit));font:900 calc(230px*var(--fit))/1 var(--serif);color:var(--accent);height:.5em;animation:punch .45s .1s var(--out) backwards}
    .x{font-size:calc(66px*var(--fit));line-height:1.16;letter-spacing:-.02em;text-wrap:balance;text-transform:none}
    .w>i{animation:blur .4s calc(.12s + var(--i)*.05s) var(--out) backwards}.em{color:var(--accent-text,var(--accent))}
    .n{display:flex;align-items:center;gap:.6em;margin-top:.8em;font-size:calc(38px*var(--fit));opacity:.75;animation:left .5s .4s var(--out) backwards}.n::before{content:"";width:1.6em;height:4px;background:var(--accent)}
  `,
  html: p => html`<div class="ctr"><div class="card" data-fit=".45,1.1" data-lines="5" data-box><div class="q">“</div><div class="x" data-text>${words(p.text)}</div>${p.who && html`<div class="n">${p.who}</div>`}</div></div>`,
});
