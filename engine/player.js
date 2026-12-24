// Plays a compiled clip in the browser from its light proxy: the footage and its effects in WebGL (the same numbers as
// clipforge/edit/scene.py), graphics by Stage, the person cut-out above the back layer, sound effects on cue.
import {Stage} from './stage.js';

export const BASE = {zoom: 1, head_at: 0, look_x: 0, dim: 0, blur: 0, mix: 0, sat: 1, psat: 1, pdim: 0, x: 0, y: 0, scale: 1, radius: 0, grade: 0, vig: 0, k: 0};
const GRADES = {
  moody: [[.92, .95, .96], [-.02, .005, .03], .62, 1.12], bw: [[1, 1, 1], [0, 0, 0], 0, 1.25], warm: [[1.08, 1, .86], [.02, .01, 0], 1.05, 1.03],
  cool: [[.9, 1, 1.1], [0, 0, .01], 1, 1.03], pop: [[1, 1, 1], [0, 0, 0], 1.35, 1.12], red: [[1.05, .22, .22], [.05, 0, 0], .1, 1.15],
};
const at = (ks, t) => {
  if (t <= ks[0][0]) return ks[0][1];
  for (let i = 1; i < ks.length; i++) if (t < ks[i][0]) {
    const [a, v] = ks[i - 1], [b, u] = ks[i], k = (t - a) / Math.max(1e-6, b - a);
    return v + (u - v) * k * k * (3 - 2 * k);
  }
  return ks.at(-1)[1];
};
export function values(scenes, t) {
  const v = {...BASE}; let e = null;
  for (const s of scenes) {
    const l = t - s.at;
    if (l < 0 || l >= s.dur) continue;
    for (const k in s.keys || {}) v[k] = at(s.keys[k], l);
    e = {...e, ...Object.fromEntries(['special', 'color', 'tone', 'head'].filter(k => k in s).map(k => [k, s[k]])), t: l, dur: s.dur};
  }
  return [v, e];
}
const eq = ff => ['saturation', 'contrast', 'brightness'].map((k, i) => { const m = new RegExp(k + '=(-?[\\d.]+)').exec(ff || ''); return m ? +m[1] : [1, 1, 0][i]; });
const rgb = c => [1, 3, 5].map(i => parseInt((c || '#000000').slice(i, i + 2), 16) / 255);

