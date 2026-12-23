export default ({html, css}) => ({
  css: css`
    .o{display:flex;flex-direction:column;gap:calc(18px*var(--fit));width:100%;animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .m{max-width:78%;padding:calc(20px*var(--fit)) calc(34px*var(--fit)) calc(24px*var(--fit));border-radius:calc(44px*var(--fit));font-size:calc(50px*var(--fit));line-height:1.16;box-shadow:0 12px 30px #0006;background:var(--paper);color:var(--paper-ink);align-self:flex-start;border-bottom-left-radius:calc(10px*var(--fit));transform-origin:0 100%;animation:bub .42s calc(var(--i)*.55s) var(--back) backwards}
    .m.right{background:var(--accent);color:var(--accent-ink);align-self:flex-end;border-radius:calc(44px*var(--fit));border-bottom-right-radius:calc(10px*var(--fit));transform-origin:100% 100%}
    @keyframes bub{from{opacity:0;transform:scale(.3)}}
  `,
  html: p => html`<div class="ctr"><div class="o" data-fit=".45,1" data-box>${p.rows.map((r, i) => html`<div class="m ${r.me === 'right' ? 'right' : ''}" style="--i:${i}">${r.text}</div>`)}</div></div>`,
});
