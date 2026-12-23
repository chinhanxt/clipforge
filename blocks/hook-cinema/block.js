export default ({html, css, words}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;text-shadow:0 2px 3px #000a,0 6px 40px #000d}
    .o{max-width:100%;animation:fadeout .5s calc(var(--d) - .5s) forwards}
    .tag{font:600 calc(30px*var(--fit))/1.2 var(--text);letter-spacing:.42em;text-indent:.42em;text-transform:uppercase;color:var(--accent);animation:track 1.1s var(--out) backwards}
    .r{height:2px;margin:calc(24px*var(--fit)) auto;width:min(620px,80%);background:linear-gradient(90deg,#fff0,var(--accent),#fff0);animation:growx 1.1s var(--out) backwards}
    .x{font-size:calc(118px*var(--fit));line-height:1.04;text-wrap:balance}
    .w>i{animation:blur .9s calc(.15s + var(--i)*.09s) var(--out) backwards}.em{font-style:italic;color:var(--accent)}
    @keyframes track{from{opacity:0;letter-spacing:.9em}}@keyframes fadeout{to{opacity:0;filter:blur(8px)}}
  `,
  html: p => html`<div class="b"><div class="o" data-fit=".45,1.05" data-lines="3" data-box>${p.tag && html`<div class="tag">${p.tag}</div>`}<div class="r"></div><div class="x dis" data-text>${words(p.text)}</div><div class="r"></div></div></div>`,
});
