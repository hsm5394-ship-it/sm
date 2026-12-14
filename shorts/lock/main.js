// "열쇠는 어떻게 문을 열까?" — a pin-tumbler lock cut in half, as a 30 s vertical short.
// Every pin height comes from one function of (key shift, key bitting); nothing is keyframed by hand.
import * as THREE from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';

const W = 1080, H = 1920;
window.DURATION = 30; window.FPS = 30;

// ---------------- the lock, in millimetres ----------------
const PIN_X = [-9, -4.8, -0.6, 3.6, 7.8];   // 5 pin stacks along the plug
const PLUG_R = 6.3;                       // the shear line is the plug's surface
const SHEAR = PLUG_R;
const Y_REST = -1.0;                      // key pins hang this far into the keyway with no key
const CHAMBER_TOP = 21.5;
const DRIVER_L = 5.0;
const depthY = n => 2.6 - 0.58 * (n - 1); // Kwikset-like: 7 depths, 0.58 mm (0.023") apart
const GOOD = [2, 5, 3, 6, 1];
const BAD = [2, 5, 3, 3, 1];              // one cut off on pin 4
const KEYPIN_L = GOOD.map(n => SHEAR - depthY(n));
const KEY_TIP = 13, KEY_SHOULDER = -15.5, KEY_TOP = 3.0, KEY_BOT = -4.2;

function keyTop(x, bitting) {               // key-local top edge
  let y = KEY_TOP;
  if (x > 10.5) y = Math.min(y, KEY_TOP - (x - 10.5) * 1.6);
  for (let i = 0; i < 5; i++) y = Math.min(y, depthY(bitting[i]) + Math.max(0, Math.abs(x - PIN_X[i]) - 0.35));
  return y;
}
// key pin bottom for a key at shift s (0 = fully in)
function pinBottom(i, s, bitting) {
  if (!bitting) return Y_REST;
  const u = PIN_X[i] - s;
  if (u > KEY_TIP || u < KEY_SHOULDER) return Y_REST;
  return Math.max(Y_REST, keyTop(u, bitting));
}

// ---------------- timeline ----------------
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lin = (t, a, b) => clamp((t - a) / (b - a));
const io = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const outE = x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x);
const outBack = x => { const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const ent = (t, a, d = .45) => outE(lin(t, a, a + d));
const vis = (t, a, b, d = .45) => Math.min(ent(t, a, d), 1 - io(lin(t, b, b + d * .5)));
const OUT = -34;                           // key shift when fully withdrawn

export const T = {
  split: 2.4, labels: 5.0, nokey: 8.3, keyIn: 11.0, keyHome: 14.6, aligned: 15.0, turn: 17.4, turned: 18.4,
  back: 19.6, keyOut: 20.4, badIn: 21.9, badHome: 23.6, badTry: 24.0, outro: 26.3, end: 30,
};
function keyState(t) {
  if (t < T.keyIn) return {s: OUT, b: null};
  if (t < T.keyOut) return {s: OUT + (0 - OUT) * io(lin(t, T.keyIn, T.keyHome)), b: GOOD};
  if (t < T.badIn) return {s: OUT * io(lin(t, T.keyOut, T.keyOut + 1.2)), b: GOOD};
  if (t < T.outro + .4) return {s: OUT + (0 - OUT) * io(lin(t, T.badIn, T.badHome)), b: BAD};
  return {s: OUT * io(lin(t, T.outro + .4, T.outro + 1.6)), b: BAD};
}
function plugAngle(t) {
  // good key: a full quarter turn and back
  let a = 0;
  if (t >= T.turn && t < T.back + 1) a = -Math.PI / 2 * (io(lin(t, T.turn, T.turned)) - io(lin(t, T.back, T.back + .8)));
  // no key, wrong key: the plug jams after ~2.5 degrees
  const jam = (t0, d) => { if (t < t0 || t > t0 + d) return 0; const x = (t - t0) / d; return -0.045 * Math.sin(x * Math.PI * 4) * (1 - x) * (x < .12 ? x / .12 : 1); };
  a += jam(T.nokey + 1.1, 1.3) + jam(T.badTry, 1.6);
  return a;
}

// ---------------- scene ----------------
const canvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true, preserveDrawingBuffer: true});
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.localClippingEnabled = true;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(-40, 80, 60); scene.add(sun);
scene.add(new THREE.HemisphereLight(0xffffff, 0xd8d0c0, 0.5));

