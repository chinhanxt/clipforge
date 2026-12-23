export default ({html, css}) => ({
  css: css`.z{position:absolute;left:0;right:0;top:min(1080px,calc(var(--hy) + var(--hw)*1.7));display:flex;justify-content:center}.t{padding:8px 44px 14px;border:14px solid var(--c);outline:5px solid var(--c);outline-offset:8px;border-radius:14px;color:var(--c);font:400 calc(190px*var(--fit))/1.1 Anton;letter-spacing:.03em;rotate:-9deg;background:#fff1;-webkit-mask:radial-gradient(circle at 20% 30%,#000 60%,#000b) ,radial-gradient(circle,#000,#000c);animation:st .22s var(--in) backwards}@keyframes st{from{opacity:0;transform:scale(3)}}`,
  html: p => html`<div class="z bye" style="--c:${p.color || '#E5231B'}"><div class="t" data-fit=".3,.95" data-nowrap data-box>${p.text.toUpperCase()}</div></div>`,
});