const VS = `#version 300 es
in vec2 p; out vec2 uv; uniform float up; void main(){ uv = p*.5+.5; uv.y = 1.-uv.y; gl_Position = vec4(p.x,p.y*up,0,1); }`;   // uv 0,0 = top left everywhere, also in textures we draw to
const HEAD = `#version 300 es
precision highp float; in vec2 uv; out vec4 o;
float luma(vec3 c){ return dot(c, vec3(.299,.587,.114)); }
`;
const PANES = HEAD + `
uniform sampler2D vid; uniform vec4 crop, dst; uniform float stack; uniform float bright; uniform vec3 look;   // look: saturation, contrast, brightness
void main(){
  vec2 q = (uv*vec2(1080.,1920.) - dst.xy)/dst.zw;
  if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) discard;
  vec2 s = crop.xy + q*crop.zw;
  float e = .0015;
  vec3 c = texture(vid, vec2(s.x, stack>.5 ? min(s.y, 1.-e)*.5 : s.y)).rgb;
  float m = stack>.5 ? smoothstep(.06,.94, texture(vid, vec2(s.x, .5+max(s.y, e)*.5)).r) : 0.;
  c = mix(vec3(luma(c)), c, look.x); c = (c-.5)*look.y+.5+look.z;
  o = vec4(c + bright, bright!=0. ? 0. : m);
}`;
const BLUR = HEAD + `
uniform sampler2D tex; uniform vec2 dir; uniform float sigma, room;    // room 1: weigh by what is not the person
void main(){
  vec4 a = vec4(0.); float w = 0.; vec2 px = 1./vec2(textureSize(tex,0));
  for(int i=-14;i<=14;i++){ float x = float(i)*max(1., sigma/5.); float g = exp(-x*x/(2.*sigma*sigma));
    vec4 s = texture(tex, uv + dir*px*x); if(room>.5){ float f = clamp(1.02-s.a*1.02,.004,1.); s = vec4(s.rgb*f, f); } a += s*g; w += g; }
  o = a/w;
}`;
const FINAL = HEAD + `
uniform sampler2D pic, soft; uniform float zoom, head_at, look_x, dim, blur, mixk, sat, psat, pdim, scale, radius, gradek, vig, k, time, person; uniform vec2 head, move; uniform vec3 color, gain, lift; uniform vec2 gsc; uniform int special;
const vec2 R = vec2(1080.,1920.);
vec3 S(vec3 c, float s){ return mix(vec3(luma(c)), c, s); }
vec3 G(vec3 c){ c = S(c, gsc.x); return clamp(((c-.5)*gsc.y+.5)*gain+lift, 0., 1.); }
vec4 scene(vec2 px){
  vec2 q = px;
  if(zoom>1.002){ float z = min(zoom,2.); vec2 c = head + vec2(look_x*R.x, head_at*R.y)/z; vec2 o0 = clamp(c - R/z/2., vec2(0.), R-R/z); q = o0 + px/z; }
  vec4 s = texture(pic, q/R); vec3 c = mix(s.rgb, G(s.rgb), gradek); float m = s.a;
  vec3 r = S(c, sat), p = S(c, psat);
  if(blur>.5){ vec4 b = texture(soft, q/R); r = S(b.rgb/max(b.a,.004), sat); }
  r *= 1.-dim; r = mix(r, color, mixk); p *= 1.-pdim;
  vec3 x = (blur>.5||dim>.004||mixk>.004||abs(sat-psat)>.004) ? mix(r, p, m) : p;
  vec2 d = (px-R/2.)/vec2(R.x*.75, R.y*.7); x *= 1.-vig*clamp(dot(d,d),0.,1.);
  return vec4(x, m);
}
float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
vec4 moved(vec2 px){
  if(abs(scale-1.)<=.002 && length(move)<=.5) return scene(px);
  vec2 q = (px - move - (1.-scale)*R/2.)/scale;
  vec2 h = R*scale/2., c = R/2.+move, d = abs(px-c)-h+radius; float sd = length(max(d,0.))+min(max(d.x,d.y),0.)-radius;
  float a = clamp(.5-sd, 0., 1.);
  vec3 back = mixk>.5 ? color : textureLod(soft, px/R, 0.).rgb/max(textureLod(soft, px/R, 0.).a,.004)*.5;
  vec4 s = scene(clamp(q, vec2(0.), R-1.)); return vec4(mix(back, s.rgb, a), s.a*a);
}
void main(){
  vec2 px = uv*R; vec4 c = moved(px);
  if(special==1 && k<.999){ vec2 cell = floor(px/18.), f = px-cell*18.-9.; float l = luma(moved(cell*18.+9.).rgb); float on = clamp((k*1.7-hash(cell))*3.,0.,1.);
    float a = clamp(sqrt(l)*on*18.*.62-length(f)+.5,0.,1.); vec3 d = mix(vec3(.03), color, a); c.rgb = mix(d, c.rgb, max(0.,(k-.72)/.28)); }
  if(special==2){ float x = R.x*(k*1.3-.15) + 90. - 180.*px.y/R.y; if(px.x<x) c.rgb = G(c.rgb); c.rgb = mix(c.rgb, vec3(1.), clamp(3.5-abs(px.x-x),0.,1.)); }
  if(special==3 && k>.01){ for(int i=1;i<6;i++){ float s = (1.-.2*float(i)*k)+.2*fract(time*.8)*k*.5; if(s<=.1||s>=1.) continue; float an = radians(6.*float(i)*k*sin(time*1.2));
      vec2 d = px-R/2.; vec2 q = mat2(cos(an),sin(an),-sin(an),cos(an))*d/s; vec2 e = abs(q)-R/2.; float sd = max(e.x,e.y); if(sd<0.) c.rgb = sd>-7./s ? vec3(.92) : moved(q+R/2.).rgb; } }
  o = person>.5 ? vec4(c.rgb*c.a, c.a) : vec4(c.rgb, 1.);
}`;
const SPECIAL = {dots: 1, swipe: 2, tunnel: 3};

