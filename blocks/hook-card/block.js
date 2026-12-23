export default ({html, css, words}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .c{max-width:100%;background:var(--paper);color:var(--paper-ink);border-radius:var(--radius);padding:calc(30px*var(--fit)) calc(44px*var(--fit)) calc(34px*var(--fit));font-size:calc(76px*var(--fit));line-height:1.12;letter-spacing:-.02em;font-weight:var(--dw);
      text-align:center;text-wrap:balance;box-shadow:var(--shadow);animation:pop .5s var(--out) backwards,bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .w>i{animation:up .45s calc(.08s + var(--i)*.035s) var(--out) backwards}
    .em{color:var(--accent)}
    @keyframes pop{from{opacity:0;transform:translateY(60px) scale(.86) rotate(-2deg)}}
    @keyframes up{from{opacity:0;transform:translateY(.5em)}}
  `,
  html: p => html`<div class="b"><div class="c dis" data-fit=".5,1.2" data-lines="4" data-box><span data-text style="display:block">${words(p.text)}</span></div></div>`,
});
