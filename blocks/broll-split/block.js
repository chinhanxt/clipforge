export default ({html, css, pic}) => ({
  css: css`.k{position:absolute;left:0;top:0;width:1080px;height:900px;background-size:cover;background-position:center;border-bottom:10px solid #fff;animation:dn .5s var(--out) backwards,up .35s calc(var(--d) - .35s) var(--in) forwards}@keyframes dn{from{transform:translateY(-102%)}}@keyframes up{to{transform:translateY(-102%)}}
    .g{position:absolute;right:60px;top:800px;background:#fff;color:#111;font:800 76px/1 Inter;letter-spacing:-.04em;padding:30px 40px 36px 74px;rotate:-5deg;clip-path:polygon(9% 0,100% 0,100% 100%,9% 100%,0 50%);animation:punch .35s .4s var(--out) backwards}.g::before{content:"";position:absolute;left:36px;top:50%;width:20px;height:20px;margin-top:-10px;border-radius:50%;background:#111}`,
  html: (p, c) => html`<div class="fill bye"><div class="k" style="${pic(c, 1)}"></div><div class="g" data-box>${p.text}</div></div>`,
});
