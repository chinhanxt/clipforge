export default ({html, css}) => ({
  css: css`.s{position:absolute;inset:0;background:#fff;animation:go var(--d) linear both}@keyframes go{0%{opacity:0}45%{opacity:.92}55%{opacity:.92}100%{opacity:0}}`,
  html: () => html`<div class="s"></div>`,
});
