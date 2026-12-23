export default ({html, css}) => ({
  css: css`.s{position:absolute;top:-5%;bottom:-5%;left:-30%;width:160%;transform:translateX(-130%) skewX(-16deg);animation:go var(--d) calc(var(--n)*.035s) cubic-bezier(.6,.05,.4,.95) both}
    @keyframes go{from{transform:translateX(-130%) skewX(-16deg)}to{transform:translateX(130%) skewX(-16deg)}}`,
  html: () => html`${['var(--accent2)', 'var(--accent)', '#0a0a12'].map((c, n) => html`<div class="s" style="--n:${n};background:${c}"></div>`)}`,
});
