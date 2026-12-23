export default ({html, css, words}) => ({
  css: css`.k{position:absolute;left:0;top:0;width:1080px;height:860px;background:#F6F3EA;color:#121212;padding:190px 70px 60px;display:flex;align-items:center;animation:dn .55s var(--out) backwards,up .35s calc(var(--d) - .35s) var(--in) forwards}@keyframes dn{from{transform:translateY(-100%)}}@keyframes up{to{transform:translateY(-100%)}}
    .t{font:800 calc(150px*var(--fit))/1.05 Inter;letter-spacing:-.05em}.em{background:#23C45E;color:#fff;border-radius:22px;padding:0 .14em .06em}.g{position:absolute;right:60px;bottom:-34px;background:#23C45E;color:#fff;font:700 40px/1 Inter;padding:16px 28px 20px;border-radius:40px}`,
  html: p => html`<div class="k" data-box><div class="t" data-fit=".4,1" data-lines="4" data-text style="max-height:600px">${words(p.text)}</div>${p.tag && html`<div class="g">${p.tag}</div>`}</div>`,
});
