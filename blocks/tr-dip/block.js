export default ({html, css}) => ({
  css: css`.s{position:absolute;inset:0;background:#000;animation:go var(--d) var(--io) both}@keyframes go{0%{opacity:0}42%,58%{opacity:1}100%{opacity:0}}`,
  html: () => html`<div class="s"></div>`,
});
