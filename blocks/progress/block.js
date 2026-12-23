export default ({html, css}) => ({
  css: css`.t{position:absolute;inset:0;background:#0006}.f{height:100%;background:var(--accent);transform-origin:0 0;animation:growx var(--d) linear}`,
  html: () => html`<div class="t"><div class="f"></div></div>`,
});
