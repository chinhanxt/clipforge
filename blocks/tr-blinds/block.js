export default ({html, css}) => ({
  css: css`.s{position:absolute;top:0;bottom:0;width:20.4%;left:calc(var(--n)*20%);background:var(--c);animation:go calc(var(--d) - .12s) calc(var(--n)*.03s) linear both}
    @keyframes go{0%{clip-path:inset(100% 0 0 0);animation-timing-function:cubic-bezier(.7,0,.3,1)}44%,56%{clip-path:inset(0);animation-timing-function:cubic-bezier(.7,0,.3,1)}100%{clip-path:inset(0 0 100% 0)}}`,
  html: () => html`${[0, 1, 2, 3, 4].map(n => html`<div class="s" style="--n:${n};--c:${n === 1 ? 'var(--accent)' : 'var(--trans,#0c0c0c)'}"></div>`)}`,
});
