export default ({html, css, chars}) => ({
  css: css`
    .z{color:var(--c,#fff)}
    .x{position:relative;font:400 min(calc(300px*var(--fit)),calc(var(--sky)*.9))/1.1 'Itim';padding:0 20px calc(40px*var(--fit));rotate:-4deg;-webkit-text-stroke:calc(7px*var(--fit)) var(--c);filter:url(#cr)}
    .c{animation:wipe .2s calc(var(--i)*.12s) linear backwards}
    .u{position:absolute;left:0;bottom:0;width:100%;height:calc(50px*var(--fit));overflow:visible}
    .u path{fill:none;stroke:var(--c);stroke-width:16;stroke-linecap:round;stroke-dasharray:1;--len:1;animation:draw .4s var(--a) var(--io) backwards}
  `,
  html: p => html`<div class="z sky bye" style="--c:${p.color || '#E5342A'}"><svg width="0" height="0" style="position:absolute"><filter id="cr" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="11" result="d"/><feComposite in="d" in2="n" operator="arithmetic" k1="1.6" k2=".35"/></filter></svg>
    <div class="x" data-fit=".25,1" data-nowrap data-box>${chars(p.text)}<svg class="u" viewBox="0 0 600 50" preserveAspectRatio="none"><path pathLength="1" style="--a:${p.text.length * .12 + .1}s" d="M8 30C150 8 330 40 592 14"/></svg></div></div>`,
});
