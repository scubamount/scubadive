/* The pictures of the site as prints: white, ink and Flame, with one pixel for each
   cell, shaded with ordered dots. tools/render_prints.py runs this file in Chromium
   and writes the PNG files in site/assets/prints. A cell is 0 where nothing is
   printed, 1 for ink, 2 for white, 3 for Flame, 4 for carbon and 5 for grey. */

const NONE = 0, INK = 1, WHITE = 2, FLAME = 3, CARBON = 4, GREY = 5;

/* The threshold of a cell, from an ordered 8 by 8 pattern. */
function bayer(x, y) {
  const a = (x ^ y) & 7, b = y & 7;
  let v = 0;
  for (let i = 0; i < 3; i += 1) v |= (((a >> i) & 1) << (5 - 2 * i)) | (((b >> i) & 1) << (4 - 2 * i));
  return (v + 0.5) / 64;
}

function print(w, h, cell) {
  const cells = new Uint8Array(w * h);
  for (let y = 0; y < h; y += 1) for (let x = 0; x < w; x += 1) cells[y * w + x] = cell(x, y);
  return { w, h, cells };
}

/* A margin of ink around a picture keeps it apart from the dots and letters behind it. */
function margin({ w, h, cells }, size, frame = w, tone = INK) {
  const wide = frame + 2 * size, frames = w / frame, tall = h + 2 * size;
  return print(wide * frames, tall, (x, y) => {
    const f = Math.floor(x / wide), at = (i, j) => (i < 0 || j < 0 || i >= frame || j >= h ? NONE : cells[j * w + f * frame + i]);
    const i = (x % wide) - size, j = y - size, own = at(i, j);
    if (own) return own;
    for (let b = -size; b <= size; b += 1) for (let a = -size; a <= size; a += 1) if (a * a + b * b <= size * size + 1 && at(i + a, j + b)) return tone;
    return NONE;
  });
}

/* The dive boat of the first screen, with its bow to the sun. In the drawing a
   number up to 1 is a tone, and the constants below 0 or above 1 are plain. In a
   narrow window its stern lies in front of the sun. There the mask of the diver
   prints ink, with white signs, because Flame does not show on Flame. */
function boat(onSun) {
  const W = 135, H = 34;
  const g = new Float32Array(W * H).fill(-1), put = (x, y, v) => { x = Math.round(x); y = Math.round(y); if (x >= 0 && x < W && y >= 0 && y < H) g[y * W + x] = v; };
  const rect = (x0, y0, x1, y1, v) => { for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) put(x, y, typeof v === 'function' ? v(x, y) : v); };
  const G = 33, WH = 2, IN = -2, FL = 3;
  // The wheelhouse: a raked front, one row of windows, a roof that reaches over
  for (let y = 15; y < 26; y++) for (let x = 56 - Math.round((y - 15) * .8); x <= 91; x++) put(x, y, y === 15 ? WH : .92 - .55 * (x - 48) / 44);
  for (let y = 17; y <= 20; y++) for (let x = 56 - Math.round((y - 16) * .8) + 1; x <= 88; x++) put(x, y, IN);
  for (const x of [62, 71, 80]) rect(x, 17, x, 20, WH);
  rect(57, 14, 95, 14, WH); rect(94, 15, 94, 24, WH);
  // Tanks in their rack on the after deck
  for (let i = 0; i < 5; i++) { const x = 97 + i * 4; rect(x, 21, x + 2, 25, (a) => a === x ? WH : a === x + 1 ? .5 : IN); put(x, 20, WH); put(x + 1, 20, WH); }
  // A diver at the stern. The mask is Flame.
  const mask = onSun ? IN : FL, sign = onSun ? WH : IN, skin = onSun ? WH : .55;
  rect(121, 19, 125, 19, WH); rect(120, 20, 126, 20, onSun ? WH : .7); rect(119, 21, 126, 24, skin); rect(120, 21, 128, 23, mask); put(120, 23, skin); put(128, 23, -1); put(122, 21, sign); put(123, 22, sign); put(122, 23, sign); put(126, 22, sign); put(127, 22, sign);
  // The hull: a raked bow on the left, a sheer line that rises to it, a square stern with a low platform. Lit from the left, where the sun is.
  const deck = x => 25 - Math.round(4 * Math.max(0, (50 - x) / 50) ** 1.7);
  const stem = y => 1 + (y - deck(1)) * 1.3 + Math.max(0, y - 29) * 1.2;
  for (let y = 20; y <= G; y++) for (let x = 0; x < 129; x++) { const d = deck(x); if (y < d || x < stem(y)) continue; const e = y - d; put(x, y, e === 0 ? WH : e === 1 ? IN : y <= 29 ? 1.02 - .5 * x / W : y === 30 ? WH : .5 - .3 * x / W); }
  rect(129, 30, 133, 31, WH);
  // Staffs and mast
  rect(5, 8, 5, 21, WH); rect(131, 8, 131, 30, WH); rect(75, 0, 75, 14, WH);
  return print(W, H, (x, y) => { const v = g[y * W + x]; return v === -1 ? NONE : v === FL ? FLAME : v === IN ? INK : v > bayer(x, y) ? WHITE : INK; });
}

/* The sun with its lines at rest: what the first screen shows before drip.js draws,
   and without it. Each line is two cells wide, in bands of five. */
