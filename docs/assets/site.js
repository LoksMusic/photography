/* ---------- Stretched type: measure the real ink, then pull it to the box ---------- */
const NS = "http://www.w3.org/2000/svg";
function stretch() {
  const ctx = document.createElement("canvas").getContext("2d");
  ctx.font = '800 200px "Kaisei Tokumin","Hiragino Mincho ProN",serif';
  document.querySelectorAll(".stretch").forEach(el => {
    const word = el.dataset.text.toUpperCase(), m = ctx.measureText(word);
    const svg = document.createElementNS(NS, "svg"), t = document.createElementNS(NS, "text");
    const l = m.actualBoundingBoxLeft, a = m.actualBoundingBoxAscent;
    svg.setAttribute("viewBox", `${-l} ${-a} ${l + m.actualBoundingBoxRight} ${a + m.actualBoundingBoxDescent}`);
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", el.dataset.text);
    t.textContent = word;
    svg.append(t);
    el.replaceChildren(svg);
  });
}
document.fonts.load('800 200px "Kaisei Tokumin"', "ABC").then(stretch, stretch);

/* ---------- Halftone: one WebGL context prints every band ---------- */
const FRAG = `precision highp float;
uniform sampler2D tex; uniform vec2 res, img, focus; uniform float cell, hero, R, lo, hi; uniform vec3 paper, dotc;
const vec3 INK=vec3(.078,.039,.043);
float spot(vec2 p,float a){ float c=cos(a),s=sin(a); p=mat2(c,-s,s,c)*p/cell*6.28318; return .5+.25*(cos(p.x)+cos(p.y)); }
float print(float tone,float s){ float w=.09; return smoothstep(-w,w,s-tone); }
void main(){
  vec2 p=vec2(gl_FragCoord.x,res.y-gl_FragCoord.y);
  float k=max(res.x/img.x,res.y/img.y);
  vec2 uv=(p+(img*k-res)*focus)/(img*k);
  float l=dot(texture2D(tex,uv).rgb,vec3(.3,.59,.11));
  float s=spot(p,.3), y=p.y/res.y;
  vec3 a=paper,b=dotc; float dark=0.;
  if(hero>.5){
    vec3 red=vec3(.941,.322,.169), cream=vec3(.945,.91,.839), cyan=vec3(.42,.89,.93);
    if(y<1./6.||y>5./6.){a=red;b=vec3(.72,.16,.1);}
    else if(y<2./6.||y>4./6.){a=cream;b=vec3(.93,.5,.24);}
    else {a=cyan;b=vec3(.1,.45,.62);}
    if(distance(p,res*.5)<R){a=vec3(.992,.902,.11);b=vec3(.86,.62,.05);}
    dark=(y>1./3.&&y<2./3.)||distance(p,res*.5)<R?1.:0.;
  }
  l=clamp((l-lo)/(hi-lo),0.,1.); float t=clamp(l*1.15-.02,0.,1.);
  vec3 c=mix(a,b,print(t,s));
  if(dark>.5) c=mix(c,INK,print(clamp(l*2.4+.05,0.,1.),s));
  gl_FragColor=vec4(c,1.);
}`;
const gc = document.createElement("canvas");
const gl = gc.getContext("webgl", { preserveDrawingBuffer: true });
let U;
if (gl) {
  const prog = gl.createProgram();
  [[gl.VERTEX_SHADER, "attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}"], [gl.FRAGMENT_SHADER, FRAG]].forEach(([t, src]) => {
    const s = gl.createShader(t);
    gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s));
    gl.attachShader(prog, s);
  });
  gl.linkProgram(prog); gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.bindAttribLocation(prog, 0, "p");
  gl.vertexAttribPointer(gl.getAttribLocation(prog, "p"), 2, gl.FLOAT, false, 0, 0);
  U = n => gl.getUniformLocation(prog, n);
}
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
function tone(cv) {
  const img = cv.source;
  if (!gl || !img || !img.naturalWidth) return;
  const d = Math.min(devicePixelRatio || 1, 2), box = cv.getBoundingClientRect();
  const w = Math.round(box.width * d), h = Math.round(box.height * d);
  if (!w || !h) return;
  gc.width = cv.width = w; gc.height = cv.height = h;
  gl.viewport(0, 0, w, h);
  if (!cv.tex) {
    cv.tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, cv.tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
    [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]
      .forEach(([k, v]) => gl.texParameteri(gl.TEXTURE_2D, k, v));
  }
  gl.bindTexture(gl.TEXTURE_2D, cv.tex);
  const o = cv.dataset, herd = cv.parentElement.querySelector(".herd");
  gl.uniform2f(U("res"), w, h);
  gl.uniform2f(U("img"), img.naturalWidth, img.naturalHeight);
  gl.uniform2f(U("focus"), +o.fx, +o.fy);
  gl.uniform1f(U("cell"), Math.max(6, Math.min(9, innerWidth / 170)) * d);
  gl.uniform1f(U("hero"), o.hero ? 1 : 0);
  gl.uniform1f(U("R"), herd ? herd.offsetWidth / 2 * d : 0);
  gl.uniform1f(U("lo"), +o.lo); gl.uniform1f(U("hi"), +o.hi);
  gl.uniform3fv(U("paper"), rgb(o.paper || "#ffffff"));
  gl.uniform3fv(U("dotc"), rgb(o.dot || "#000000"));
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  cv.getContext("2d").drawImage(gc, 0, 0);
}
function load(cv) {
  const img = new Image();
  img.onload = () => { cv.source = img; tone(cv); };
  img.src = cv.dataset.src;
}
const near = new IntersectionObserver(es => es.forEach(({ isIntersecting, target }) => {
  if (isIntersecting) { near.unobserve(target); load(target); }
}), { rootMargin: "600px" });
const tones = [...document.querySelectorAll(".tone")];
tones.forEach((c, i) => i ? near.observe(c) : load(c));
let wait;
addEventListener("resize", () => { clearTimeout(wait); wait = setTimeout(() => tones.forEach(tone), 120); });

