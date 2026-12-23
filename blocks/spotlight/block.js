export default ({html, css}) => ({
  css: css`.t{font:italic 700 min(calc(330px*var(--fit)),calc(var(--sky)*.9))/1.1 Playfair;color:#fff;text-shadow:0 0 24px var(--c),0 0 90px var(--c),0 0 160px var(--c);animation:on .6s .25s linear backwards}@keyframes on{0%{opacity:0}12%{opacity:.9}20%{opacity:.2}38%{opacity:1}46%{opacity:.5}100%{opacity:1}}`,
  html: p => html`<div class="fill bye" style="--c:${p.color || '#FF7A3D'}"><div class="t sky"><div data-fit=".25,1" data-nowrap data-box>${p.text || ''}</div></div></div>`,
});