export class Picture {
  constructor(w = 540, h = 960) {
    this.c = new OffscreenCanvas(w, h); this.w = w; this.h = h;
    const gl = this.gl = this.c.getContext('webgl2', {premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: false});
    if (!gl) throw new Error('Trình duyệt không có WebGL 2');
    const prog = fs => {
      const p = gl.createProgram();
      for (const [type, src] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, fs]]) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s); }
      gl.bindAttribLocation(p, 0, 'p'); gl.linkProgram(p);
      const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = [gl.getUniformLocation(p, a.name), a.type]; }
      return {p, u};
    };
    this.panes = prog(PANES); this.blur = prog(BLUR); this.final = prog(FINAL);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const tex = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; };
    const fbo = (W, H) => { const t = tex(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return {t, f, W, H}; };
    this.newTex = tex; this.vid = this.live = tex(); this.kept = new Map(); this.main = fbo(w, h); this.s1 = fbo(270, 480); this.s2 = fbo(270, 480); this.has = false;
  }
  #run(pr, target, uni, textures) {
    const {gl} = this; uni.up = target ? -1 : 1; gl.useProgram(pr.p); gl.bindFramebuffer(gl.FRAMEBUFFER, target?.f || null); gl.viewport(0, 0, target?.W || this.w, target?.H || this.h);
    Object.entries(textures).forEach(([k, t], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); uni[k] = i; });
    for (const [k, v] of Object.entries(uni)) { const u = pr.u[k]; if (!u) continue; const [l, t] = u; t === gl.FLOAT_VEC4 ? gl.uniform4f(l, ...v) : t === gl.FLOAT_VEC3 ? gl.uniform3f(l, ...v) : t === gl.FLOAT_VEC2 ? gl.uniform2f(l, ...v) : t === gl.FLOAT ? gl.uniform1f(l, v) : gl.uniform1i(l, v); }
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  grab(video) {
    const {gl} = this, still = video instanceof HTMLImageElement;
    if (still ? !video.complete : video.readyState < 2) return;         // a <video>, or a still <img>
    gl.activeTexture(gl.TEXTURE0);
    if (still && this.kept.has(video)) { this.vid = this.kept.get(video); this.has = true; return; }      // a still is uploaded once
    if (still) this.kept.set(video, this.vid = this.newTex()); else this.vid = this.live;
    gl.bindTexture(gl.TEXTURE_2D, this.vid); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, video); this.has = true;
  }
  // stack: the proxy has the cut-out under the picture. ctx2 (person above the back layer) only when something is behind them.
  draw(pic, t, stack, ctx, ctx2) {
    if (!this.has) return;
    const {gl} = this, [W, H] = pic.size, L = eq(pic.look?.ff), [v, e] = values(pic.scenes, t);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.main.f); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.disable(gl.BLEND);
    const flip = [1, 1];
    for (const p of pic.panes) {
      const [x, y] = this.#key(p, t), crop = [x / W, y / H, p.size[0] / W, p.size[1] / H];
      if (p.blur) {
        this.#run(this.panes, this.s1, {crop, dst: [0, 0, 1080, 1920], stack: +stack, bright: 1e-5, look: L}, {vid: this.vid});
        const sg = p.blur / 5 * 1.5 * 6 / 4;
        this.#run(this.blur, this.s2, {dir: [1, 0], sigma: sg, room: 0}, {tex: this.s1.t}); this.#run(this.blur, this.s1, {dir: [0, 1], sigma: sg, room: 0}, {tex: this.s2.t});
        this.#run(this.panes, this.main, {crop: [0, 0, 1, 1], dst: p.dst, stack: 0, bright: -(p.dim || 0) / 3 || 1e-5, look: [1, 1, 0]}, {vid: this.s1.t});
      } else this.#run(this.panes, this.main, {crop, dst: p.dst, stack: +stack, bright: 0, look: L}, {vid: this.vid});
    }
    if (v.blur > .5 || Math.abs(v.scale - 1) > .002 || Math.abs(v.x) > .5 || Math.abs(v.y) > .5) {
      const sg = Math.max(v.blur, 12) / 4;
      this.#run(this.blur, this.s2, {dir: [1, 0], sigma: sg, room: 1}, {tex: this.main.t}); this.#run(this.blur, this.s1, {dir: [0, 1], sigma: sg, room: 0}, {tex: this.s2.t});
    }
    const g = GRADES[e?.tone] || GRADES.moody, base = {...v, mixk: v.mix, gradek: v.grade, move: [v.x, v.y], head: e?.head || [540, 690], color: rgb(e?.color || (e?.special === 'dots' ? '#FF8A3D' : '')), gain: g[0], lift: g[1], gsc: [g[2], g[3]], special: SPECIAL[e?.special] || 0, time: e?.t || 0};
    this.#run(this.final, null, {...base, person: 0}, {pic: this.main.t, soft: this.s1.t}); ctx.drawImage(this.c, 0, 0, ctx.canvas.width, ctx.canvas.height);
    if (ctx2) { ctx2.clearRect(0, 0, ctx2.canvas.width, ctx2.canvas.height); gl.clearColor(0, 0, 0, 0); this.#run(this.final, null, {...base, person: 1}, {pic: this.main.t, soft: this.s1.t}); ctx2.drawImage(this.c, 0, 0, ctx2.canvas.width, ctx2.canvas.height); }
  }
  #key(p, t) {
    let i = 0; while (i + 1 < p.keys.length && p.keys[i + 1][0] <= t + 1e-3) i++;
    const a = p.keys[i], b = p.keys[i + 1];
    if (!p.ease || !b) return [a[1], a[2]];
    const f = Math.min(1, Math.max(0, (t - a[0]) / Math.max(1e-3, b[0] - a[0])));
    return [a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2])];
  }
}