/* ---------- The disc follows the pointer and shows the real photo ---------- */
if (matchMedia("(hover:hover)").matches) document.querySelectorAll(".band").forEach(b => {
  b.addEventListener("pointermove", e => {
    const r = b.getBoundingClientRect();
    b.style.setProperty("--x", ((e.clientX - r.left) / r.width * 100).toFixed(2) + "%");
  });
  b.addEventListener("pointerleave", () => b.style.removeProperty("--x"));
});

const here = document.querySelector(".top [aria-current]");
if (here) here.parentElement.scrollLeft = here.offsetLeft - here.parentElement.offsetLeft - 40;

/* ---------- Photo viewer ---------- */
const box = document.querySelector(".box");
if (box) {
  const figs = [...document.querySelectorAll("figure")], pic = box.querySelector("img"), cap = box.querySelector(".cap");
  let at = 0;
  const show = i => {
    at = (i + figs.length) % figs.length;
    const f = figs[at], im = f.querySelector("img");
    pic.src = f.querySelector(".shot").href;
    pic.alt = im.alt;
    const place = f.querySelector("figcaption span");
    cap.textContent = [f.querySelector("b").textContent, place && place.textContent].filter(Boolean).join(", ") + ` (${at + 1} of ${figs.length})`;
    new Image().src = figs[(at + 1) % figs.length].querySelector(".shot").href;
  };
  figs.forEach((f, i) => f.querySelector(".shot").addEventListener("click", e => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault(); show(i); box.showModal();
  }));
  box.addEventListener("click", e => {
    if (e.target.dataset.go) show(at + +e.target.dataset.go);
    else if ("close" in e.target.dataset || e.target === box) box.close();
  });
  box.addEventListener("keydown", e => {
    const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (d) { e.preventDefault(); show(at + d); }
  });
  box.addEventListener("close", () => figs[at].scrollIntoView({ block: "nearest" }));
  let x0 = null;
  pic.addEventListener("touchstart", e => { x0 = e.touches.length === 1 ? e.touches[0].clientX : null; }, { passive: true });
  pic.addEventListener("touchend", e => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 45) show(at + (dx < 0 ? 1 : -1));
  });
}