function sun() {
  const n = 114, half = n / 2, roll = (a, b) => { const v = Math.sin(a * 41.3 + b * 289.1) * 43758.5453; return v - Math.floor(v); };
  return print(n, 150, (x, y) => {
    if ((x + 0.5 - half) ** 2 + (y + 0.5 - half) ** 2 < half ** 2) return FLAME;
    const id = Math.floor(x / 2), band = Math.floor(id / 5), low = half + Math.sqrt(Math.max(0, half ** 2 - (2 * id + 1 - half) ** 2));
    const wide = Math.abs(id - band * 5 - 2) <= Math.floor(roll(band, 13) * 3) && (band % 2 === 0 || roll(band, 7) < 0.2);
    return y > half && wide && y < Math.min(low + 24 + 16 * roll(id, 1) + 26 * roll(band, 2), 146 - 4 * roll(id, 5)) ? FLAME : NONE;
  });
}

/* The light of the film: four pictures of 427 by 240 cells, one below the other,
   for four shots that go deeper. The shafts come from the upper left as on the site.
   They break up on the way down into fewer and fuller blades, and the words on the left
   keep dark water. */
function light() {
  const w = 427, h = 240, sun = { x: -51, y: -120 }, smooth = v => Math.min(1, Math.max(0, v)) ** 2 * (3 - 2 * Math.min(1, Math.max(0, v)));
  const shafts = [[112, 2.3, 0.12], [127, 1.8, 0.12], [141, 2.5, 0.12], [156, 2, 0.12], [170, 2.2, 0.12], [115, 0.6, 0.26], [123, 1, 0.26], [132.8, 0.5, 0.26], [139.5, 0.8, 0.26], [148, 0.6, 0.26], [153.8, 0.9, 0.26], [161.2, 0.5, 0.26], [166.2, 0.7, 0.26], [173, 0.5, 0.26]];
  const deep = [{ long: 1e4, left: 1, tone: 1 }, { long: 110, left: 0.8, tone: 0.8 }, { long: 84, left: 0.42, full: 0.5 }, { long: 46, left: 0.2, full: 0.5 }];
  const roll = (a, b, c) => { const v = Math.sin(a * 41.3 + b * 289.1 + c * 17.7) * 43758.5453; return v - Math.floor(v); };
  return print(w, h * deep.length, (x, y) => {
    const shot = Math.floor(y / h), row = y % h, { long, left, tone, full } = deep[shot], angle = 180 - Math.atan2(x - sun.x, y - shot * h * 0.35 - sun.y) * 180 / Math.PI, far = Math.hypot(x - sun.x, row - sun.y);
    let sum = shot ? 0 : 0.08 * (1 - row / h);
    shafts.forEach(([at, half, ink], i) => {
      const side = (angle - at) / half, place = (side + 1) * (shot ? 2.5 : 0.5), strip = Math.floor(place), piece = far / long + roll(i, strip, 1), down = shot && (piece % 1) / 0.8;
      if (Math.abs(side) >= 1 || roll(i, strip, Math.floor(piece) + shot * 9) >= left || down >= 1) return;
      /* A deep blade has the shape of those on the site: a kite, widest at a third. */
      if (!full) sum += ink * tone;
      else if (ink > 0.2 && Math.abs((place % 1) * 2 - 1) < Math.min(down / 0.34, (1 - down) / 0.66)) sum += full;
    });
    const quiet = 1 - smooth(1 - Math.max(0, x - 150) / 26) * smooth(1 - Math.max(0, 74 - row, row - 172) / 26);
    return sum * quiet > bayer(x, y) ? WHITE : NONE;
  });
}

/* The rocks of the sea floor, from the drawings in tools/rocks. t, l, f and s are
   the top, the left face, the front and the shaded side of a stone, and each has
   its own density of dots. The nearer the layer, the denser. edge: how full the
   line around a stone is. margin: the ink around the layer. crew: behind the divers
   the layer is carbon, or its white dots run into their shoulders and hoses. */
const ROCKS = {
  "floor-near": { t: 0.5, l: 0.26, f: 0.13, s: 0.03, edge: 1, margin: 2 },
  "floor-mid": { t: 0.2, l: 0.11, f: 0.06, s: 0.02, edge: 0.4, margin: 0, crew: true },
  "floor-far": { t: 0.11, l: 0.06, f: 0.035, s: 0, edge: 0.25, margin: 0, crew: true },
};

const dim = picture => ({ ...picture, cells: picture.cells.map(cell => (cell === WHITE ? CARBON : cell)) });

async function raster(svg, css, w, h) {
  const image = new Image(), canvas = document.createElement("canvas"), x = canvas.getContext("2d", { willReadFrequently: true });
  image.src = "data:image/svg+xml," + encodeURIComponent(svg
    .replace(/<style>.*?<\/style>/s, `<style>path{stroke-linejoin:bevel;fill:none;stroke:none}${css}</style>`)
    .replace('width="1920" height="300"', `width="${w}" height="${h}"`));
  await image.decode();
  canvas.width = w;
  canvas.height = h;
  x.drawImage(image, 0, 0, w, h);
  return x.getImageData(0, 0, w, h).data;
}

