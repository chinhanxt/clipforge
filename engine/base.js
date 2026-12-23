// Styles every block starts with: reset, type roles, surfaces and a small motion vocabulary.
// A style pack only sets tokens (see styles/*/style.json); blocks read them with var(--...).
// Token defaults; a style overrides any of them.
export const TOKENS = {
  accent: '#B8F60D', 'accent-ink': '#0B0F1E', accent2: '#6574FF', ink: '#fff', paper: '#fff', 'paper-ink': '#10131f', line: '#10131f',
  display: 'Anton', dw: '400', dx: '100%', case: 'none', track: '0', dlh: '1.04', slant: 'normal', text: "'Be Vietnam Pro'", tw: '800', serif: 'Playfair',
  radius: '28px', skew: '0deg', stroke: '0px', shadow: '0 18px 50px #0007', glow: '0 4px 18px #000a',
  out: 'cubic-bezier(.16,1,.3,1)', in: 'cubic-bezier(.6,0,.9,.3)', back: 'cubic-bezier(.3,1.5,.55,1)', io: 'cubic-bezier(.7,0,.2,1)',
};
export const BASE_CSS = `
:host{
  display:block;contain:layout style;pointer-events:none;color:var(--ink);font:var(--tw) 40px/1.15 var(--text);
  text-rendering:geometricPrecision;-webkit-font-smoothing:antialiased}
*{box-sizing:border-box;margin:0;padding:0}
i,em{font-style:inherit}
.dis{font-family:var(--display);font-weight:var(--dw);font-stretch:var(--dx);font-style:var(--slant);text-transform:var(--case);letter-spacing:var(--track);line-height:var(--dlh)}
.fill{position:absolute;inset:0}
.col{display:flex;flex-direction:column}.row{display:flex;align-items:center}.mid{align-items:center;justify-content:center;text-align:center}
.w{display:inline-block;white-space:nowrap}.w>i{display:inline-block}.c{display:inline-block}
.ic{width:1em;height:1em;display:inline-block;vertical-align:-.12em;flex:none}
.num{font-variant-numeric:tabular-nums}
.bal{text-wrap:balance}
[data-nowrap]{white-space:nowrap}
/* the strip above the speaker's head: words standing in it are covered only by the very top of the head */
:host{--sky:max(230px,calc(var(--ht,500px) + var(--hw,300px)*.28 - 100px))}
.sky{position:absolute;left:24px;right:24px;top:100px;height:var(--sky);display:flex;justify-content:center;align-items:flex-end}
/* surface of every info graphic: colours, corner, tilt, border and entrance all come from the style's tokens */
.card{background:var(--paper);color:var(--paper-ink);border-radius:var(--radius);border:var(--stroke) solid var(--line);box-shadow:var(--shadow);transform:skewX(var(--skew));
  animation:var(--enter,grow) .5s var(--out) backwards,bye .28s calc(var(--d) - .28s) var(--in) forwards}
.ctr{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
/* exit shared by every block that wraps its content in .bye: last 0.28 s of its life */
.bye{animation:bye .28s calc(var(--d) - .28s) var(--in) forwards}
@keyframes bye{to{opacity:0;transform:translateY(-22px)}}
@keyframes fade{from{opacity:0}}
@keyframes rise{from{opacity:0;transform:translateY(70px)}}
@keyframes drop{from{opacity:0;transform:translateY(-70px)}}
@keyframes left{from{opacity:0;transform:translateX(-120px)}}
@keyframes right{from{opacity:0;transform:translateX(120px)}}
@keyframes punch{0%{opacity:0;transform:scale(1.55)}55%{opacity:1;transform:scale(.965)}100%{transform:none}}
@keyframes grow{from{opacity:0;transform:scale(.82)}}
@keyframes paper{0%{opacity:0;transform:rotate(8deg) translateY(-120px)}20%{opacity:1;transform:rotate(6deg) translateY(-80px)}40%{transform:rotate(4deg) translateY(-44px)}60%{transform:rotate(2deg) translateY(-18px)}80%{transform:rotate(.6deg) translateY(-4px)}}
@keyframes open{from{clip-path:inset(49% -4% 49% -4%)}to{clip-path:inset(-12% -4% -12% -4%)}}
@keyframes mask{from{transform:translateY(112%)}}
@keyframes blur{from{opacity:0;filter:blur(14px);transform:translateY(12px)}}
@keyframes wipe{from{clip-path:inset(-20% 100% -20% -5%)}to{clip-path:inset(-20% -5% -20% -5%)}}
@keyframes wipeup{from{clip-path:inset(100% -5% -5% -5%)}to{clip-path:inset(-5% -5% -5% -5%)}}
@keyframes growx{from{transform:scaleX(0)}}
@keyframes growy{from{transform:scaleY(0)}}
@keyframes mark{from{background-size:0 100%}}
@keyframes draw{from{stroke-dashoffset:var(--len,1)}to{stroke-dashoffset:0}}
@keyframes blink{50%{opacity:0}}
`;
