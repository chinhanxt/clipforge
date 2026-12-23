export default ({html, css, words}) => ({
  css: css`.t{position:absolute;left:70px;top:190px;width:900px;font:700 calc(108px*var(--fit))/1.08 Inter;letter-spacing:-.04em;color:#17150f}.w{animation:rise .4s calc(var(--i)*.09s) var(--out) backwards}.em{font:italic 700 1.12em/1 Playfair;color:#D8241C;letter-spacing:-.03em}
    .d{position:absolute;inset:0;background:radial-gradient(circle,#17150f 22%,transparent 24%) 0 0/20px 20px;opacity:.13;-webkit-mask:linear-gradient(160deg,transparent 45%,#000)}`,
  html: p => html`<div class="fill bye"><div class="d"></div><div class="t" data-fit=".45,1" data-lines="5" data-text data-box>${words(p.text)}</div></div>`,
});
