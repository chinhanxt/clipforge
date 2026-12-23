export default ({html, css}) => ({
  css: css`.z{position:absolute;left:0;right:0;top:calc(var(--hy) + var(--hw)*2);display:flex;justify-content:center}.t{padding:16px 54px 22px;font:700 calc(76px*var(--fit))/1.1 'Itim';color:#17150d;background:linear-gradient(90deg,#f5cf1b,#ffe04a 12% 88%,#f0c814);rotate:-2.5deg;clip-path:polygon(0 0,1.5% 14%,0 30%,1.5% 48%,0 66%,1.5% 84%,0 100%,100% 100%,98.5% 84%,100% 66%,98.5% 48%,100% 30%,98.5% 14%,100% 0);animation:tp .3s var(--out) backwards}@keyframes tp{from{opacity:0;transform:scale(1.6) rotate(5deg)}}`,
  html: p => html`<div class="z bye" style="filter:drop-shadow(0 12px 18px #0007)"><div class="t" data-fit=".5,1" data-nowrap data-box>${p.text}</div></div>`,
});