async function rocks(name, svg) {
  const w = 640, h = 100, look = ROCKS[name], grey = v => `rgb(${[0, 0, 0].map(() => Math.round(v * 255)).join(" ")})`;
  const face = await raster(svg, `path{shape-rendering:crispEdges}${["t", "l", "f", "s"].map(k => `.${k}{fill:${grey(look[k])}}`).join("")}`, w, h);
  const seam = await raster(svg, ".t,.l,.f,.s{fill:#000;stroke:#fff;stroke-width:2.2}.c{stroke:#fff;stroke-width:1.6}", w, h);
  const line = await raster(svg, ".t,.l,.f,.s{fill:#000}.e{stroke:#fff;stroke-width:3.6}", w, h);
  const layer = print(w, h, (x, y) => {
    const k = (y * w + x) * 4, stone = face[k + 3] > 127;
    if (!stone && line[k + 3] <= 127) return NONE;
    if (line[k] > 128 && line[k + 3] > 100) return look.edge > bayer(x, y) ? WHITE : INK;
    if (seam[k] > 120 && seam[k + 3] > 127) return INK;
    return stone && face[k] / 255 > bayer(x, y) ? WHITE : INK;
  });
  if (!look.margin) return layer;
  /* The layer repeats, so its margin goes around the corner. */
  const at = (x, y) => (y < 0 || y >= h ? NONE : layer.cells[y * w + ((x + w) % w)]), m = look.margin;
  return print(w, h, (x, y) => {
    if (at(x, y)) return at(x, y);
    for (let b = -m; b <= m; b += 1) for (let a = -m; a <= m; a += 1) if (a * a + b * b <= m * m + 1 && at(x + a, y + b)) return INK;
    return NONE;
  });
}

/* The animals are solids from distance functions, one sample for each cell, lit
   from the upper left like the divers of the last screen. T runs from 0 to 1 over
   one beat, so the last picture of a strip leads back to the first. */
const COMMON = `#version 300 es
precision highp float; uniform vec2 R; uniform float T; out vec4 O;
const vec3 INK=vec3(.0314,.0431,.0510), FLAME=vec3(1.,.4706,.2235); const float PI=3.14159265;
float hash(vec2 p){ return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5453); }
float bayer(vec2 p){ ivec2 q=ivec2(p)&7; int x=q.x^q.y, y=q.y, v=((x&1)<<5)|((y&1)<<4)|(((x>>1)&1)<<3)|(((y>>1)&1)<<2)|(((x>>2)&1)<<1)|((y>>2)&1); return (float(v)+.5)/64.; }
mat2 rot(float a){ float c=cos(a),s=sin(a); return mat2(c,-s,s,c); }
float ell(vec3 p, vec3 r){ float a=length(p/r), b=length(p/(r*r)); return a*(a-1.)/b; }
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
float smax(float a,float b,float k){ return -smin(-a,-b,k); }
float cap(vec3 p, vec3 a, vec3 b, float r){ vec3 q=p-a,c=b-a; return length(q-c*clamp(dot(q,c)/dot(c,c),0.,1.))-r; }
// A round cone from a (radius ra) to b (radius rb), good enough for teeth, tails and blades
float cone(vec3 p, vec3 a, vec3 b, float ra, float rb){ vec3 q=p-a,c=b-a; float h=clamp(dot(q,c)/dot(c,c),0.,1.); return (length(q-c*h)-mix(ra,rb,h))*.9; }
// Distance to the borders of cells around fixed seeds, for scales and plates
float border(vec2 p, float size){ vec2 g=floor(p/size), f=p/size-g, m=vec2(9); for(int j=-1;j<=1;j++) for(int i=-1;i<=1;i++){ vec2 o=vec2(i,j), c=o+.5+.36*(vec2(hash(g+o),hash(g+o+7.))-.5)-f; float d=length(c); if(d<m.x){ m.y=m.x; m.x=d; } else if(d<m.y) m.y=d; } return (m.y-m.x)*size; }
`;
const MAIN = `
vec3 nor(vec3 p){ vec2 e=vec2(.004,0); return normalize(vec3(map(p+e.xyy).x-map(p-e.xyy).x,map(p+e.yxy).x-map(p-e.yxy).x,map(p+e.yyx).x-map(p-e.yyx).x)); }
void main(){
  vec2 c=floor(gl_FragCoord.xy), uv=(c+.5-CENTRE*R)/SCALE; float a=bayer(c);
  vec3 over=vec3(-1); if(front(c,uv,over)){ O=over.x<0.?vec4(0):vec4(over,1); return; }
  vec3 ro=vec3(uv,4.), rd=vec3(0,0,-1), p; float t=0.; vec2 h; bool hit=false;
  for(int i=0;i<140;i++){ p=ro+rd*t; h=map(p); if(h.x<.003){ hit=true; break; } t+=h.x*STEP; if(t>8.) break; }
  if(!hit){ O=vec4(0); return; }
  vec3 n=nor(p), L=normalize(vec3(-.45,.80,.62)), B=normalize(vec3(.95,.20,-.35));
  float dif=max(dot(n,L),0.), rim=pow(max(dot(n,B),0.),1.4), fr=pow(1.-max(n.z,0.),3.), sp=pow(max(dot(n,normalize(L+vec3(0,0,1))),0.),26.), ao=clamp(map(p+n*.12).x/.12,0.,1.)*.6+.4;
  O=vec4(skin(int(h.y+.5),p,n,dif,rim,fr,sp,ao,a),1.);
}`;
const INKED = `vec3 dots(float l, float a){ return smoothstep(.05,.90,clamp(l,0.,1.))>a?vec3(1):INK; }\n`;

