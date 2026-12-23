export default ({html, css, chars}) => ({
  css: css`
    .z{color:var(--c,#fff)}
    .x{font:800 min(calc(210px*var(--fit)),calc(var(--sky)*.9))/1.1 'JetBrains Mono';letter-spacing:-.02em;padding:.12em .24em;text-align:center;border-radius:20px;background:#08080cE6;border:3px solid #ffffff1c;text-shadow:0 0 .05em #fff8,0 0 .22em var(--c),0 0 .6em var(--c);
      -webkit-mask:radial-gradient(circle,#000 58%,#0003 72%) 0 0/10px 10px;animation:fade .2s backwards}
    .c{animation:fade .01s calc(.25s + var(--i)*.07s) backwards}
  `,
  html: p => html`<div class="z sky bye" style="--c:${p.color || '#FFB020'}"><div class="x" data-fit=".25,1" data-nowrap data-box>${chars(p.text.toUpperCase())}</div></div>`,
});