const camera = new THREE.PerspectiveCamera(26, W / H, 10, 2000);
const CUT = new THREE.Plane(new THREE.Vector3(0, 0, -1), 50);   // keeps z <= constant
const GHOST = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0);   // keeps z >= -constant

// a solid part = lit outside + flat section colour on its inside faces
function part(geo, color, cap, {metal = .85, rough = .42, ghost = false} = {}) {
  const g = new THREE.Group();
  const outer = new THREE.MeshStandardMaterial({color, metalness: metal, roughness: rough, envMapIntensity: .8, clippingPlanes: [CUT]});
  const inner = new THREE.MeshBasicMaterial({color: cap, side: THREE.BackSide, clippingPlanes: [CUT]});
  g.add(new THREE.Mesh(geo, outer), new THREE.Mesh(geo, inner));
  if (ghost) {
    const gm = new THREE.MeshStandardMaterial({color, metalness: metal, roughness: rough, envMapIntensity: .8, clippingPlanes: [GHOST], transparent: true});
    const gh = new THREE.Mesh(geo, gm); gh.userData.ghost = true; g.add(gh);
  }
  return g;
}
const darkMat = () => new THREE.MeshBasicMaterial({color: 0x2b2e35, side: THREE.BackSide, clippingPlanes: [CUT]});
const darkOut = () => new THREE.MeshStandardMaterial({color: 0x24262b, metalness: .3, roughness: .8, clippingPlanes: [CUT]});
function cavity(w, h, d, x, y) {          // an empty slot: shows dark through the cut
  const geo = new THREE.BoxGeometry(w, h, d); const g = new THREE.Group();
  g.add(new THREE.Mesh(geo, darkMat())); g.position.set(x, y, 0); return g;
}

// housing: the round body with the pin tower on top, extruded along x
const hs = new THREE.Shape();
{ const R = 9.6, Tw = 4.6, top = 22.5; const a = Math.asin(Tw / R);
  hs.moveTo(-Tw, top); hs.lineTo(-Tw, R * Math.cos(a));
  hs.absarc(0, 0, R, Math.PI / 2 + a, Math.PI * 2.5 - a, false);
  hs.lineTo(Tw, top); hs.lineTo(-Tw, top); }
const housingGeo = new THREE.ExtrudeGeometry(hs, {depth: 30, bevelEnabled: true, bevelThickness: .6, bevelSize: .5, bevelSegments: 3, curveSegments: 48});
housingGeo.translate(0, 0, -15); housingGeo.rotateY(Math.PI / 2);
const housing = part(housingGeo, 0xC9A04C, 0xE3C688, {ghost: true});
scene.add(housing);
for (const x of PIN_X) housing.add(cavity(3.3, CHAMBER_TOP - SHEAR, 3.6, x, (CHAMBER_TOP + SHEAR) / 2));

// plug: rotates about x; carries the keyway, its pin holes, the key pins and the key
const plug = new THREE.Group(); scene.add(plug);
const plugGeo = new THREE.CylinderGeometry(PLUG_R, PLUG_R, 31.2, 64); plugGeo.rotateZ(Math.PI / 2); plugGeo.translate(-.4, 0, 0);
const plugBody = part(plugGeo, 0xB9BEC6, 0xDADDE3, {ghost: true, metal: .9, rough: .38}); plug.add(plugBody);
const keyway = new THREE.Group();
{ const geo = new THREE.BoxGeometry(31.4, 7.6, 3.2); geo.translate(-.4, -.6, 0);
  keyway.add(new THREE.Mesh(geo, darkMat()));
  // the keyway mouth seen on the plug face
  const mouth = new THREE.Mesh(new THREE.BoxGeometry(.2, 7.6, 2.4), darkOut()); mouth.position.set(-16.05, -.6, 0); keyway.add(mouth); }
plug.add(keyway);
for (const x of PIN_X) plug.add(cavity(3.3, SHEAR - 3.0, 3.6, x, (SHEAR + 3.0) / 2));