const TURTLE = `
const vec2 CENTRE=vec2(.44,.46); const float SCALE=29., STEP=.7;
vec3 pose(vec3 p){ p.xy=rot(.12)*p.xy; p.yz=rot(.88)*p.yz; p.xz=rot(-.14)*p.xz; return p; }
float beat(float o){ return sin(2.*PI*(T+o)); }
// A front flipper is a long blade that is swept back and beats like a wing
float wing(vec3 p){ p.z=abs(p.z); p-=vec3(.64,-.12,.52); p.yz=rot(.46*beat(0.)*(.4+.6*clamp(p.z,0.,1.))+.06)*p.yz; p.xz=rot(-.50-.20*beat(.2))*p.xz; float z=clamp(p.z/1.30,0.,1.), w=mix(.17,.27,smoothstep(0.,.45,z))*(1.-.62*z*z); vec3 q=p-vec3(-.20*z*z,0,.60); return (length(vec3(q.x/w,q.y/.06,q.z/.80))-1.)*.055; }
float paddle(vec3 p){ p.z=abs(p.z); p-=vec3(-.84,-.10,.40); p.yz=rot(-.22*beat(.45))*p.yz; p.xz=rot(-2.45)*p.xz; return (length(vec3(p.x/.20,p.y/.06,(p.z-.30)/.42))-1.)*.055; }
// 1 shell, 2 rim, 3 skin, 4 flipper, 5 eye
vec2 map(vec3 w){
  vec3 p=pose(w); vec2 r; float tail=1.-.16*smoothstep(-.2,-1.1,p.x); vec3 q=vec3(p.x,p.y,p.z/tail);
  float shell=smax(ell(q-vec3(0,-.12,0),vec3(1.04,.58,.84)),-(p.y+.10),.05); r=vec2(shell,1.);
  float brim=ell(q-vec3(-.02,-.11,0),vec3(1.17,.11,.96)); if(brim<r.x) r=vec2(brim,2.);
  float hd=smin(ell(p-vec3(1.50,.10,0),vec3(.31,.22,.22)),cap(p,vec3(.90,-.08,0),vec3(1.32,.04,0),.15),.14); if(hd<r.x) r=vec2(hd,3.);
  float tl=cone(p,vec3(-1.05,-.12,0),vec3(-1.40,-.12,0),.08,.02); if(tl<r.x) r=vec2(tl,3.);
  float f=wing(p); if(f<r.x) r=vec2(f,4.); f=paddle(p); if(f<r.x) r=vec2(f,4.);
  vec3 e=p-vec3(1.58,.17,0); e.z=abs(e.z)-.175; float ey=length(e)-.065; if(ey<r.x) r=vec2(ey,5.);
  return r;
}
bool front(vec2 c, vec2 uv, out vec3 o){ return false; }
vec3 skin(int id, vec3 w, vec3 n, float dif, float rim, float fr, float sp, float ao, float a){
  vec3 p=pose(w); if(id==5) return INK;
  if(id==1){
    // Plates: five along the spine, four on each side. Each one is a little dome of its own.
    vec2 s=p.xz; float best=9., next=9.; vec2 k0=vec2(0); for(int i=0;i<13;i++){ vec2 k=i<5?vec2(-.80+.41*float(i),0.):vec2(-.60+.42*float(i<9?i-5:i-9),i<9?.52:-.52); vec2 g=(s-k)*vec2(1.,i<5?1.2:1.); float d=length(g); if(d<best){ next=best; best=d; k0=g; } else if(d<next) next=d; }
    float seam=next-best; if(seam<.085) return INK;
    float l=.02+.98*pow(dif,1.6)*ao+rim*.30+.20*dot(k0,vec2(-.8,-.6))/.25; return dots(l,a);
  }
  if(id==2){ float m=fract(atan(p.z,p.x)/(2.*PI)*20.); if(m<.20) return INK; return dots(.30+.70*dif+rim*.4,a); }
  if(id==4){ float s=border(p.xz+3.,.17); if(s<.030) return INK; return dots((.42+.80*dif)*ao+rim*.5,a); }
  float s=border(p.xz*vec2(1.,1.)+1.7,.15); if(s<.022&&p.x>1.3) return INK; return dots((.40+.80*dif)*ao+rim*.4,a);
}`;

