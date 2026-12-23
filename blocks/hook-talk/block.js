export default ({html, css, tokens, esc, raw}) => ({
  css: css`
    .b{position:absolute;inset:0;display:flex;align-items:center;text-shadow:0 2px 4px #0007,0 6px 34px #000b}
    .x{max-width:100%;font-size:calc(108px*var(--fit));line-height:1.06;letter-spacing:-.03em;text-wrap:balance;animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
    .w>i{animation:blur .5s calc(var(--i)*.07s) var(--out) backwards}
    .e{position:relative;display:inline-block;font-family:var(--serif);font-style:italic;font-weight:600;font-stretch:100%;color:var(--accent);letter-spacing:-.02em;font-size:1.1em;line-height:.95}
    svg{position:absolute;left:-2%;bottom:-.2em;width:104%;height:.26em;overflow:visible}
    path{fill:none;stroke:var(--accent);stroke-width:7;stroke-linecap:round;stroke-dasharray:1;--len:1;animation:draw .6s calc(.25s + var(--n)*.07s) var(--io) backwards}
  `,
  html: p => {
    const ws = tokens(p.text), parts = [];
    ws.forEach((w, i) => { const last = parts.at(-1), s = `<span class="w" style="--i:${i}"><i>${esc(w.w)}</i></span>`; last && last.em === w.em ? last.h += ' ' + s : parts.push({em: w.em, h: s, n: i}); });
    return html`<div class="b"><div class="x dis" data-fit=".45,1.15" data-lines="4" data-text data-box>${raw(parts.map(x => x.em ? `<span class="e" style="--n:${x.n}">${x.h}<svg viewBox="0 0 300 20" preserveAspectRatio="none"><path pathLength="1" vector-effect="non-scaling-stroke" d="M3 13C60 5 120 4 170 8S260 14 297 6"/></svg></span>` : x.h).join(' '))}</div></div>`;
  },
});