// pins
function pinGeo(L, pointed) {
  const pts = pointed ? [[0, 0], [.55, 0], [1.45, .8], [1.45, L], [0, L]] : [[0, 0], [1.3, 0], [1.45, .15], [1.45, L - .15], [1.3, L], [0, L]];
  return new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[0], p[1])), 40);
}
const keyPins = KEYPIN_L.map(L => { const p = part(pinGeo(L, true), 0xD9AE3F, 0xF0C75A, {metal: .9, rough: .35}); plug.add(p); return p; });
const drivers = PIN_X.map(() => { const p = part(pinGeo(DRIVER_L, false), 0x7A8492, 0x98A3B3, {metal: .9, rough: .4}); scene.add(p); return p; });
// springs: a unit-height helix scaled to the gap
class Helix extends THREE.Curve { getPoint(u, v = new THREE.Vector3()) { const a = u * Math.PI * 2 * 5.5; return v.set(Math.cos(a) * 1.05, u, Math.sin(a) * 1.05); } }
const springGeo = new THREE.TubeGeometry(new Helix(), 420, .26, 10, false);
const springs = PIN_X.map(x => { const p = part(springGeo, 0x9AA3AE, 0x5E6670, {metal: .85, rough: .4}); p.position.x = x; scene.add(p); return p; });

// shear-line markers, one per stack (the accent)
const shearMats = [], shearMarks = PIN_X.map(x => {
  const m = new THREE.MeshBasicMaterial({color: 0xE0402A, transparent: true, clippingPlanes: [CUT], depthTest: false});
  shearMats.push(m);
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(4.4, .5, .1), m); mesh.position.set(x, SHEAR, -.08); mesh.renderOrder = 5; scene.add(mesh); return mesh;
});

// keys: one per bitting, built from the same keyTop() the pins read
function keyGeo(bitting) {
  const s = new THREE.Shape();
  s.moveTo(KEY_SHOULDER, KEY_BOT); s.lineTo(KEY_TIP - 1.2, KEY_BOT); s.lineTo(KEY_TIP, KEY_BOT + 1.4);
  for (let x = KEY_TIP; x >= KEY_SHOULDER; x -= .05) s.lineTo(x, keyTop(x, bitting));
  // shoulder and bow
  s.lineTo(KEY_SHOULDER, 4.4); s.lineTo(KEY_SHOULDER - 2, 5.6);
  s.bezierCurveTo(KEY_SHOULDER - 6, 14, KEY_SHOULDER - 24, 14, KEY_SHOULDER - 24, .3);
  s.bezierCurveTo(KEY_SHOULDER - 24, -13.4, KEY_SHOULDER - 6, -13.4, KEY_SHOULDER - 2, -5.6);
  s.lineTo(KEY_SHOULDER, KEY_BOT);
  const hole = new THREE.Path(); hole.absarc(KEY_SHOULDER - 18, .3, 3.2, 0, Math.PI * 2, true); s.holes.push(hole);
  const g = new THREE.ExtrudeGeometry(s, {depth: 2, bevelEnabled: true, bevelThickness: .25, bevelSize: .2, bevelSegments: 2, curveSegments: 40});
  g.translate(0, 0, -1); return g;
}
const goodKey = part(keyGeo(GOOD), 0xC4CAD2, 0x8E99A8, {metal: .95, rough: .3});
const badKey = part(keyGeo(BAD), 0xC4CAD2, 0x8E99A8, {metal: .95, rough: .3});
plug.add(goodKey, badKey);

// ---------------- camera moves ----------------
const SHOTS = [
  [0, {p: [-150, 95, 230], l: [-4, 6, 0]}],
  [2.4, {p: [-100, 58, 205], l: [-4, 6, 0]}],
  [3.6, {p: [-30, 34, 250], l: [9, 7, 0]}],
  [6.6, {p: [-30, 34, 250], l: [9, 7, 0]}],
  [8.0, {p: [-30, 28, 225], l: [-4, 6, 0]}],
  [11.0, {p: [-52, 28, 285], l: [-12, 5, 0]}],
  [14.6, {p: [-16, 24, 190], l: [-3, 7, 0]}],
  [17.0, {p: [-105, 52, 200], l: [-7, 4, 0]}],
  [19.4, {p: [-105, 52, 200], l: [-7, 4, 0]}],
  [21.0, {p: [-36, 26, 240], l: [-6, 6, 0]}],
  [26.0, {p: [-36, 26, 240], l: [-6, 6, 0]}],
  [28.5, {p: [-120, 70, 235], l: [-6, 5, 0]}],
];
const V = (a) => new THREE.Vector3(...a);
function camAt(t) {
  let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i + 1][0]) i++;
  const [t0, A] = SHOTS[i], [t1, B] = SHOTS[Math.min(i + 1, SHOTS.length - 1)];
  const k = t1 > t0 ? io(clamp((t - t0) / Math.min(2.0, t1 - t0))) : 0;
  const p = V(A.p).lerp(V(B.p), k), l = V(A.l).lerp(V(B.l), k);
  // slow drift so nothing is dead-still
  p.x += Math.sin(t * .35) * 6; p.y += Math.sin(t * .27) * 3;
  return {p, l};
}