const stills = {};
// <div> of 1080 x 1920 scaled to its parent, with clock and sound. Events: time, play, pause, ready.
export class Player extends EventTarget {
  constructor(host, {pic, size = 540} = {}) {             // pic: a Picture shared by many small demos
    super();
    this.host = host; host.classList.add('cf-player');
    host.innerHTML = '<div class="cf-in" style="position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0"></div>';
    this.in = host.firstChild;
    const layer = tag => { const e = document.createElement(tag); e.style.cssText = 'position:absolute;inset:0;width:1080px;height:1920px;isolation:isolate'; this.in.append(e); return e; };
    const canvas = () => { const c = layer('canvas'); c.width = size; c.height = size * 16 / 9; return c.getContext('2d'); };
    this.under = canvas(); this.back = new Stage(layer('div').appendChild(document.createElement('div'))); this.over = canvas(); this.front = new Stage(layer('div').appendChild(document.createElement('div')));
    this.pic = pic || new Picture(); this.shared = !!pic;
    this.v = pic ? [new Image(), new Image()] : [0, 1].map(() => { const v = document.createElement('video'); v.playsInline = true; v.preload = 'auto'; v.crossOrigin = 'anonymous'; v.addEventListener('seeked', () => { if (!this.playing) this.paint(); }); return v; });
    this.i = 0; this.t = 0; this.playing = false; this.cues = new Map();
    this.ro = new ResizeObserver(() => this.fit()); this.ro.observe(host); this.fit();
  }
  fit() { const k = Math.min(this.host.clientWidth / 1080, this.host.clientHeight / 1920) || .1; this.k = k; this.in.style.transform = `translate(${(this.host.clientWidth - 1080 * k) / 2}px,${(this.host.clientHeight - 1920 * k) / 2}px) scale(${k})`; }
  async load(comp, {src, stack, sfx, vo} = {}) {
    this.comp = comp; this.stack = stack;
    this.segs = []; let t = 0; for (const [a, b] of comp.picture.segs) { this.segs.push([a, b, t]); t += b - a; }
    this.dur = comp.dur; this.t = Math.min(this.t, this.dur - .04);
    if (src && src !== this.src) { this.src = src; this.v.forEach(v => { v.src = src; }); await new Promise(r => { const v = this.v[this.i], ok = () => r(); v.addEventListener('loadeddata', ok, {once: true}); v.addEventListener('error', ok, {once: true}); }); }
    await Promise.all([this.back.load({...comp, items: comp.back || []}), this.front.load(comp)]);
    if (sfx) this.sfx = sfx;
    if (vo && this.vo?.dataset?.src !== vo) { this.vo = new Audio(vo); this.vo.dataset.src = vo; } else if (!vo) this.vo = null;
    this.seek(this.t);
    this.dispatchEvent(new Event('ready'));
  }
  // Demos: one picture instead of footage, no sound.
  async still(comp) {
    this.comp = comp; this.stack = comp.stack; this.dur = comp.dur; this.segs = [[0, comp.dur, 0]];
    const im = await (stills[comp.still] ||= new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => r(i); i.src = comp.still; }));
    this.v = [im, im];
    await Promise.all([this.back.load({...comp, items: comp.back || []}), this.front.load(comp)]);
    this.show(comp.poster);
  }
  show(t) { this.t = Math.min(t, this.dur - .02); this.paint(); }
  run() { if (this.raf || !this.comp) return; const t0 = performance.now(); let last = 0; const f = n => { if (!this.host.isConnected) { this.raf = 0; return; } this.raf = requestAnimationFrame(f); if (n - last < 32) return; last = n; this.show(((n - t0) / 1000) % this.dur); }; this.raf = requestAnimationFrame(f); }
  halt() { cancelAnimationFrame(this.raf); this.raf = 0; if (this.comp) this.show(this.comp.poster); }
  seg(t) { let i = this.segs.length - 1; while (i > 0 && this.segs[i][2] > t + 1e-4) i--; return i; }
  source(t) { const [a, b, s] = this.segs[this.seg(t)]; return Math.min(b - .01, a + t - s); }
  seek(t) {
    this.t = Math.max(0, Math.min(this.dur - .02, t));
    const v = this.v[this.i], s = this.source(this.t);
    if (Math.abs(v.currentTime - s) > .008) v.currentTime = s;
    this.now = this.seg(this.t); this.#ahead();
    if (this.playing) this.#sound();
    this.paint(); this.dispatchEvent(new Event('time'));
  }
  #ahead() { const n = this.segs[this.now + 1], o = this.v[1 - this.i]; if (n && Math.abs(o.currentTime - n[0]) > .02) o.currentTime = n[0]; }
  paint() {
    if (!this.comp) return;
    const p = this.comp.picture, fz = p.scenes.find(s => s.special === 'freeze' && s.at <= this.t && this.t < s.at + s.dur);
    if (!fz) this.pic.grab(this.v[this.i]);
    const behind = this.stack && (this.comp.back || []).some(b => b.at <= this.t && this.t < b.at + b.dur);
    if (!behind && this.wasBehind) this.over.clearRect(0, 0, this.over.canvas.width, this.over.canvas.height);
    this.wasBehind = behind;
    this.pic.draw(p, this.t, this.stack, this.under, behind ? this.over : null);
    this.back.seek(this.t); this.front.seek(this.t);
  }
  async play() {
    if (this.playing || !this.comp) return;
    if (this.t > this.dur - .1) this.seek(0);
    this.playing = true; this.ac ||= new AudioContext(); this.ac.resume();
    await this.v[this.i].play().catch(() => {});
    this.#sound(); this.dispatchEvent(new Event('play')); this.#loop();
  }
  pause() { this.playing = false; this.v.forEach(v => v.pause()); this.vo?.pause(); this.live?.forEach(n => { try { n.stop(); } catch {} }); this.live = []; this.dispatchEvent(new Event('pause')); }
  toggle() { this.playing ? this.pause() : this.play(); }
  async #sound() {
    this.live?.forEach(n => { try { n.stop(); } catch {} }); this.live = [];
    const token = this.token = {}, s = this.comp.sound;
    if (this.vo && s.vo) { const at = s.vo.at || .5; if (this.t >= at) { this.vo.currentTime = this.t - at; this.vo.play().catch(() => {}); } }
    for (const c of s.cues) {
      if (!this.sfx) break;
      let b = this.cues.get(c.name);
      if (!b) { b = await fetch(this.sfx + c.name).then(r => r.arrayBuffer()).then(x => this.ac.decodeAudioData(x)).catch(() => null); this.cues.set(c.name, b); }
      if (token !== this.token || !this.playing) return;
      const wait = c.t - this.t;
      if (!b || wait < -.03) continue;
      const n = this.ac.createBufferSource(), g = this.ac.createGain(); n.buffer = b; g.gain.value = 10 ** ((s.gain + (c.gain || 0)) / 20); n.connect(g).connect(this.ac.destination); n.start(this.ac.currentTime + Math.max(0, wait)); this.live.push(n);
    }
  }
  #loop = () => {
    if (!this.playing) return;
    const v = this.v[this.i], [a, b, s] = this.segs[this.now];
    this.t = s + Math.max(0, Math.min(b - a, v.currentTime - a));
    if (v.currentTime >= b - .012 || v.ended) {
      if (this.now + 1 < this.segs.length) { this.now++; const o = this.v[1 - this.i]; o.play().catch(() => {}); v.pause(); this.i = 1 - this.i; this.t = this.segs[this.now][2]; setTimeout(() => this.#ahead(), 60); }
      else { this.t = this.dur - .02; this.paint(); this.pause(); if (this.loop) { this.seek(0); this.play(); } this.dispatchEvent(new Event('time')); return; }
    }
    if (this.vo) { const at = this.comp.sound.vo.at || .5; if (this.vo.paused && this.t >= at && this.t < at + (this.vo.duration || 0) - .1) this.vo.play().catch(() => {}); this.v.forEach(x => { x.volume = this.vo.paused ? 1 : .22; }); } else this.v.forEach(x => { x.volume = 1; });
    this.paint(); this.dispatchEvent(new Event('time'));
    requestAnimationFrame(this.#loop);
  };
  destroy() { cancelAnimationFrame(this.raf); this.ro.disconnect(); if (!this.shared) { this.pause(); this.v.forEach(v => { v.removeAttribute('src'); v.load(); }); this.pic.gl.getExtension('WEBGL_lose_context')?.loseContext(); } this.front.destroy(); this.back.destroy(); this.host.innerHTML = ''; }
}