const MANTA = `
const vec2 CENTRE=vec2(.61,.51); const float SCALE=31., STEP=.5;
vec3 pose(vec3 p){ p.xy=rot(.08)*p.xy; p.yz=rot(.68)*p.yz; p.xz=rot(-.22)*p.xz; return p; }
const vec2 V[13]=vec2[](vec2(1.00,0.),vec2(.99,.26),vec2(.80,.56),vec2(.46,1.00),vec2(.06,1.48),vec2(-.40,1.92),vec2(-.74,2.14),vec2(-.62,1.74),vec2(-.42,1.30),vec2(-.34,.92),vec2(-.44,.58),vec2(-.72,.28),vec2(-.94,0.));
float poly(vec2 p){ float d=dot(p-V[0],p-V[0]), s=1.; for(int i=0,j=12;i<13;j=i,i++){ vec2 e=V[j]-V[i],w=p-V[i],b=w-e*clamp(dot(w,e)/dot(e,e),0.,1.); d=min(d,dot(b,b)); bvec3 c=bvec3(p.y>=V[i].y,p.y<V[j].y,e.x*w.y>e.y*w.x); if(all(c)||all(not(c))) s=-s; } return s*sqrt(d); }
float lift(float z){ float k=z/2.1; return .74*k*k*sin(2.*PI*T-k*1.7)+.16*k; }
// 1 back, 2 horn, 3 tail, 4 eye
vec2 map(vec3 w){
  vec3 p=pose(w); float z=abs(p.z), y=p.y-lift(z); vec2 q=vec2(p.x,z);
  float d2=poly(q), th=.030+.21*smoothstep(0.,.75,-d2)*(1.-.35*z/2.1); vec2 e=vec2(d2,abs(y)-th); float wing=min(max(e.x,e.y),0.)+length(max(e,0.))-.014; vec2 r=vec2(wing,1.);
  float body=ell(p-vec3(.08,.04,0),vec3(.96,.29,.38)); r.x=smin(r.x,body,.22);
  vec3 h=vec3(p.x,p.y,z); float horn=cone(h,vec3(.90,-.02,.28),vec3(1.42,-.12,.20),.10,.045); if(horn<r.x) r=vec2(horn,2.);
  float tail=cone(p,vec3(-.88,.02,0),vec3(-2.75,.02+.12*sin(2.*PI*T+1.),0),.05,.016); if(tail<r.x) r=vec2(tail,3.);
  float ey=length(h-vec3(.88,.06,.37))-.06; if(ey<r.x) r=vec2(ey,4.);
  return r;
}
bool front(vec2 c, vec2 uv, out vec3 o){ return false; }
vec3 skin(int id, vec3 w, vec3 n, float dif, float rim, float fr, float sp, float ao, float a){
  vec3 p=pose(w); float z=abs(p.z), y=p.y-lift(z);
  if(id==4) return INK; if(id==3) return vec3(1); if(id==2) return dots(.55+.5*dif,a);
  // The belly is white, and so are the two patches on the shoulders. The back is dark, with light on its ridge.
  if(y<-.004) return dots(.86+.2*dif,a);
  float patchy=max(abs(p.x-(.50-.10*z))-.17+.13*smoothstep(.25,.85,z),abs(z-.56)-.28); if(patchy<0.) return vec3(1); if(patchy<.045) return INK;
  float edge=-poly(vec2(p.x,z)); if(edge<.050) return dots(.95,a);
  float l=.03+.40*pow(dif,2.)*ao+.30*sp+rim*.50+.20*smoothstep(.42,0.,z)*smoothstep(-.9,.2,p.x); return dots(l,a);
}`;

const JELLY = `
const float STEP=.6;
float beat(){ return .5+.5*sin(2.*PI*T); }
// Seen from a little above, so that the rim closes the bell
vec3 pose(vec3 p){ p.yz=rot(.16)*p.yz; return p; }
float wide(){ return .86+.13*beat(); }
float rim(float ang, float rad){ return -.12-.05*beat()+.055*cos(ang*10.)*smoothstep(.5,.9,rad); }
// 1 bell, 2 arms
vec2 map(vec3 w){
  vec3 p=pose(w); float ang=atan(p.z,p.x), rad=length(p.xz);
  float d=smax(ell(p-vec3(0,-.12,0),vec3(wide(),1.-.15*beat(),wide())),rim(ang,rad)-p.y,.04); vec2 r=vec2(d*.8,1.);
  for(int i=0;i<ARMS;i++){ float s=float(i)*2.*PI/float(ARMS)+.7; vec3 q=p-vec3(cos(s)*.20,-.12,sin(s)*.20); float down=smoothstep(0.,-1.,q.y); q.x+=.13*sin(q.y*4.2+2.*PI*T+s)*down; q.z+=.08*cos(q.y*5.+2.*PI*T+s*2.); float arm=cone(q,vec3(0,.1,0),vec3(cos(s)*.06,-1.45-.35*float(i&1),0),.115,.02); if(arm<r.x) r=vec2(arm,2.); }
  return r;
}
// Tentacles: lines from the rim, one cell wide, that sway by whole cells and end in a few dashes
bool front(vec2 c, vec2 uv, out vec3 o){
  o=vec3(1); for(int i=0;i<LINES;i++){ float f=float(i), at=cos(PI*(f+.5)/float(LINES))*.95; if(abs(at)<.3) continue;
    float top=R.y*CENTRE.y-SCALE*(.14+.05*beat()+.144*sqrt(1.-at*at)), down=top-c.y, len=R.y*(.30+.32*hash(vec2(f,3.))); if(down<0.||down>len) continue;
    if(c.x==floor(R.x*.5+SCALE*wide()*at+SWAY*sin(down*.15+f*1.9-2.*PI*T)*smoothstep(0.,26.,down))&&(down<len*.75||fract(down*.2)>.45)) return true; }
  return false;
}
vec3 skin(int id, vec3 w, vec3 n, float dif, float back, float fr, float sp, float ao, float a){
  vec3 p=pose(w); float ang=atan(p.z,p.x), rad=length(p.xz), rib=abs(fract(ang/(2.*PI)*RIBS+.5)-.5), low=p.y-rim(ang,rad);
  if(id==2) return dots(.34+.5*dif+fr*.5,a);
  if(low<.12) return vec3(1); if(low<.175||rib<.10&&rad>.16) return INK;
  return dots(.36+.75*pow(dif,1.3)+back*.35+fr*.6+sp*.6,a);
}`;

// A small jellyfish has fewer ribs, arms and tentacles, or they close up.
const jelly = (size, ribs, arms, lines) => `const vec2 CENTRE=vec2(.5,.74); const float SCALE=${(15.5 * size).toFixed(2)}, RIBS=${ribs}., SWAY=${(1 + 1.5 * size).toFixed(2)}; const int ARMS=${arms}, LINES=${lines};` + JELLY;

