export default ({html, css, rand}) => ({
  css: css`
    .pg{position:absolute;inset:0;overflow:hidden;visibility:hidden;color:#17150f}
    .pg p{position:absolute;left:-14%;width:128%;font:500 74px/1.42 Newsreader;text-align:justify;opacity:.72;top:-60px}
    .k{position:absolute;left:50%;top:calc(var(--ht) + var(--hw)*.1);transform:translate(-50%,-100%);font:700 calc(118px*var(--fit))/1.15 Newsreader;padding:.02em .2em .08em;background:var(--c);color:#fff;white-space:nowrap}
  `,
  html: p => { const w = 'the early while still possible even though this week people looked once before clips and everyone called it unsettling to watch again until finally another whole page said so'.split(' ');
    return html`<div class="fill bye" style="--c:${p.color || '#D8241C'}">${[...Array(7)].map((_, i) => { const r = rand('p' + i); return html`<div class="pg" style="background:${['#EFE9DA', '#fff', '#E4DDCB', '#F7F3E8'][i % 4]}"><p style="font-size:${60 + r() * 34 | 0}px;${i % 3 === 1 ? 'font-weight:700' : ''}">${[...Array(190)].map(() => w[r() * w.length | 0]).join(' ')}</p></div>`; })}
      <div class="k" data-fit=".4,1" data-nowrap data-box>${p.text}</div></div>`; },
  ready: root => ({pg: [...root.querySelectorAll('.pg')]}),
  seek(root, t, p, {mem: {pg}}) { const k = Math.floor(t / .13) % pg.length; pg.forEach((e, i) => e.style.visibility = i === k ? 'visible' : 'hidden'); },
});
