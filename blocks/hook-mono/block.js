export default ({html, css, lines, esc, raw}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
    .o{position:relative;max-width:100%;padding:calc(30px*var(--fit)) calc(46px*var(--fit)) calc(38px*var(--fit));background:var(--panel,#04100cf0);color:#e9fff4;box-shadow:0 24px 70px #000b,0 0 0 2px color-mix(in srgb,var(--accent) 38%,transparent) inset;animation:open .32s var(--io) backwards,bye .22s calc(var(--d) - .22s) steps(4) forwards}
    .q{position:absolute;width:calc(54px*var(--fit));height:calc(54px*var(--fit));border:solid var(--accent);border-width:7px 0 0 7px;animation:lock .5s .1s var(--out) backwards}
    .q:nth-child(1){left:-14px;top:-14px;--x:-60px;--y:-60px}.q:nth-child(2){right:-14px;top:-14px;rotate:90deg;--x:-60px;--y:-60px}.q:nth-child(3){right:-14px;bottom:-14px;rotate:180deg;--x:-60px;--y:-60px}.q:nth-child(4){left:-14px;bottom:-14px;rotate:270deg;--x:-60px;--y:-60px}
    .tag{display:flex;align-items:center;gap:.6em;margin-bottom:calc(16px*var(--fit));color:var(--accent);font-size:calc(34px*var(--fit));font-weight:700;letter-spacing:.06em;text-transform:uppercase}
    .tag::before{content:"";width:.62em;height:.62em;background:#ff4545;border-radius:50%;animation:blink 1s steps(1) infinite}
    .x{font-size:calc(82px*var(--fit));line-height:1.14;letter-spacing:-.04em}.m{white-space:nowrap}
    .c{animation:show .01s calc(.26s + var(--i)*.024s) steps(1) backwards}.e{background:var(--accent);color:#04100c;box-shadow:0 0 0 .06em var(--accent)}
    @keyframes show{from{opacity:0}}@keyframes open{from{clip-path:inset(49% -4% 49% -4%)}to{clip-path:inset(-10% -4% -10% -4%)}}@keyframes lock{from{opacity:0;transform:translate(var(--x),var(--y))}}
  `,
  html: p => { let i = 0; const ch = w => [...w.w].map(c => `<span class="c${w.em ? ' e' : ''}" style="--i:${i++}">${esc(c)}</span>`).join('');
    return html`<div class="b"><div class="o" data-fit=".45,1.1" data-box><i class="q"></i><i class="q"></i><i class="q"></i><i class="q"></i><div class="tag">${p.tag || 'Rec'}</div><div class="x dis">
      ${lines(p.text, 4, 17).map(l => html`<div class="m">${raw(l.map(ch).join(' '))}</div>`)}</div></div></div>`; },
});