// ---------------- pose everything at time t ----------------
export function pose(t) {
  // section: the front half lifts away
  const split = io(lin(t, T.split, T.split + 1.8));
  CUT.constant = t < T.split ? 50 : 0;
  const off = split * 40;
  GHOST.constant = -off;
  for (const grp of [housing, plugBody]) grp.children.forEach(m => {
    if (!m.userData.ghost) return;
    m.visible = t >= T.split && split < 1; m.position.set(0, off * .55, off); m.material.opacity = 1 - split;
  });
  const {s, b} = keyState(t);
  const ang = plugAngle(t);
  plug.rotation.x = ang;
  goodKey.visible = b === GOOD; badKey.visible = b === BAD;
  const key = b === GOOD ? goodKey : badKey; key.position.x = s;
  const states = [];
  for (let i = 0; i < 5; i++) {
    const yb = pinBottom(i, s, b);
    const top = yb + KEYPIN_L[i];
    keyPins[i].position.set(PIN_X[i], yb, 0);
    // a driver can only drop to the plug surface once the plug has turned away
    const dBot = Math.abs(ang) > .2 ? SHEAR : top;
    drivers[i].position.set(PIN_X[i], dBot, 0);
    springs[i].position.y = dBot + DRIVER_L; springs[i].scale.y = Math.max(.5, CHAMBER_TOP - (dBot + DRIVER_L));
    const ok = Math.abs(top - SHEAR) < .12;
    states.push({ok, top, yb});
  }
  // shear markers: red where a pin bridges the line, green where it splits cleanly
  const markA = vis(t, T.nokey, T.end - .6, .4);
  shearMarks.forEach((m, i) => {
    m.material.color.set(states[i].ok ? 0x14A872 : 0xE0402A);
    const flash = t > T.nokey && t < T.keyIn ? .65 + .35 * Math.sin(t * 10) : 1;
    m.material.opacity = markA * flash * (Math.abs(ang) > .2 ? 0 : 1);
  });
  const c = camAt(t); camera.position.copy(c.p); camera.lookAt(c.l);
  camera.updateMatrixWorld();
  return {states, s, b, ang};
}

// screen position of a world point
const tmp = new THREE.Vector3();
export function screen(x, y, z = 0) { tmp.set(x, y, z).project(camera); return [(tmp.x + 1) / 2 * W, (1 - tmp.y) / 2 * H]; }
export {PIN_X, SHEAR, GOOD, BAD, CHAMBER_TOP};

// ---------------- overlay ----------------
import {drawOverlay} from './overlay.js';
const ov = document.getElementById('ov').getContext('2d');

function seek(t) {
  const st = pose(t);
  renderer.render(scene, camera);
  drawOverlay(ov, t, st);
}

const faces = [
  ['NotoKR', 'noto-sans-kr/files/noto-sans-kr-korean-700-normal.woff2', '600 700'],
  ['NotoKR', 'noto-sans-kr/files/noto-sans-kr-korean-900-normal.woff2', '800 900'],
  ['NotoKR', 'noto-sans-kr/files/noto-sans-kr-latin-700-normal.woff2', '600 900', 'U+0000-00FF'],
  ['BHS', 'black-han-sans/files/black-han-sans-korean-400-normal.woff2', '400'],
  ['BHS', 'black-han-sans/files/black-han-sans-latin-400-normal.woff2', '400', 'U+0000-00FF'],
];
Promise.all(faces.map(([f, u, w, r]) => new FontFace(f, `url(../node_modules/@fontsource/${u})`, {weight: w, ...(r ? {unicodeRange: r} : {})}).load().then(x => document.fonts.add(x)))).then(() => {
  window.seek = seek;
  if (!new URLSearchParams(location.search).has('render')) {
    const t0 = performance.now(); const loop = () => { seek(((performance.now() - t0) / 1000) % window.DURATION); requestAnimationFrame(loop); }; loop();
  } else seek(0);
});