const ANGLER = `
const vec2 CENTRE=vec2(.49,.44); const float SCALE=29., STEP=.6;
vec3 pose(vec3 p){ p.xy=rot(-.05)*p.xy; p.xz=rot(.34)*p.xz; return p; }
float wag(){ return sin(2.*PI*T*3.); }
vec3 tip(){ return vec3(1.40+.06*sin(2.*PI*T),1.02+.05*cos(2.*PI*T),.05); }
float rod(vec3 p){ vec3 a=vec3(.22,.80,0), b=vec3(.62,1.66,0), c=tip(), q=a; float d=1e3; for(int i=1;i<=9;i++){ float t=float(i)/9.; vec3 n=mix(mix(a,b,t),mix(b,c,t),t); d=min(d,cap(p,q,n,.030)); q=n; } return d; }
float gape(vec3 p){ vec3 m=p-vec3(1.16,-.12,0); m.xy=rot(-.10)*m.xy; return ell(m,vec3(.86,.36,.80)); }
// 1 body, 2 fin, 3 tooth, 4 mouth, 5 eye, 6 lure, 7 rod
vec2 map(vec3 w){
  vec3 p=pose(w); vec2 r;
  float body=smin(ell(p-vec3(-.04,.04,0),vec3(1.00,.86,.62)),ell(p-vec3(.36,.10,0),vec3(.66,.72,.62)),.25); body=smin(body,cap(p,vec3(-.70,.02,0),vec3(-1.12,.05,0),.15),.30);
  vec3 j=p-vec3(.60,-.52,0); j.xy=rot(-.36)*j.xy; body=smin(body,ell(j,vec3(.78,.30,.56)),.14);
  float hole=gape(p), open=smax(body,-hole,.03); r=vec2(open,hole<.05&&body<-.03?4.:1.);
  // One row of teeth in each jaw, the longest at the back, with water between them
  float th=1e3;
  for(int i=0;i<4;i++){ float f=float(i), x=.48+f*.185, z=.555-.035*f-.02*f*f; th=min(th,cone(p,vec3(x,.27-.015*f,z),vec3(x+.05,-.11+.055*f,z-.02),.070,.010)); x+=.09; th=min(th,cone(p,vec3(x,-.50+.022*f,z),vec3(x+.02,-.14-.013*f,z-.03),.070,.010)); } if(th<r.x) r=vec2(th,3.);
  // Fins: spines with skin between them
  vec3 t=p-vec3(-1.10,.05,0); t.xz=rot(.6*wag())*t.xz; float fin=ell(t-vec3(-.34,0,0),vec3(.42,.54,.035));
  vec3 d=p-vec3(-.40,.82,0); d.xy=rot(.34)*d.xy; fin=min(fin,ell(d,vec3(.42,.32,.035))); d=p-vec3(-.40,-.80,0); d.xy=rot(-.45)*d.xy; fin=min(fin,ell(d,vec3(.32,.26,.035)));
  d=p-vec3(-.22,-.10,.60); d.xz=rot(-.35-.2*sin(2.*PI*T*2.))*d.xz; fin=min(fin,ell(d-vec3(-.17,-.03,0),vec3(.32,.20,.035))); if(fin<r.x) r=vec2(fin,2.);
  float ey=length(p-vec3(.40,.50,.46))-.155; if(ey<r.x) r=vec2(ey,5.);
  float s=rod(p); if(s<r.x) r=vec2(s,7.); s=length(p-tip())-.12; if(s<r.x) r=vec2(s,6.);
  return r;
}
bool front(vec2 c, vec2 uv, out vec3 o){ return false; }
vec3 skin(int id, vec3 w, vec3 n, float dif, float rim, float fr, float sp, float ao, float a){
  vec3 p=pose(w); if(id==6) return FLAME; if(id==7) return vec3(1); if(id==4) return INK;
  // The lure lights the face in Flame
  float glow=.62+.38*sin(2.*PI*T); vec3 v=vec3(tip().xy,.55)-p; float near=length(v); vec3 nn=n; nn.xz=rot(.34)*nn.xz; float warm=max(dot(nn,v/near),0.)*glow*1.7/(1.+near*near*1.7);
  if(id==3) return vec3(1);
  // A round eye that looks at the lure
  float eye=length(p.xy-vec2(.40,.50)); if(id==5||eye<.225&&p.z>.2) return length(p.xy-vec2(.445,.515))<.072?INK:eye<.150?vec3(1):INK;
  if(id==2){ float ribs=p.x<-1.0?abs(fract(atan(p.y-.05,-p.x-.95)*3.2)-.5):abs(fract((p.x+p.y*.25)*6.)-.5); return ribs<.16?vec3(1):dots(.06+.3*dif,a); }
  if(gape(p)<.050) return vec3(1);
  if(warm>a) return FLAME;
  // A little light from below closes the belly and the jaw
  float under=pow(max(dot(n,normalize(vec3(.10,-.95,.12))),0.),4.5);
  return dots(.05+.55*pow(dif,1.3)*ao+rim*.8+.3*sp+.70*under+.35*fr,a);
}`;

