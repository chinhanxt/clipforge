export default ({html, css}) => ({
  css: css`.o{font-size:calc(32px*var(--fit));font-weight:700;opacity:.72;text-align:center;white-space:nowrap;text-shadow:var(--handle-shadow,0 2px 10px #000b);color:var(--handle-ink,#fff);animation:fade .6s .4s backwards}`,
  html: p => html`<div class="o" data-fit=".5,1" data-nowrap>${p.text}</div>`,
});
