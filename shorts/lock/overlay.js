// 2D layer over the 3D render: headlines, part labels with leaders, the live pin readout.
import {screen, PIN_X, SHEAR, T} from './main.js';

const W = 1080, H = 1920;
const C = {ink: '#17181C', sub: '#615D55', red: '#E0402A', green: '#14A872', gold: '#B9862A', card: 'rgba(255,255,255,.86)'};
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lin = (t, a, b) => clamp((t - a) / (b - a));
const io = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const outE = x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x);
const outBack = x => { const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const ent = (t, a, d = .45) => outE(lin(t, a, a + d));
const vis = (t, a, b, d = .45) => Math.min(ent(t, a, d), 1 - io(lin(t, b, b + d * .5)));
const F = (w, s) => `${w} ${s}px NotoKR`;

function text(g, s, x, y, {font = F(800, 48), color = C.ink, align = 'left', alpha = 1} = {}) {
  if (alpha <= 0) return;
  g.save(); g.globalAlpha = alpha; g.font = font; g.fillStyle = color; g.textAlign = align; g.fillText(s, x, y); g.restore();
}
const HEAD = [
  [0, 2.3, '열쇠는 어떻게', '문을 열까?', C.ink],
  [2.3, 5.0, '반으로', '잘라보면', C.ink],
  [5.0, 8.3, '안에 숨은', '핀 5쌍', C.gold],
  [8.3, 11.0, '열쇠가 없으면', '핀이 경계선을 막아요', C.red],
  [11.0, 15.0, '맞는 열쇠를', '넣으면', C.ink],
  [15.0, 17.4, '핀 5개가', '경계선에 딱!', C.green],
  [17.4, 19.6, '딸깍,', '돌아갑니다', C.green],
  [19.6, 21.9, '그럼', '다른 열쇠는?', C.ink],
  [21.9, 26.3, '한 칸만 달라도', '안 돌아가요', C.red],
  [26.3, 30.5, '핀 5개 × 깊이 7단계', '16,807가지 열쇠', C.ink],
];
const LABELS = [ // [text, sub, world point, label y]
  ['하우징', '고정된 몸통', [10.5, 19.5, 0], 560],
  ['드라이버 핀', '위쪽 핀', () => [PIN_X[4], SHEAR + 2.6, 0], 700],
  ['스프링', '핀을 아래로 눌러요', () => [PIN_X[4], 18.5, 0], 840],
  ['키 핀', '길이가 다 달라요', () => [PIN_X[4], 2.5, 0], 1380],
  ['플러그', '돌아가는 부분', [12.5, -4.2, 0], 1520],
];

export function drawOverlay(g, t, st) {
  g.clearRect(0, 0, W, H);
  // headlines
  for (const [a, b, l1, l2, col] of HEAD) {
    const v = vis(t, a, b, .4); if (v <= 0) continue;
    const dy = (1 - ent(t, a, .5)) * 40;
    const big = a >= 26.3;
    text(g, l1, 80, 250 + dy, {font: F(900, big ? 64 : 76), alpha: v, color: big ? C.sub : C.ink});
    text(g, l2, 80, (big ? 360 : 352) + dy, {font: big ? '400 104px BHS' : F(900, 76), color: col, alpha: v});
  }
  // part labels
  LABELS.forEach(([name, sub, pt, ly], k) => {
    const a = vis(t, T.labels + k * .3, T.nokey - .1, .4); if (a <= 0) return;
    const p = typeof pt === 'function' ? pt() : pt; const [sx, sy] = screen(...p);
    const s = outBack(clamp(lin(t, T.labels + k * .3, T.labels + k * .3 + .45)));
    const lx = 740;
    g.save(); g.globalAlpha = a;
    g.strokeStyle = C.ink; g.lineWidth = 3; g.beginPath(); g.moveTo(sx, sy); g.lineTo(lx - 16, ly - 6); g.stroke();
    g.fillStyle = C.ink; g.beginPath(); g.arc(sx, sy, 8 * s, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#fff'; g.beginPath(); g.arc(sx, sy, 3.5 * s, 0, Math.PI * 2); g.fill();
    g.translate(lx, ly); g.scale(s, s);
    g.fillStyle = C.card; g.beginPath(); g.roundRect(-14, -58, 290, 104, 22); g.fill();
    text(g, name, 8, -12, {font: F(900, 44)}); text(g, sub, 8, 30, {font: F(700, 28), color: C.sub});
    g.restore();
  });
  // shear line tag
  {
    const a = vis(t, T.nokey + .2, T.keyIn, .4);
    if (a > 0) {
      const [sx, sy] = screen(PIN_X[0] - 2.6, SHEAR, 0);
      g.save(); g.globalAlpha = a; g.strokeStyle = C.red; g.lineWidth = 4;
      g.beginPath(); g.moveTo(sx, sy); g.lineTo(sx - 40, sy - 150); g.stroke();
      g.fillStyle = C.red; g.beginPath(); g.roundRect(sx - 340, sy - 250, 400, 100, 50); g.fill();
      text(g, '경계선 (shear line)', sx - 306, sy - 186, {font: F(900, 38), color: '#fff'});
      g.restore();
    }
  }
  // live pin readout
  const ra = vis(t, T.nokey, T.outro, .4);
  if (ra > 0) {
    const okN = st.states.filter(s => s.ok).length;
    const y0 = 1660;
    g.save(); g.globalAlpha = ra;
    g.fillStyle = C.card; g.beginPath(); g.roundRect(60, y0 - 70, 960, 200, 40); g.fill();
    text(g, '경계선에 맞춰진 핀', 110, y0 - 2, {font: F(800, 38), color: C.sub});
    text(g, `${okN} / 5`, 970, y0 + 2, {font: '400 76px BHS', color: okN === 5 ? C.green : C.red, align: 'right'});
    st.states.forEach((s, i) => {
      const cx = 150 + i * 120, cy = y0 + 70;
      g.fillStyle = s.ok ? C.green : '#D9D3C7'; g.beginPath(); g.arc(cx, cy, 34, 0, Math.PI * 2); g.fill();
      g.strokeStyle = '#fff'; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath();
      if (s.ok) { g.moveTo(cx - 14, cy + 1); g.lineTo(cx - 3, cy + 12); g.lineTo(cx + 16, cy - 12); }
      else { g.moveTo(cx - 11, cy - 11); g.lineTo(cx + 11, cy + 11); g.moveTo(cx + 11, cy - 11); g.lineTo(cx - 11, cy + 11); }
      g.stroke();
    });
    g.restore();
  }
  // outro badge
  const oa = ent(t, T.outro + .8, .5);
  if (oa > 0) text(g, '이론상 조합 수 · 7⁵ = 16,807', 80, 470, {font: F(700, 36), color: C.sub, alpha: oa});
}