// One fish for three kinds. HIGH: how deep the body is, TAIL and FIN: the size of its fins, KIND: 1 reef fish, 2 tang, 4 clownfish. The first two have an eye of a few cells that never moves: EYE is its lower left cell.
const FISH = `
const float STEP=.6;
vec3 pose(vec3 p){ p.xz=rot(.22)*p.xz; return p; }
float wag(){ return sin(2.*PI*T); }
// 1 body, 2 tail, 3 fin, 5 eye
vec2 map(vec3 w){
  vec3 p=pose(w); p.z+=.10*wag()*smoothstep(.2,-1.,p.x)*smoothstep(.2,-1.,p.x);
  float body=smin(ell(p-vec3(.06,0,0),vec3(.86,HIGH,.20+HIGH*.22)),cap(p,vec3(-.62,0,0),vec3(-.86,0,0),.06+HIGH*.10),.16); vec2 r=vec2(body,1.);
  vec3 t=p-vec3(-.88,0,0); t.xz=rot(.45*wag())*t.xz; t.y=abs(t.y); vec2 q=t.xy; q=rot(-.62)*q; float tail=ell(vec3(q.x+TAIL*.50,q.y,t.z),vec3(TAIL*.62,TAIL*.26,.05)); if(tail<r.x) r=vec2(tail,2.);
  float fin=ell(p-vec3(-.02,HIGH*.86,0),vec3(.48*FIN,.26*FIN,.05)); fin=min(fin,ell(p-vec3(-.12,-HIGH*.86,0),vec3(.32*FIN,.22*FIN,.05))); if(fin<r.x) r=vec2(fin,3.);
#if KIND==4
  float ey=length(p.xy-vec2(.60,HIGH*.22)); if(ey<.125&&r.y<1.5) r.y=ey<.075?5.:6.;
#endif
  return r;
}
bool front(vec2 c, vec2 uv, out vec3 o){
  o=INK; vec2 e=c-EYE; return KIND!=4&&e.x>=0.&&e.y>=0.&&e.x<3.&&e.y<3.&&!(e.x<1.&&e.y>1.);
}
vec3 skin(int id, vec3 w, vec3 n, float dif, float rim, float fr, float sp, float ao, float a){
  vec3 p=pose(w); float up=p.y/HIGH; if(id==5) return INK; if(id==6) return vec3(1);
#if KIND==1
  // White, with two ink bands. The fins are spines.
  if(id==2) return vec3(1); if(id==3) return abs(fract(p.x*7.)-.5)<.24?INK:vec3(1);
  return min(abs(p.x-.28+.04*up*up),abs(p.x+.24+.05*up*up))<.11?INK:vec3(1);
#elif KIND==2
  // White, with an ink field on its side and an oval window in it
  if(id==2) return vec3(1); if(id==3) return abs(fract(p.x*8.)-.5)<.25?INK:vec3(1); if(1.-max(n.z,0.)>.70) return vec3(1);
  if(length((p.xy-vec2(-.08,.02))/vec2(.30,.12))<1.) return dots(.85,a); if(length((p.xy-vec2(-.16,.08))/vec2(.58,.25))<1.) return INK; return dots(p.y<-.18?.5:1.,a);
#else
  // Flame, with three white bands and an ink line on each side of them
  float b=min(min(abs(p.x-.34+.10*up*up),abs(p.x+.12-.05*up)),abs(p.x+.62)), h=p.x<-.4?.05:.105; if(b<h) return vec3(1); if(b<h+.045&&id!=2) return INK;
  if(id>1) return abs(fract(p.x*6.+p.y*1.5)-.5)<.14?INK:FLAME; return max(.30,dif*1.35+rim*.6+.14)+.8*fr>a?FLAME:INK;
#endif
}`;
const fish = (w, kind, high, tail, fin, eye = [0, 0]) => `#define KIND ${kind}\nconst vec2 CENTRE=vec2(.59,.5), EYE=vec2(${eye}); const float SCALE=${(w / 2.35).toFixed(2)}, HIGH=${high.toFixed(3)}, TAIL=${tail.toFixed(2)}, FIN=${fin.toFixed(2)};` + FISH;

/* w and h: cells of one picture. frames: pictures in one beat. */
const ANIMALS = {
  clown: { body: fish(52, 4, .46, .50, 1.05), w: 55, h: 38, frames: 8 },
  reef: { body: fish(33, 1, .52, .46, 1.1, [28, 12]), w: 36, h: 24, frames: 8 },
  tang: { body: fish(39, 2, .44, .50, 1.05, [32, 13]), w: 42, h: 26, frames: 8 },
  turtle: { body: TURTLE, w: 104, h: 96, frames: 24 },
  ray: { body: MANTA, w: 146, h: 120, frames: 24 },
  "jelly-l": { body: jelly(1.36, 12, 3, 7), w: 48, h: 84, frames: 16 },
  jelly: { body: jelly(1, 12, 3, 7), w: 36, h: 62, frames: 16 },
  "jelly-s": { body: jelly(0.72, 10, 2, 5), w: 26, h: 45, frames: 16 },
  angler: { body: ANGLER, w: 110, h: 78, frames: 24 },
};
/* The small fish are drawn cell by cell: # white, + every second cell white, k ink,
   c carbon. Two pictures each, so that the tail moves. */
const DRAWN = {
  "minnow-l": [`
#.........##......
##....#########...
.##.############..
..##kkkkkkkk##k##.
.##.+#+#+#+#+#+#..
##....+#+#+#+.....
#.................`, `
..........##......
.#....#########...
.##.############..
..##kkkkkkkk##k##.
.##.+#+#+#+#+#+#..
.#....+#+#+#+.....
..................`],
  "minnow-m": [`
#.....####....
##.#########..
.###kkkkk##k#.
##.+#+#+#+#+..
#.....+#+.....`, `
......####....
.#.#########..
.###kkkkk##k#.
.#.+#+#+#+#+..
......+#+.....`],
  "minnow-d": [`
c.....cccc....
cc.ccccccccc..
.cccccccccc#c.
cc.ccccccccc..
c.....ccc.....`, `
......cccc....
.c.ccccccccc..
.cccccccccc#c.
.c.ccccccccc..
......ccc.....`],
  "minnow-s": [`
#...###...
##.######.
.######k#.
##..+#+#..`, `
....###...
.#.######.
.######k#.
.#..+#+#..`],
  "tang-s": [`
..........#.#.#.........
........#.#.#.#.#.......
......#############.....
##...###kkkkkkk#####....
###.##kkkkkkkkkkk####...
.####kkk######kkk##kk#..
.####kkk#####kkk###kk##.
###.##kkkkkkkkk########.
##...#+#+#+#+#+#+#+###..
......+#+#+#+#+#+#+##...
........#.#.#.#.........
.........#.#.#..........`, `
..........#.#.#.........
........#.#.#.#.#.......
......#############.....
.#...###kkkkkkk#####....
.##.##kkkkkkkkkkk####...
.####kkk######kkk##kk#..
.####kkk#####kkk###kk##.
.##.##kkkkkkkkk########.
.#...#+#+#+#+#+#+#+###..
......+#+#+#+#+#+#+##...
........#.#.#.#.........
.........#.#.#..........`],
  lantern: [`
.........###......
#.....########....
##..####+#+#+###..
.#####kkkkkk##kk#.
..###kkkkkkk##kk##
.###kk#kk#kk#####.
##..##kkkkkk###...
#.....+#+#+#......`, `
.........###......
......########....
.#..####+#+#+###..
.#####kkkkkk##kk#.
..###kkkkkkk##kk##
.###kk#kk#kk#####.
.#..##kkkkkk###...
......+#+#+#......`],
};
/* In front of the sun a fish prints ink, with its stripe and its eye in Flame. Its
   margin is empty. */
const ON_SUN = ["minnow-l", "minnow-m"].map(name => `${name}-sun`);

/* Bubbles: rings of six sizes, one cell thick, with a light in the upper left. */
const BUBBLES = [`
........
........
........
........
........
.o......
o.o.....
.o......`, `
........
........
........
........
.oo.....
owwo....
ow.o....
.oo.....`, `
........
........
........
.ooo....
ow..o...
ow..o...
o...o...
.ooo....`, `
........
........
..oo....
.ow.o...
ow...o..
o....o..
.o..o...
..oo....`, `
........
..ooo...
.oww.o..
ow....o.
ow....o.
o.....o.
.o...o..
..ooo...`, `
..oooo..
.oww..o.
ow.....o
ow.....o
o......o
o......o
.o....o.
..oooo..`];

const CODES = { ".": NONE, w: WHITE, c: CARBON, o: GREY };

/* Drawn pictures of one size, side by side. */
function side(drawings, code) {
  const pictures = drawings.map(drawing => drawing.trim().split("\n")), w = pictures[0][0].length;
  return print(w * pictures.length, pictures[0].length, (x, y) => code(pictures[Math.floor(x / w)][y][x % w], (x + y) % 2));
}

function strip(name) {
  if (name === "bubble") return side(BUBBLES, mark => CODES[mark]);
  const onSun = ON_SUN.includes(name), drawings = DRAWN[name.replace("-sun", "")];
  if (drawings) {
    const [light, dark] = onSun ? [INK, FLAME] : [WHITE, INK];
    const picture = side(drawings, (mark, odd) => ({ "#": light, k: dark, "+": odd ? dark : light })[mark] ?? CODES[mark]);
    return margin(picture, 1, picture.w / drawings.length, onSun ? NONE : INK);
  }
  const { body, w, h, frames } = ANIMALS[name], canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: false, antialias: false, preserveDrawingBuffer: true }), program = gl.createProgram();
  [[gl.VERTEX_SHADER, "#version 300 es\nvoid main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0,1);}"], [gl.FRAGMENT_SHADER, COMMON + INKED + body + MAIN]].forEach(([type, source]) => {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(`${name}: ${gl.getShaderInfoLog(shader)}`);
    gl.attachShader(program, shader);
  });
  gl.linkProgram(program);
  gl.useProgram(program);
  gl.uniform2f(gl.getUniformLocation(program, "R"), w, h);
  gl.viewport(0, 0, w, h);
  const pictures = Array.from({ length: frames }, (_, f) => {
    const pixels = new Uint8Array(w * h * 4);
    gl.uniform1f(gl.getUniformLocation(program, "T"), f / frames);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    return pixels;
  });
  return margin(print(w * frames, h, (x, y) => {
    const k = ((h - 1 - y) * w + (x % w)) * 4, p = pictures[Math.floor(x / w)];
    return !p[k + 3] ? NONE : p[k + 2] > 200 ? WHITE : p[k] > 200 ? FLAME : INK;
  }), 1, w);
}

window.prints = {
  boat, sun, light, rocks, dim, strip,
  layers: Object.keys(ROCKS).filter(name => ROCKS[name].crew),
  names: [...Object.keys(ANIMALS), ...Object.keys(DRAWN), ...ON_SUN, "bubble"],
  frames: name => (name === "bubble" ? BUBBLES : DRAWN[name.replace("-sun", "")] || { length: ANIMALS[name].frames }).length,
};
