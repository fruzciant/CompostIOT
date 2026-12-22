/**
 * Reusable isometric technical part builders for CompostIOT.
 * Every point is computed via the isometric.js kernel `k`.
 */

import { depthSort } from './isometric.js';
import { EMISOR, RECEPTOR, SENSORS, TTGO } from './dims.js';
import { cylX, cylY, hexY, paintOpenBox, screwZ, solid } from './style.js';

/** Helper: draw a rectangular hole's two visible far walls (+x at x0, +y at y0) inside a top. */
export function holeInnerWalls(k, x, y, w, d, zBot, zTop) {
  const wallX = k.face([
    [x, y, zTop],
    [x, y + d, zTop],
    [x, y + d, zBot],
    [x, y, zBot],
  ]);
  const wallY = k.face([
    [x, y, zTop],
    [x + w, y, zTop],
    [x + w, y, zBot],
    [x, y, zBot],
  ]);
  const corner = k.seg(k.iso(x, y, zBot), k.iso(x, y, zTop));
  return `<path class="right" d="${wallX}"/><path class="left" d="${wallY}"/><path class="edges" d="${corner}"/>`;
}

// =============================================================================
// COMMERCIAL COMPONENTS (in local or placed world coordinates)
// =============================================================================

/** LILYGO TTGO LoRa32 V2.1_1.6 lying flat with OLED facing +z.
 *  Box spans [cx - 32.235 .. cx + 32.235] in X, [cy - 13.565 .. cy + 13.565] in Y, [z0 .. z0 + 3.5].
 *  smaSide: '+y' (emisor, SMA facing viewer) or '-y' (receptor, SMA facing back).
 */
export function drawTTGO(k, cx, cy, z0, { smaSide = '+y', cls = '', compact = false } = {}) {
  const w = TTGO.pcbY; // 64.47
  const d = TTGO.pcbX; // 27.13
  const x0 = cx - w / 2;
  const y0 = cy - d / 2;
  const t = 1.4; // slight visual thickness for crisp reading at display scale

  const items = [];

  // SMA connector sticking out of smaSide
  const smaX = smaSide === '+y' ? cx - 17.73 : cx + 17.73;
  const smaZ = z0 - 2.6;
  if (smaSide === '-y') {
    // Behind the PCB: draw first
    items.push({
      box: { x: smaX - 3.5, y: y0 - 7, z: smaZ - 3.5, w: 7, d: 7, h: 7 },
      draw: () =>
        cylY(k, smaX, y0 - 7.5, 7.5, z0 + 0.5, 3.1, 14) +
        solid(k.slab({ x: smaX - 3.5, y: y0 - 2.5, z: z0 - 2, w: 7, d: 5, h: 4.5 })),
    });
  }

  // PCB slab
  items.push({
    box: { x: x0, y: y0, z: z0, w, d, h: t },
    draw: () => {
      const pcb = k.slab({ x: x0, y: y0, z: z0, w, d, h: t, r: 1.4 });
      const zT = z0 + t;
      // Pin header rows (etch strips along the two long edges)
      const hx0 = smaSide === '+y' ? cx - 4.7 : cx - 25.8;
      const hw = 30.5;
      let detail =
        k.quad(hx0, y0 + 1.1, hw, 2.2, zT) +
        k.quad(hx0, y0 + d - 3.3, hw, 2.2, zT);
      if (!compact) {
        // Grouped header ticks (spaced ~5 mm so each stays readable > 4 px)
        for (let i = 1; i < 6; i++) {
          const px = hx0 + (hw * i) / 6;
          detail += k.seg(k.iso(px, y0 + 1.1, zT), k.iso(px, y0 + 3.3, zT));
          detail += k.seg(k.iso(px, y0 + d - 3.3, zT), k.iso(px, y0 + d - 1.1, zT));
        }
      }
      // 2 mounting holes at the non-USB end
      const holeX = smaSide === '+y' ? cx + 29.67 : cx - 29.67;
      const hy1 = smaSide === '+y' ? cy - 10.12 : cy + 10.12;
      const hy2 = smaSide === '+y' ? cy + 12.03 : cy - 12.03;
      const holes =
        k.ring('z', [holeX, hy1, zT], 1.5, 14) +
        k.ring('z', [holeX, hy2, zT], 1.5, 14);
      // micro-USB metal shell at the USB end
      const usbX = smaSide === '+y' ? x0 - 1.0 : x0 + w - 5.2;
      const usbY = smaSide === '+y' ? cy - 6.6 : cy + 2.6;
      const usb = solid(k.slab({ x: usbX, y: usbY, z: zT, w: 6.2, d: 7.8, h: 2.6 }));
      // OLED glass module
      const ox = smaSide === '+y' ? cx - 6.88 : cx - 17.82;
      const oy = smaSide === '+y' ? cy - 8.54 : cy - 8.26;
      const oledSlab = k.slab({ x: ox, y: oy, z: zT, w: TTGO.oledW, d: TTGO.oledD, h: 2.2 });
      const activeScreen = k.quad(ox + 2.4, oy + 2.0, TTGO.oledW - 4.8, TTGO.oledD - 4.0, zT + 2.2);
      const statusLed = k.quad(
        smaSide === '+y' ? x0 + 6 : x0 + w - 9,
        cy + (smaSide === '+y' ? -4 : 2),
        2.5,
        2.0,
        zT,
      );
      return (
        solid(pcb) +
        `<path class="etch" d="${detail}"/>` +
        `<path class="edges" d="${holes}"/>` +
        usb +
        `<g class="dark">${solid(oledSlab)}<path class="etch" d="${activeScreen}"/></g>` +
        `<path class="light" d="${statusLed}"/>`
      );
    },
  });

  if (smaSide === '+y') {
    items.push({
      box: { x: smaX - 3.5, y: y0 + d, z: smaZ - 3.5, w: 7, d: 8, h: 7 },
      draw: () =>
        solid(k.slab({ x: smaX - 3.8, y: y0 + d - 2.5, z: z0 - 2.5, w: 7.6, d: 4.5, h: 4.2 })) +
        cylY(k, smaX, y0 + d + 1.5, 6.2, z0 - 0.5, 3.0, 14),
    });
  }

  const out = items.map((it) => it.draw()).join('');
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** 433 MHz SMA antenna along +y (emisor bottom), -y (receptor top), or +z (upright). */
export function drawAntenna(k, x, y, z, { dir = '+y', len = 48, cls = '' } = {}) {
  let out = '';
  if (dir === '+y') {
    // Nut at y..y+8, shaft at y+8..y+len
    out =
      cylY(k, x, y, 8, z, 4.6, 16) +
      cylY(k, x, y + 8, len - 8, z, 3.7, 16);
  } else if (dir === '-y') {
    // Shaft extends toward -y (back), nut closest to box at y-8..y
    out =
      cylY(k, x, y - len, len - 8, z, 3.7, 16) +
      cylY(k, x, y - 8, 8, z, 4.6, 16);
  } else if (dir === '+z') {
    out =
      solid(k.cylinder({ x, y, z, radius: 4.6, h: 8 })) +
      solid(k.cylinder({ x, y, z: z + 8, radius: 3.7, h: len - 8 }));
  } else if (dir === '-z') {
    out =
      solid(k.cylinder({ x, y, z: z - len, radius: 3.7, h: len - 8 })) +
      solid(k.cylinder({ x, y, z: z - 8, radius: 4.6, h: 8 }));
  }
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Perfboard 70 x 30 mm with J1(4p), J2(2p), J3(3p) screw terminals + H1(7p) & H2(3p) headers. */
export function drawPerfboard(k, cx, cy, z0, { cls = '', compact = false } = {}) {
  const { w, d, t } = SENSORS.perf;
  const x0 = cx - w / 2;
  const y0 = cy - d / 2;
  const zT = z0 + t;

  const pcb = k.slab({ x: x0, y: y0, z: z0, w, d, h: t, r: 0.8 });
  // Terminal blocks on the +y edge (facing the bottom ports of the emisor!)
  const blocks = [];
  let bx = x0 + 4;
  for (const [n, lbl] of [[4, 'J1'], [2, 'J2'], [3, 'J3']]) {
    const bw = n * 5.08;
    const by = y0 + d - 10.1;
    blocks.push({
      box: { x: bx, y: by, z: zT, w: bw, d: 7.6, h: 9.5 },
      n,
      lbl,
    });
    bx += bw + 3.0;
  }
  // H1 (7p) on the right side (+x) and H2 (3p) near top-right
  const h1 = { x: x0 + w - 5.5, y: y0 + 3.5, z: zT, w: 3.0, d: 17.8, h: 7.5 };
  const h2 = { x: x0 + w - 18, y: y0 + 2.5, z: zT, w: 8.0, d: 3.0, h: 7.5 };
  // Resistors + diode blocks (low profile)
  const res = [
    { x: x0 + 8, y: y0 + 4.5, z: zT, w: 9, d: 3.2, h: 2.8 },
    { x: x0 + 22, y: y0 + 4.5, z: zT, w: 9, d: 3.2, h: 2.8 },
    { x: x0 + 36, y: y0 + 4.5, z: zT, w: 9, d: 3.2, h: 2.8 },
  ];

  const sorted = depthSort([
    ...res.map((b) => ({ box: b, draw: () => solid(k.slab(b)) })),
    { box: h2, draw: () => solid(k.slab(h2), '', 'dark') },
    { box: h1, draw: () => solid(k.slab(h1), '', 'dark') },
    ...blocks.map(({ box, n }) => ({
      box,
      draw: () => {
        let sc = '';
        if (!compact) {
          for (let i = 0; i < n; i++) {
            const sx = box.x + (i + 0.5) * (box.w / n);
            sc += k.ring('z', [sx, box.y + box.d / 2, box.z + box.h], 1.5, 10);
          }
        }
        return solid(k.slab(box), sc ? `<path class="etch" d="${sc}"/>` : '');
      },
    })),
  ], (it) => it.box);

  // Corner mounting holes
  const holes = [
    [x0 + 2.5, y0 + 2.5],
    [x0 + w - 2.5, y0 + 2.5],
    [x0 + 2.5, y0 + d - 2.5],
    [x0 + w - 2.5, y0 + d - 2.5],
  ]
    .map(([hx, hy]) => k.ring('z', [hx, hy, zT], 1.2, 10))
    .join('');

  const out = solid(pcb) + `<path class="etch" d="${holes}"/>` + sorted.map((it) => it.draw()).join('');
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** LM2596 buck converter 43.5 x 21.2 mm. */
export function drawBuck(k, cx, cy, z0, { cls = '' } = {}) {
  const { w, d, t } = SENSORS.buck;
  const x0 = cx - w / 2;
  const y0 = cy - d / 2;
  const zT = z0 + t;

  const pcb = k.slab({ x: x0, y: y0, z: z0, w, d, h: t, r: 0.6 });
  const parts = depthSort([
    { box: { x: cx - 18, y: cy - 7.5, z: zT, w: 9.5, d: 4.8, h: 10 }, draw: () => {
      const b = { x: cx - 18, y: cy - 7.5, z: zT, w: 9.5, d: 4.8, h: 10 };
      return solid(k.slab(b), `<path class="etch" d="${k.ring('z', [b.x + 2.5, b.y + 2.4, b.z + b.h], 1.2, 10)}"/>`);
    }},
    { box: { x: cx - 4, y: cy - 6, z: zT, w: 12, d: 12, h: 7 }, draw: () =>
      solid(k.slab({ x: cx - 4, y: cy - 6, z: zT, w: 12, d: 12, h: 7, r: 1.5 }), '', 'dark') },
    { box: { x: cx - 18, y: cy + 0.5, z: zT, w: 8, d: 8, h: 10.5 }, draw: () =>
      solid(k.cylinder({ x: cx - 14, y: cy + 4.5, z: zT, radius: 4.0, h: 10.5 })) },
    { box: { x: cx + 11, y: cy - 8.5, z: zT, w: 8, d: 8, h: 10.5 }, draw: () =>
      solid(k.cylinder({ x: cx + 15, y: cy - 4.5, z: zT, radius: 4.0, h: 10.5 })) },
    { box: { x: cx + 9, y: cy + 0.5, z: zT, w: 9.5, d: 8.5, h: 4.5 }, draw: () =>
      solid(k.slab({ x: cx + 9, y: cy + 0.5, z: zT, w: 9.5, d: 8.5, h: 4.5 }), '', 'dark') },
  ], (it) => it.box);

  const out = solid(pcb) + parts.map((p) => p.draw()).join('');
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** YL-38 (LM393) hygrometer comparator 32 x 14 mm. */
export function drawLM393(k, cx, cy, z0, { cls = '' } = {}) {
  const { w, d, t } = SENSORS.lm393;
  const x0 = cx - w / 2;
  const y0 = cy - d / 2;
  const zT = z0 + t;

  const pcb = k.slab({ x: x0, y: y0, z: z0, w, d, h: t, r: 0.6 });
  const hole = k.ring('z', [x0 + 4.5, cy, zT], 1.5, 12);
  const parts = depthSort([
    { box: { x: x0 + 0.8, y: cy - 2.6, z: zT, w: 2.5, d: 5.2, h: 7.5 }, draw: () => solid(k.slab({ x: x0 + 0.8, y: cy - 2.6, z: zT, w: 2.5, d: 5.2, h: 7.5 }), '', 'dark') },
    { box: { x: cx - 7, y: cy - 3.4, z: zT, w: 6.8, d: 6.8, h: 6.5 }, draw: () => {
      const b = { x: cx - 7, y: cy - 3.4, z: zT, w: 6.8, d: 6.8, h: 6.5 };
      return solid(k.slab(b), `<path class="etch" d="${k.ring('z', [b.x + 3.4, b.y + 3.4, b.z + b.h], 1.8, 12)}"/>`);
    }},
    { box: { x: cx + 1.5, y: cy - 2.2, z: zT, w: 5.0, d: 4.4, h: 2.0 }, draw: () => solid(k.slab({ x: cx + 1.5, y: cy - 2.2, z: zT, w: 5.0, d: 4.4, h: 2.0 }), '', 'dark') },
    { box: { x: x0 + w - 3.3, y: cy - 5.1, z: zT, w: 2.5, d: 10.2, h: 7.5 }, draw: () => solid(k.slab({ x: x0 + w - 3.3, y: cy - 5.1, z: zT, w: 2.5, d: 10.2, h: 7.5 }), '', 'dark') },
  ], (it) => it.box);

  const out = solid(pcb) + `<path class="edges" d="${hole}"/>` + parts.map((p) => p.draw()).join('');
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Cable gland PG7 or PG9 along +y (y0 = outer face of box; nut inside at y < y0, flange + dome outside at y > y0). */
export function drawGlandY(k, cx, y0, cz, kind = 'PG9', { cls = '', showNut = false } = {}) {
  const g = SENSORS.glands[kind];
  let out = '';
  if (showNut) {
    out += hexY(k, cx, y0 - 7.5, g.nutH, cz, g.nutAF);
    out += cylY(k, cx, y0 - 3.5, 3.5, cz, g.threadD / 2, 14);
  }
  out += hexY(k, cx, y0, g.flangeH, cz, g.hexAF);
  out += cylY(k, cx, y0 + g.flangeH, g.domeH * 0.55, cz, g.domeD / 2, 16);
  out += cylY(k, cx, y0 + g.flangeH + g.domeH * 0.55, g.domeH * 0.45, cz, g.domeD * 0.42, 16);
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Upright cable gland along +z (for standalone catalog card). */
export function drawGlandZ(k, cx, cy, z0, kind = 'PG9', { cls = '' } = {}) {
  const g = SENSORS.glands[kind];
  const out =
    solid(k.cylinder({ x: cx, y: cy, z: z0, radius: g.threadD / 2, h: 8 })) +
    solid(k.cylinder({ x: cx, y: cy, z: z0 + 1.5, radius: g.nutAF / 2, h: g.nutH })) +
    solid(k.cylinder({ x: cx, y: cy, z: z0 + 8, radius: g.hexAF / 2, h: g.flangeH })) +
    solid(k.cylinder({ x: cx, y: cy, z: z0 + 8 + g.flangeH, radius: g.domeD / 2, h: g.domeH * 0.58 })) +
    solid(k.cylinder({ x: cx, y: cy, z: z0 + 8 + g.flangeH + g.domeH * 0.58, radius: g.domeD * 0.4, h: g.domeH * 0.42 }));
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** TPU blank plug E6 (along +y on emisor wall, or upright along +z). */
export function drawBlankPlug(k, cx, y0, cz, { dir = '+y', cls = '' } = {}) {
  const rHole = 15.4 / 2;
  let out = '';
  if (dir === '+y') {
    out =
      cylY(k, cx, y0 - 4.6, 1.6, cz, rHole + 1.2, 16) +
      cylY(k, cx, y0 - 3.0, 3.0, cz, rHole, 16) +
      cylY(k, cx, y0, 2.2, cz, rHole + 3.0, 18);
  } else {
    out =
      solid(k.cylinder({ x: cx, y: y0, z: cz, radius: rHole + 3.0, h: 2.2 })) +
      solid(k.cylinder({ x: cx, y: y0, z: cz + 2.2, radius: rHole, h: 3.0 })) +
      solid(k.cylinder({ x: cx, y: y0, z: cz + 5.2, radius: rHole + 1.2, h: 1.6 }));
  }
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** 18650 single battery holder + cylindrical cell oriented along +x. */
export function drawHolder18650(k, x0, y0, z0, { cls = '' } = {}) {
  const L = 78, W = 21, H = 20;
  const base = k.slab({ x: x0, y: y0, z: z0, w: L, d: W, h: 2.5, r: 1.0 });
  const endL = k.slab({ x: x0, y: y0, z: z0 + 2.5, w: 4.5, d: W, h: H - 5, r: 0.6 });
  const endR = k.slab({ x: x0 + L - 4.5, y: y0, z: z0 + 2.5, w: 4.5, d: W, h: H - 5, r: 0.6 });
  const sideBack = k.slab({ x: x0 + 4.5, y: y0, z: z0 + 2.5, w: L - 9, d: 1.6, h: 9 });
  const sideFront = k.slab({ x: x0 + 4.5, y: y0 + W - 1.6, z: z0 + 2.5, w: L - 9, d: 1.6, h: 9 });
  const cell = cylX(k, x0 + 6.4, 65.2, y0 + W / 2, z0 + 1.6 + 9.1, 9.1, 18);
  const posCap = cylX(k, x0 + 71.6, 1.4, y0 + W / 2, z0 + 1.6 + 9.1, 4.2, 12);
  const out =
    solid(base) +
    solid(sideBack) +
    solid(endL) +
    cell +
    posCap +
    solid(endR) +
    solid(sideFront);
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** 1S BMS protection module (14 x 34 x 3 mm). */
export function drawBMS(k, cx, cy, z0, { cls = '' } = {}) {
  const w = 14, d = 34, h = 3;
  const x0 = cx - w / 2, y0 = cy - d / 2;
  const pcb = k.slab({ x: x0, y: y0, z: z0, w, d, h, r: 0.6 });
  const ic = k.slab({ x: cx - 3, y: cy - 5, z: z0 + h, w: 6, d: 10, h: 1.4 });
  const pads =
    k.quad(x0 + 2, y0 + 2, w - 4, 3, z0 + h) +
    k.quad(x0 + 2, y0 + d - 5, w - 4, 3, z0 + h);
  const out = solid(pcb) + `<path class="etch" d="${pads}"/>` + solid(ic, '', 'dark');
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Resistive soil moisture fork YL-69 standing upright (prongs pointing down -z, head at top). */
export function drawFork(k, cx, cy, zTip, { cls = '' } = {}) {
  const w = 20, t = 2.0;
  const x0 = cx - w / 2, y0 = cy - t / 2;
  // Two prongs: zTip .. zTip + 40, head: zTip + 40 .. zTip + 60
  const p1 = k.slab({ x: x0, y: y0, z: zTip, w: 5.5, d: t, h: 40 });
  const p2 = k.slab({ x: x0 + w - 5.5, y: y0, z: zTip, w: 5.5, d: t, h: 40 });
  const head = k.slab({ x: x0, y: y0, z: zTip + 40, w, d: t, h: 20, r: 0.6 });
  // Conductive traces etch on prongs
  const trace =
    k.face([[x0 + 1.4, y0 + t, zTip + 3], [x0 + 4.1, y0 + t, zTip + 3], [x0 + 4.1, y0 + t, zTip + 39], [x0 + 1.4, y0 + t, zTip + 39]]) +
    k.face([[x0 + w - 4.1, y0 + t, zTip + 3], [x0 + w - 1.4, y0 + t, zTip + 3], [x0 + w - 1.4, y0 + t, zTip + 39], [x0 + w - 4.1, y0 + t, zTip + 39]]);
  // 2 horizontal pins sticking toward +y at the top
  const pin1 = k.slab({ x: cx - 2.2, y: y0 + t, z: zTip + 54, w: 1.2, d: 7.5, h: 1.2 });
  const pin2 = k.slab({ x: cx + 1.0, y: y0 + t, z: zTip + 54, w: 1.2, d: 7.5, h: 1.2 });
  const out = solid(p1) + solid(p2) + solid(head) + `<path class="etch" d="${trace}"/>` + solid(pin1) + solid(pin2);
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Fork cap E5 (hood 24.4 x 15.2 x 20 mm + tapered cable nozzle 9 mm tall). */
export function drawForkCap(k, cx, cy, z0, { cls = '' } = {}) {
  const { w, d, h, nozzleH } = SENSORS.cap;
  const x0 = cx - w / 2, y0 = cy - d / 2;
  const body = k.slab({ x: x0, y: y0, z: z0, w, d, h, r: 1.8 });
  // Purge holes on front-left (+y) face
  const purge =
    k.ring('y', [cx - 6.5, y0 + d, z0 + h - 3.5], 1.3, 12) +
    k.ring('y', [cx + 6.5, y0 + d, z0 + h - 3.5], 1.3, 12);
  // Nozzle on top
  const ny = cy + 1.2;
  const noz1 = k.cylinder({ x: cx, y: ny, z: z0 + h, radius: 4.8, h: nozzleH * 0.55 });
  const noz2 = k.cylinder({ x: cx, y: ny, z: z0 + h + nozzleH * 0.55, radius: 3.8, h: nozzleH * 0.45 });
  const bore = k.ring('z', [cx, ny, z0 + h + nozzleH], 2.3, 14);
  const out =
    solid(body) +
    `<path class="edges" d="${purge}"/>` +
    solid(noz1) +
    solid(noz2) +
    `<path class="edges" d="${bore}"/>`;
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** DS18B20 waterproof stainless probe (lying along +x or upright). */
export function drawDS18B20(k, x0, cy, cz, { cls = '' } = {}) {
  const tube = cylX(k, x0, 50, cy, cz, 3.2, 16);
  const sleeve = cylX(k, x0 + 50, 12, cy, cz, 2.6, 14);
  // Cable routed orthogonally in world space
  const cable = k.pathOf(
    [
      [x0 + 62, cy, cz],
      [x0 + 76, cy, cz],
      [x0 + 76, cy - 16, cz],
      [x0 + 60, cy - 16, cz],
    ].map((p) => k.iso(...p)),
    false,
  );
  const out = `<path class="wire-bg" d="${cable}"/>` + tube + sleeve;
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

// =============================================================================
// PRINTED ENCLOSURE PARTS
// =============================================================================

/** Emisor Base E1 (battery=false, H=36) or E7 (battery=true, H=54), lying open-top on workbench.
 *  Box spans x: 0..156, y: 0..100, z: 0..H.
 *  Alero at y: -3.4..-0.4, z: 0..H+21.5 (behind box, painted BEFORE main body!).
 *  Left ear at x: -18..0 (painted BEFORE body), Right ear at x: 156..174 (painted AFTER body).
 */
export function drawEmisorBase(
  k,
  {
    z0 = 0,
    battery = false,
    clipId = 'emisor-cav',
    innerFn = null,
    cls = '',
    showPortLabels = true,
    portsFilled = {}, // { pH: true, ... } hides hole ring if covered
  } = {},
) {
  const L = EMISOR.L, W = EMISOR.W;
  const H = battery ? EMISOR.HBat : EMISOR.H;
  const rimW = EMISOR.rimW;

  // 1. Back ear (x = -18..0, y = 10..90, z = z0..z0+6) — behind main box!
  const earL = k.slab({ x: -18, y: 10, z: z0, w: 20, d: 80, h: 6, r: 4 });
  const earLDetail =
    k.ring('z', [-9, 22, z0 + 6], 2.75, 14) +
    k.ring('z', [-9, 78, z0 + 6], 2.75, 14) +
    k.quad(-11.2, 42, 4.4, 16, z0 + 6);

  // 2. Roof / alero behind y = 0 (y = -3.4..-0.4, z = z0..z0+H+21.5) — behind main box!
  const roofH = H + EMISOR.lidT + EMISOR.roofExt;
  const roof = k.slab({ x: 0, y: -3.4, z: z0, w: L, d: 3.2, h: roofH, r: 1 });
  // Gussets on the two ends of the roof
  const gLeft = k.face([
    [0, -0.2, z0 + H + EMISOR.lidT],
    [0, -0.2, z0 + roofH],
    [0, 14, z0 + roofH],
  ]);
  const gRight = k.face([
    [L, -0.2, z0 + H + EMISOR.lidT],
    [L, -0.2, z0 + roofH],
    [L, 14, z0 + roofH],
  ]);

  // 3. Main open box
  const box = k.openBox({ x: 0, y: 0, z: z0, w: L, d: W, h: H, wall: rimW, floor: EMISOR.floor });

  // Build interior features (posts, bosses, battery cradle, plus custom innerFn)
  const zFloor = z0 + EMISOR.floor;
  const innerSolids = [];

  // 4 corner M3 bosses (integrated into corners)
  for (const bx of [EMISOR.bossOff, L - EMISOR.bossOff]) {
    for (const by of [EMISOR.bossOff, W - EMISOR.bossOff]) {
      innerSolids.push({
        box: { x: bx - 4, y: by - 4, z: zFloor, w: 8, d: 8, h: H - EMISOR.floor },
        draw: () =>
          solid(k.cylinder({ x: bx, y: by, z: zFloor, radius: 4.0, h: H - EMISOR.floor })) +
          `<path class="edges" d="${k.ring('z', [bx, by, z0 + H], 1.4, 10)}"/>`,
      });
    }
  }

  // 4 plate bosses (short 3 mm in red, tall 21 mm columns in battery)
  const plateBossH = battery ? 21 : 3.2;
  for (const [px, py] of EMISOR.plate.screws) {
    innerSolids.push({
      box: { x: px - 4, y: py - 4, z: zFloor, w: 8, d: 8, h: plateBossH },
      draw: () =>
        solid(k.cylinder({ x: px, y: py, z: zFloor, radius: 4.0, h: plateBossH })) +
        `<path class="edges" d="${k.ring('z', [px, py, zFloor + plateBossH], 1.3, 10)}"/>`,
    });
  }

  // 4 TTGO tall standoffs/pads
  const zTTGO = z0 + (battery ? EMISOR.ttgoZBackBat : EMISOR.ttgoZBackRed);
  const [tcx, tcy] = EMISOR.ttgoC;
  const ttgoPosts = [
    [tcx + 29.67, tcy - 10.12, true],
    [tcx + 29.67, tcy + 12.03, true],
    [tcx - 27.0, tcy - 11.3, false],
    [tcx - 30.6, tcy + 11.3, false],
  ];
  for (const [tx, ty, threaded] of ttgoPosts) {
    innerSolids.push({
      box: { x: tx - 3.2, y: ty - 3.2, z: zFloor, w: 6.4, d: 6.4, h: zTTGO - zFloor },
      draw: () =>
        solid(k.cylinder({ x: tx, y: ty, z: zFloor, radius: threaded ? 3.2 : 2.6, h: zTTGO - zFloor })) +
        (threaded ? `<path class="edges" d="${k.ring('z', [tx, ty, zTTGO], 1.0, 10)}"/>` : ''),
    });
  }

  // Battery cradle rails & BMS outline if battery variant
  if (battery) {
    for (const yRail of [15.3, 37.5, 61.5]) {
      const hRail = 3.2;
      const dRail = yRail === 37.5 ? 3.0 : 1.4;
      innerSolids.push({
        box: { x: 34, y: yRail, z: zFloor, w: 66, d: dRail, h: hRail },
        draw: () => solid(k.slab({ x: 34, y: yRail, z: zFloor, w: 66, d: dRail, h: hRail })),
      });
    }
    const [bx, by] = EMISOR.bmsC;
    innerSolids.push({
      box: { x: bx - 10, y: by - 20, z: zFloor, w: 20, d: 40, h: 0.8 },
      draw: () => `<path class="etch" d="${k.quad(bx - 10, by - 20, 20, 40, zFloor)}"/>`,
    });
  }

  // Extra interior items (e.g., already-mounted plate, TTGO, batteries)
  if (innerFn) {
    const extras = innerFn(z0, zFloor, H);
    if (Array.isArray(extras)) innerSolids.push(...extras);
  }

  const sortedInner = depthSort(innerSolids, (it) => it.box).map((it) => it.draw()).join('');

  // Perimeter gasket groove etched on top of rim
  const groove = k.outline(3.25, 3.25, L - 6.5, W - 6.5, 3.5, z0 + H);

  // Port holes on left face (+y = W)
  let portRings = '';
  let portLabels = '';
  for (const p of EMISOR.ports) {
    const pz = z0 + (p.name === 'ANT' ? (battery ? p.z + 18 : p.z) : p.z);
    if (!portsFilled[p.name]) {
      portRings += k.ring('y', [p.x, W, pz], p.d / 2, 18);
      // subtle inner rim thickness echo
      portRings += k.ring('y', [p.x, W - 2.2, pz], p.d / 2 - 0.6, 16);
    }
    if (showPortLabels) {
      const lz = Math.min(z0 + H - 3.5, pz + p.d / 2 + 4.5);
      portLabels += `<text class="face-lbl" font-size="4.8" text-anchor="middle" transform="${k.onPlane('left', [p.x, W, lz])}">${p.name}</text>`;
    }
  }

  // 4. Right ear (x = L..L+18, y = 10..90, z = z0..z0+6) — in front of +x wall, painted AFTER body!
  const earR = k.slab({ x: L - 2, y: 10, z: z0, w: 20, d: 80, h: 6, r: 4 });
  const earRDetail =
    k.ring('z', [L + 9, 22, z0 + 6], 2.75, 14) +
    k.ring('z', [L + 9, 78, z0 + 6], 2.75, 14) +
    k.quad(L + 6.8, 42, 4.4, 16, z0 + 6);

  const defs = `<clipPath id="${clipId}"><path d="${box.rim}"/></clipPath>`;
  const body =
    solid(earL) +
    `<path class="edges" d="${earLDetail}"/>` +
    solid(roof) +
    `<path class="right" d="${gLeft}"/><path class="edges" d="${gLeft}"/>` +
    paintOpenBox(box, clipId, sortedInner) +
    `<path class="etch" d="${groove}"/>` +
    `<path class="right" d="${gRight}"/><path class="edges" d="${gRight}"/>` +
    `<path class="edges" d="${portRings}"/>` +
    portLabels +
    solid(earR) +
    `<path class="edges" d="${earRDetail}"/>`;

  return { defs, body: cls ? `<g class="${cls}">${body}</g>` : body, box, H };
}

/** Emisor Lid E2 right-side up (top exterior facing +z) with OLED window (evenodd + inner walls). */
export function drawEmisorLid(k, { z0 = 0, cls = '', withLens = false } = {}) {
  const L = EMISOR.L, W = EMISOR.W, t = EMISOR.lidT;
  const s = k.slab({ x: 0, y: 0, z: z0, w: L, d: W, h: t, r: EMISOR.rOut });
  const [wx, wy] = EMISOR.oledWinC;
  const [ww, wd] = EMISOR.oledWin;
  const hx = wx - ww / 2, hy = wy - wd / 2;

  const winOutline = k.quad(hx, hy, ww, wd, z0 + t);
  const winOuterChamfer = k.quad(hx - 1.5, hy - 1.5, ww + 3, wd + 3, z0 + t);
  const innerWalls = holeInnerWalls(k, hx, hy, ww, wd, z0, z0 + t);

  // Corner countersunk holes
  let holes = '';
  for (const bx of [EMISOR.bossOff, L - EMISOR.bossOff]) {
    for (const by of [EMISOR.bossOff, W - EMISOR.bossOff]) {
      holes += k.ring('z', [bx, by, z0 + t], 3.25, 14) + k.ring('z', [bx, by, z0 + t], 1.7, 10);
    }
  }
  // Etched branding lines (top-left of lid, representing debossed title)
  const etchLines =
    k.seg(k.iso(16, 18, z0 + t), k.iso(84, 18, z0 + t)) +
    k.seg(k.iso(16, 24, z0 + t), k.iso(68, 24, z0 + t)) +
    k.seg(k.iso(16, 34, z0 + t), k.iso(76, 34, z0 + t));

  const lensSheen = withLens
    ? `<path class="etch-fill" d="${k.quad(hx, hy, ww, wd, z0 + 1.5)}"/>` +
      `<path class="etch" d="${k.seg(k.iso(hx + 3, hy + 2, z0 + 1.5), k.iso(hx + 10, hy + wd - 2, z0 + 1.5)) + k.seg(k.iso(hx + 9, hy + 2, z0 + 1.5), k.iso(hx + 16, hy + wd - 2, z0 + 1.5))}"/>`
    : '';

  const out =
    `<path class="left" d="${s.left}"/><path class="right" d="${s.right}"/><path class="edges" d="${s.edges}"/>` +
    (withLens ? lensSheen : innerWalls) +
    `<path class="top" fill-rule="evenodd" d="${s.top} ${winOutline}"/>` +
    `<path class="etch" d="${winOuterChamfer}${etchLines}"/>` +
    `<path class="edges" d="${holes}"/>`;

  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Emisor Lid E2 flipped upside-down (inside face up, showing perimeter tongue + 31x20 lens pocket). */
export function drawEmisorLidInverted(k, { z0 = 0, cls = '' } = {}) {
  const L = EMISOR.L, W = EMISOR.W, t = EMISOR.lidT;
  const s = k.slab({ x: 0, y: 0, z: z0, w: L, d: W, h: t, r: EMISOR.rOut });
  // Flipped around X axis: y -> W - y
  const wx = EMISOR.oledWinC[0];
  const wy = W - EMISOR.oledWinC[1];
  const [ww, wd] = EMISOR.oledWin;
  const hx = wx - ww / 2, hy = wy - wd / 2;
  const px = wx - 15.5, py = wy - 10;

  const winOutline = k.quad(hx, hy, ww, wd, z0 + t);
  const pocketOutline = k.quad(px, py, 31, 20, z0 + t);
  const innerWalls = holeInnerWalls(k, hx, hy, ww, wd, z0, z0 + t);
  // Perimeter raised sealing tongue
  const tongueOut = k.outline(2.6, 2.6, L - 5.2, W - 5.2, 4.0, z0 + t + 1.0);
  const tongueIn = k.outline(4.0, 4.0, L - 8.0, W - 8.0, 3.0, z0 + t + 1.0);

  let holes = '';
  for (const bx of [EMISOR.bossOff, L - EMISOR.bossOff]) {
    for (const by of [EMISOR.bossOff, W - EMISOR.bossOff]) {
      holes += k.ring('z', [bx, by, z0 + t], 1.7, 10);
    }
  }

  const out =
    `<path class="left" d="${s.left}"/><path class="right" d="${s.right}"/><path class="edges" d="${s.edges}"/>` +
    innerWalls +
    `<path class="top" fill-rule="evenodd" d="${s.top} ${winOutline}"/>` +
    `<path class="edges" d="${pocketOutline}${holes}"/>` +
    `<path class="etch" d="${tongueOut}${tongueIn}"/>`;

  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Acrylic lens 30 x 19 x 2 mm with crisp glass sheen lines. */
export function drawAcrylicLens(k, cx, cy, z0, { cls = 'accent' } = {}) {
  const [w, d, h] = EMISOR.lens;
  const x0 = cx - w / 2, y0 = cy - d / 2;
  const s = k.slab({ x: x0, y: y0, z: z0, w, d, h });
  const sheen =
    k.seg(k.iso(x0 + 4, y0 + 2, z0 + h), k.iso(x0 + 13, y0 + d - 2, z0 + h)) +
    k.seg(k.iso(x0 + 10, y0 + 2, z0 + h), k.iso(x0 + 19, y0 + d - 2, z0 + h));
  return solid(s, `<path class="etch" d="${sheen}"/>`, cls);
}

/** TPU perimeter gasket E3 (151.5 x 95.5 x 2.4 mm band). */
export function drawGasket(k, { z0 = 0, cls = '' } = {}) {
  const band = 2.8; // slight visual band for crisp print readability
  const x0 = 2.25, y0 = 2.25, w = 151.5, d = 95.5, h = 2.4, r = 4.2;
  const outer = k.slab({ x: x0, y: y0, z: z0, w, d, h, r });
  const inPath = k.outline(x0 + band, y0 + band, w - 2 * band, d - 2 * band, Math.max(1, r - band), z0 + h);
  const innerWalls = holeInnerWalls(k, x0 + band, y0 + band, w - 2 * band, d - 2 * band, z0, z0 + h);
  const out =
    `<path class="left" d="${outer.left}"/><path class="right" d="${outer.right}"/><path class="edges" d="${outer.edges}"/>` +
    innerWalls +
    `<path class="top" fill-rule="evenodd" d="${outer.top} ${inPath}"/>`;
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Module plate E4 (red, with buck frame) or E8 (battery, with cable window instead of buck). */
export function drawModulePlate(k, { z0 = 0, battery = false, cls = '', withModules = false, modulesCls = '' } = {}) {
  const p = EMISOR.plate;
  const zT = z0 + p.t;
  const s = k.slab({ x: p.x, y: p.y, z: z0, w: p.w, d: p.d, h: p.t, r: 1.5 });

  // Lightening cutouts
  const cut1 = { x: EMISOR.perfC[0] - 27, y: EMISOR.perfC[1] - 8, w: 54, d: 16 };
  const cut2 = { x: 78 + 48 - 8, y: 50 - 17 - 18, w: 16, d: 36 };
  const cutBat = { x: EMISOR.buckC[0] - 20, y: EMISOR.buckC[1] - 8, w: 40, d: 18 };

  const holesPath =
    k.quad(cut1.x, cut1.y, cut1.w, cut1.d, zT) +
    ' ' +
    k.quad(cut2.x, cut2.y, cut2.w, cut2.d, zT) +
    (battery ? ' ' + k.quad(cutBat.x, cutBat.y, cutBat.w, cutBat.d, zT) : '');

  const innerWalls =
    holeInnerWalls(k, cut1.x, cut1.y, cut1.w, cut1.d, z0, zT) +
    holeInnerWalls(k, cut2.x, cut2.y, cut2.w, cut2.d, z0, zT) +
    (battery ? holeInnerWalls(k, cutBat.x, cutBat.y, cutBat.w, cutBat.d, z0, zT) : '');

  // Screw holes at 4 mounting points
  const screwHoles = p.screws.map(([sx, sy]) => k.ring('z', [sx, sy, zT], 2.2, 12)).join('');

  // Standoffs & frames on top of plate
  const topFeatures = [];
  if (!battery) {
    // Buck converter frame
    const [bx, by] = EMISOR.buckC;
    const fw = SENSORS.buck.w + 3.6, fd = SENSORS.buck.d + 3.6;
    topFeatures.push({
      box: { x: bx - fw / 2, y: by - fd / 2, z: zT, w: fw, d: fd, h: 1.6 },
      draw: () => {
        const fs = k.slab({ x: bx - fw / 2, y: by - fd / 2, z: zT, w: fw, d: fd, h: 1.6 });
        const inner = k.quad(bx - SENSORS.buck.w / 2, by - SENSORS.buck.d / 2, SENSORS.buck.w, SENSORS.buck.d, zT + 1.6);
        return (
          `<path class="left" d="${fs.left}"/><path class="right" d="${fs.right}"/><path class="edges" d="${fs.edges}"/>` +
          `<path class="top" fill-rule="evenodd" d="${fs.top} ${inner}"/>`
        );
      },
    });
  }
  // LM393 standoff + support
  const [lx, ly] = EMISOR.lm393C;
  topFeatures.push({
    box: { x: lx - 14.5, y: ly - 3, z: zT, w: 6, d: 6, h: 4 },
    draw: () => solid(k.cylinder({ x: lx - 11.5, y: ly, z: zT, radius: 2.8, h: 4 })),
  });
  topFeatures.push({
    box: { x: lx + 6.5, y: ly - 6, z: zT, w: 3, d: 12, h: 4 },
    draw: () => solid(k.slab({ x: lx + 6.5, y: ly - 6, z: zT, w: 3, d: 12, h: 4 })),
  });
  // 4 perfboard standoffs
  const [px, py] = EMISOR.perfC;
  for (const dx of [-33, 33]) {
    for (const dy of [-13, 13]) {
      topFeatures.push({
        box: { x: px + dx - 2.6, y: py + dy - 2.6, z: zT, w: 5.2, d: 5.2, h: 4 },
        draw: () => solid(k.cylinder({ x: px + dx, y: py + dy, z: zT, radius: 2.6, h: 4 })),
      });
    }
  }

  let plateMarkup =
    `<path class="left" d="${s.left}"/><path class="right" d="${s.right}"/><path class="edges" d="${s.edges}"/>` +
    innerWalls +
    `<path class="top" fill-rule="evenodd" d="${s.top} ${holesPath}"/>` +
    `<path class="edges" d="${screwHoles}"/>` +
    depthSort(topFeatures, (it) => it.box).map((it) => it.draw()).join('');

  if (cls) plateMarkup = `<g class="${cls}">${plateMarkup}</g>`;

  if (!withModules) return plateMarkup;

  // Draw mounted electronics on top of the standoffs (sorted back-to-front!)
  const modList = [
    ...(battery
      ? []
      : [{
          box: { x: EMISOR.buckC[0] - 22, y: EMISOR.buckC[1] - 11, z: zT + 1, w: 44, d: 22, h: 12 },
          draw: () => drawBuck(k, EMISOR.buckC[0], EMISOR.buckC[1], zT + 1.0, { cls: modulesCls }),
        }]),
    {
      box: { x: EMISOR.lm393C[0] - 16, y: EMISOR.lm393C[1] - 7, z: zT + 4, w: 32, d: 14, h: 9 },
      draw: () => drawLM393(k, EMISOR.lm393C[0], EMISOR.lm393C[1], zT + 4.0, { cls: modulesCls }),
    },
    {
      box: { x: EMISOR.perfC[0] - 35, y: EMISOR.perfC[1] - 15, z: zT + 4, w: 70, d: 30, h: 11 },
      draw: () => drawPerfboard(k, EMISOR.perfC[0], EMISOR.perfC[1], zT + 4.0, { cls: modulesCls }),
    },
  ];

  return plateMarkup + depthSort(modList, (it) => it.box).map((it) => it.draw()).join('');
}

// =============================================================================
// RECEPTOR PARTS
// =============================================================================

/** Receptor Base R1 lying open-top: x: 0..80.8, y: 0..41.6, z: 0..20. */
export function drawReceptorBase(
  k,
  { z0 = 0, clipId = 'rec-cav', innerFn = null, cls = '', showFaceLabels = true } = {},
) {
  const { L, W, H, wall, floor } = RECEPTOR;
  const box = k.openBox({ x: 0, y: 0, z: z0, w: L, d: W, h: H, wall, floor });
  const zFloor = z0 + floor;

  const innerSolids = [];
  // 3 corner M3 bosses
  for (const [bx, by] of RECEPTOR.bosses) {
    innerSolids.push({
      box: { x: bx - 3.6, y: by - 3.6, z: zFloor, w: 7.2, d: 7.2, h: H - floor },
      draw: () =>
        solid(k.cylinder({ x: bx, y: by, z: zFloor, radius: 3.6, h: H - floor })) +
        `<path class="edges" d="${k.ring('z', [bx, by, z0 + H], 1.3, 10)}"/>`,
    });
  }
  // TTGO standoffs (2 threaded on left end, 2 pads on right USB end)
  const [tcx, tcy] = RECEPTOR.ttgoC;
  const zTTGO = z0 + RECEPTOR.ttgoZBack;
  for (const [tx, ty, thr] of [
    [tcx - 29.67, tcy + 10.12, true],
    [tcx - 29.67, tcy - 12.03, true],
    [tcx + 28.3, tcy + 11.3, false],
    [tcx + 28.3, tcy - 11.3, false],
  ]) {
    innerSolids.push({
      box: { x: tx - 3, y: ty - 3, z: zFloor, w: 6, d: 6, h: zTTGO - zFloor },
      draw: () => solid(k.cylinder({ x: tx, y: ty, z: zFloor, radius: thr ? 3.0 : 2.2, h: zTTGO - zFloor })),
    });
  }
  // Vent slots etched on floor
  for (const vx of [28, 36, 44, 52]) {
    innerSolids.push({
      box: { x: vx, y: 12, z: zFloor, w: 2, d: 10, h: 0.1 },
      draw: () => `<path class="etch" d="${k.quad(vx, 12, 2, 10, zFloor)}"/>`,
    });
  }

  if (innerFn) {
    const extras = innerFn(z0, zFloor, H);
    if (Array.isArray(extras)) innerSolids.push(...extras);
  }
  const sortedInner = depthSort(innerSolids, (it) => it.box).map((it) => it.draw()).join('');

  // Right face (+x = L): USB + microSD cutout
  const usbCut = k.face([
    [L, 12, z0 + 9],
    [L, 31, z0 + 9],
    [L, 31, z0 + H],
    [L, 12, z0 + H],
  ]);
  // Left face (+y = W): ON/OFF slot + RST pinhole
  const swCut = k.face([
    [54, W, z0 + 9],
    [65, W, z0 + 9],
    [65, W, z0 + 14.5],
    [54, W, z0 + 14.5],
  ]);
  const rstHole = k.ring('y', [46, W, z0 + 12], 1.7, 12);

  const faceLabels = showFaceLabels
    ? `<text class="face-lbl" font-size="4.4" text-anchor="middle" transform="${k.onPlane('right', [L, 21.5, z0 + 5.5])}">USB/SD</text>` +
      `<text class="face-lbl" font-size="4.0" text-anchor="middle" transform="${k.onPlane('left', [59.5, W, z0 + 5.5])}">ON/OFF</text>` +
      `<text class="face-lbl" font-size="4.0" text-anchor="middle" transform="${k.onPlane('left', [38, W, z0 + 11])}">RST</text>`
    : '';

  const defs = `<clipPath id="${clipId}"><path d="${box.rim}"/></clipPath>`;
  const body =
    paintOpenBox(box, clipId, sortedInner) +
    `<path class="etch-fill" d="${usbCut}${swCut}"/>` +
    `<path class="edges" d="${rstHole}"/>` +
    faceLabels;

  return { defs, body: cls ? `<g class="${cls}">${body}</g>` : body, box };
}

/** Receptor Lid R2 (80.8 x 41.6 x 2.5 mm) with OLED window & 3 countersunk screw holes. */
export function drawReceptorLid(k, { z0 = 0, cls = '' } = {}) {
  const { L, W, lidT } = RECEPTOR;
  const s = k.slab({ x: 0, y: 0, z: z0, w: L, d: W, h: lidT, r: RECEPTOR.rOut });
  const [wx, wy] = RECEPTOR.oledWinC;
  const [ww, wd] = RECEPTOR.oledWin;
  const hx = wx - ww / 2, hy = wy - wd / 2;
  const winOutline = k.quad(hx, hy, ww, wd, z0 + lidT);
  const innerWalls = holeInnerWalls(k, hx, hy, ww, wd, z0, z0 + lidT);

  let holes = '';
  for (const [bx, by] of RECEPTOR.bosses) {
    holes += k.ring('z', [bx, by, z0 + lidT], 3.1, 12) + k.ring('z', [bx, by, z0 + lidT], 1.7, 10);
  }
  const etch =
    k.seg(k.iso(13, 30, z0 + lidT), k.iso(58, 30, z0 + lidT)) +
    k.seg(k.iso(13, 35, z0 + lidT), k.iso(46, 35, z0 + lidT));

  const out =
    `<path class="left" d="${s.left}"/><path class="right" d="${s.right}"/><path class="edges" d="${s.edges}"/>` +
    innerWalls +
    `<path class="top" fill-rule="evenodd" d="${s.top} ${winOutline}"/>` +
    `<path class="etch" d="${etch}"/>` +
    `<path class="edges" d="${holes}"/>`;
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Receptor Desk Stand R3 (or Battery Lid-Stand R5 when battery=true).
 *  Origin: x: 0..105.8, y: 0..62 (or 66), z: z0..z0+33.
 *  Box sits facing +y (viewer looks at OLED on front-left face!), tilted back 12 deg toward -y!
 */
export function drawReceptorStand(k, { x0 = 0, y0 = 0, z0 = 0, battery = false, cls = '' } = {}) {
  const st = RECEPTOR.stand;
  const L = st.L;
  const W = battery ? st.Wbat : st.W;
  const base = k.slab({ x: x0, y: y0, z: z0, w: L, d: W, h: st.baseT, r: 5.5 });

  // Channel centered along X: x = x0 + (L - chLen)/2 .. + chLen
  const cx0 = x0 + (L - st.chLen) / 2;
  const cx1 = cx0 + st.chLen;
  // Tilted back 12 deg toward -y (so front lip is higher in +y, backrest leans toward -y)
  const rad = (st.tiltDeg * Math.PI) / 180;
  const c = Math.cos(rad), s = Math.sin(rad);
  // Base of channel near front-middle (yFront = y0 + W - 12, zBase = z0 + st.baseT)
  const yRef = y0 + W - 12;
  const zRef = z0 + st.baseT;
  // Local channel coords (u = toward -y back, v = perpendicular up) -> world (y, z):
  // Front wall at u = 0..2.6, floor u = 0..28.3, back wall u = 25.7..28.3
  const ptYZ = (u, v) => [yRef - u * c - v * s, zRef - u * s + v * c];
  // Wait: tilting top backward (-y) lifts the FRONT lip and lowers the back, OR keeps bottom flat on wedge!
  // Let's keep the channel sitting cleanly on z = zRef with front lip at yRef, leaning back (-y):
  const ptTilt = (u, v) => [yRef - u * c - v * s, zRef + u * s + v * c];
  // Check: at u=0 (front), v=0 -> (yRef, zRef). At u=28 (back), v=0 -> (yRef-27.4, zRef+5.8).
  // Moving up along backrest (v > 0) shifts y toward -y (leaning back 12 deg!). Perfect!

  // Rear backrest wall (drawn behind channel floor)
  const b0 = ptTilt(25.5, 0), b1 = ptTilt(28.3, 0), b2 = ptTilt(28.3, 28), b3 = ptTilt(25.5, 28);
  // Wedge under floor down to zRef
  const wBack = ptTilt(28.3, 0);
  // Front lip wall (drawn AFTER receptor when seated, or right here for standalone stand)
  const f0 = ptTilt(0, 0), f1 = ptTilt(2.6, 0), f2 = ptTilt(2.6, 7.5), f3 = ptTilt(0, 7.5);

  const extrudeX = (polyYZ) => {
    const rightFace = k.face(polyYZ.map(([y, z]) => [cx1, y, z]));
    let topFaces = '', leftFaces = '', edges = '';
    for (let i = 0; i < polyYZ.length; i++) {
      const [ay, az] = polyYZ[i];
      const [by, bz] = polyYZ[(i + 1) % polyYZ.length];
      // Check visible side along x
      const ny = bz - az; // normal in y
      const nz = ay - by; // normal in z
      // Wait: determine orientation by signed area
      const f = k.face([
        [cx0, ay, az],
        [cx1, ay, az],
        [cx1, by, bz],
        [cx0, by, bz],
      ]);
      if (nz > 0.2) topFaces += f;
      else if (ny > 0.2) leftFaces += f;
    }
    // Crisp edges on visible silhouette
    const p0s = polyYZ.map(([y, z]) => k.iso(cx0, y, z));
    const p1s = polyYZ.map(([y, z]) => k.iso(cx1, y, z));
    edges += k.pathOf(p1s, true);
    for (let i = 0; i < polyYZ.length; i++) {
      edges += k.seg(p0s[i], p1s[i]);
    }
    return { leftFaces, rightFace, topFaces, edges };
  };

  // Build clean back part and front lip separately so we can sandwich the upright receptor between them!
  const drawBack = () => {
    // Backrest + floor + wedge
    const backTop = k.face([[cx0, b3[0], b3[1]], [cx1, b3[0], b3[1]], [cx1, b2[0], b2[1]], [cx0, b2[0], b2[1]]]);
    const backFront = k.face([[cx0, b0[0], b0[1]], [cx1, b0[0], b0[1]], [cx1, b3[0], b3[1]], [cx0, b3[0], b3[1]]]);
    const floorTop = k.face([[cx0, f1[0], f1[1] + 2.4], [cx1, f1[0], f1[1] + 2.4], [cx1, b0[0], b0[1] + 2.4], [cx0, b0[0], b0[1] + 2.4]]);
    const backRight = k.face([[cx1, f0[0], zRef], [cx1, wBack[0], zRef], [cx1, b2[0], b2[1]], [cx1, b3[0], b3[1]], [cx1, b0[0], b0[1] + 2.4], [cx1, f1[0], f1[1] + 2.4], [cx1, f1[0], f1[1]]]);
    const backEdges =
      k.seg(k.iso(cx0, b2[0], b2[1]), k.iso(cx1, b2[0], b2[1])) +
      k.seg(k.iso(cx0, b3[0], b3[1]), k.iso(cx1, b3[0], b3[1])) +
      k.seg(k.iso(cx0, b2[0], b2[1]), k.iso(cx0, b3[0], b3[1])) +
      k.seg(k.iso(cx0, b3[0], b3[1]), k.iso(cx0, b0[0], b0[1] + 2.4)) +
      k.seg(k.iso(cx0, b0[0], b0[1] + 2.4), k.iso(cx1, b0[0], b0[1] + 2.4)) +
      k.seg(k.iso(cx0, b0[0], b0[1] + 2.4), k.iso(cx0, f1[0], f1[1] + 2.4)) +
      k.seg(k.iso(cx0, wBack[0], zRef), k.iso(cx0, b2[0], b2[1]));

    let extra = '';
    if (battery) {
      // 4 countersunk M3 holes on base corners + JST cable hole on right (+x)
      for (const hx of [x0 + 6, x0 + L - 6]) {
        for (const hy of [y0 + 6, y0 + W - 6]) {
          extra += k.ring('z', [hx, hy, z0 + st.baseT], 2.8, 12);
        }
      }
      extra += k.ring('z', [x0 + L - 6.5, y0 + W / 2, z0 + st.baseT], 3.2, 14);
    }

    const res =
      solid(base) +
      (extra ? `<path class="edges" d="${extra}"/>` : '') +
      `<path class="left" d="${backFront}"/>` +
      `<path class="top" d="${floorTop}"/>` +
      `<path class="top" d="${backTop}"/>` +
      `<path class="right" d="${backRight}"/>` +
      `<path class="edges" d="${backEdges}${backRight}"/>`;
    return cls ? `<g class="${cls}">${res}</g>` : res;
  };

  const drawFrontLip = () => {
    const lipFront = k.face([[cx0, f0[0], zRef], [cx1, f0[0], zRef], [cx1, f3[0], f3[1]], [cx0, f3[0], f3[1]]]);
    const lipTop = k.face([[cx0, f3[0], f3[1]], [cx1, f3[0], f3[1]], [cx1, f2[0], f2[1]], [cx0, f2[0], f2[1]]]);
    const lipRight = k.face([[cx1, f0[0], zRef], [cx1, f1[0], zRef], [cx1, f2[0], f2[1]], [cx1, f3[0], f3[1]]]);
    const lipEdges =
      k.seg(k.iso(cx0, f0[0], zRef), k.iso(cx1, f0[0], zRef)) +
      k.seg(k.iso(cx0, f0[0], zRef), k.iso(cx0, f3[0], f3[1]));
    const res =
      `<path class="left" d="${lipFront}"/>` +
      `<path class="right" d="${lipRight}"/>` +
      `<path class="edges" d="${lipEdges}${lipRight}"/>` +
      `<path class="top" d="${lipTop}"/>`;
    return cls ? `<g class="${cls}">${res}</g>` : res;
  };

  return { drawBack, drawFrontLip, ptTilt, cx0, cx1, yRef, zRef };
}

/** Assembled Receptor standing upright (front lid facing +y viewer, antenna straight up +z).
 *  Optional slight backward tilt isn't needed for orthogonal crispness or can sit neatly in stand!
 *  Footprint: x0..x0+80.8, y0..y0+22.5, z0..z0+41.6 (+ antenna 46 mm above z0+41.6).
 */
export function drawReceptorUpright(k, x0, y0, z0, { withAntenna = true, cls = '' } = {}) {
  const L = RECEPTOR.L; // 80.8
  const D = RECEPTOR.H + RECEPTOR.lidT; // 22.5
  const H = RECEPTOR.W; // 41.6

  const body = k.slab({ x: x0, y: y0, z: z0, w: L, d: D, h: H, r: 2.0 });
  // Lid seam line around left & right faces at y = y0 + RECEPTOR.H
  const seamY = y0 + RECEPTOR.H;
  const seam =
    k.seg(k.iso(x0 + L, seamY, z0), k.iso(x0 + L, seamY, z0 + H)) +
    k.seg(k.iso(x0, seamY, z0 + H), k.iso(x0 + L, seamY, z0 + H));

  // Front face (+y = y0 + D): OLED window + 3 screw rings + etched text lines
  const fy = y0 + D;
  const wx = x0 + RECEPTOR.oledWinC[0] - 12.5;
  const wz = z0 + (H - RECEPTOR.oledWinC[1]) - 7;
  const oledFace = k.face([
    [wx, fy, wz],
    [wx + 25, fy, wz],
    [wx + 25, fy, wz + 14],
    [wx, fy, wz + 14],
  ]);
  const oledText =
    k.seg(k.iso(wx + 3, fy, wz + 10.5), k.iso(wx + 19, fy, wz + 10.5)) +
    k.seg(k.iso(wx + 3, fy, wz + 7.0), k.iso(wx + 15, fy, wz + 7.0)) +
    k.seg(k.iso(wx + 3, fy, wz + 3.5), k.iso(wx + 21, fy, wz + 3.5));

  let screws = '';
  for (const [bx, by] of RECEPTOR.bosses) {
    screws += k.ring('y', [x0 + bx, fy, z0 + (H - by)], 2.2, 12);
  }
  const lidEtch =
    k.seg(k.iso(x0 + 13, fy, z0 + 10), k.iso(x0 + 54, fy, z0 + 10)) +
    k.seg(k.iso(x0 + 13, fy, z0 + 6), k.iso(x0 + 42, fy, z0 + 6));

  // Right face (+x = x0 + L): micro-USB + microSD cutout
  const usbSlot = k.face([
    [x0 + L, y0 + 9, z0 + 11],
    [x0 + L, y0 + 19, z0 + 11],
    [x0 + L, y0 + 19, z0 + 30],
    [x0 + L, y0 + 9, z0 + 30],
  ]);

  // Antenna sticking straight up from top (+z)
  const ant = withAntenna ? drawAntenna(k, x0 + RECEPTOR.antX, y0 + RECEPTOR.antZ, z0 + H, { dir: '+z', len: 46 }) : '';

  const out =
    solid(body) +
    `<path class="etch" d="${seam}${lidEtch}"/>` +
    `<path class="etch-fill" d="${oledFace}${usbSlot}"/>` +
    `<path class="etch" d="${oledText}"/>` +
    `<path class="edges" d="${screws}"/>` +
    ant;
  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Assembled Emisor standing upright (front lid facing +y viewer, alero at top +z, glands & antenna hanging -z).
 *  Footprint: x0..x0+156, y0..y0+39.5, z0..z0+100.
 */
export function drawEmisorUpright(k, x0, y0, z0, { cls = '', withGlands = true, withAntenna = true } = {}) {
  const L = EMISOR.L; // 156
  const D = EMISOR.H + EMISOR.lidT; // 39.5
  const H = EMISOR.W; // 100

  // Hanging glands & antenna BELOW z0 (drawn BEFORE main box so box overlaps their top!)
  let below = '';
  for (const p of EMISOR.ports) {
    const px = x0 + p.x;
    const py = y0 + p.z;
    if (p.kind === 'ANT' && withAntenna) {
      below += drawAntenna(k, px, py, z0, { dir: '-z', len: 48 });
    } else if (p.kind !== 'ANT' && withGlands) {
      const g = SENSORS.glands[p.kind];
      const hBoot = 10;
      const zEnd = z0 - g.flangeH - g.domeH - hBoot;
      below +=
        solid(k.cylinder({ x: px, y: py, z: zEnd, radius: g.domeD * 0.28, h: hBoot })) +
        solid(k.cylinder({ x: px, y: py, z: zEnd + hBoot, radius: g.domeD * 0.42, h: g.domeH * 0.48 })) +
        solid(k.cylinder({ x: px, y: py, z: zEnd + hBoot + g.domeH * 0.48, radius: g.domeD / 2, h: g.domeH * 0.52 })) +
        solid(k.cylinder({ x: px, y: py, z: z0 - g.flangeH, radius: g.hexAF / 2, h: g.flangeH }));
    }
  }

  // Left ear (behind x0)
  const earL = k.slab({ x: x0 - 18, y: y0, z: z0 + 10, w: 20, d: 6, h: 80, r: 2 });
  const earLHoles =
    k.ring('y', [x0 - 9, y0 + 6, z0 + 22], 2.75, 12) +
    k.ring('y', [x0 - 9, y0 + 6, z0 + 78], 2.75, 12);

  // Main body
  const body = k.slab({ x: x0, y: y0, z: z0, w: L, d: D, h: H, r: 3 });
  const seamY = y0 + EMISOR.H;
  const seam =
    k.seg(k.iso(x0 + L, seamY, z0), k.iso(x0 + L, seamY, z0 + H)) +
    k.seg(k.iso(x0, seamY, z0 + H), k.iso(x0 + L, seamY, z0 + H));

  // Front face (+y = y0 + D): OLED window (bottom-right), 4 screws, etched header
  const fy = y0 + D;
  const wx = x0 + EMISOR.oledWinC[0] - 12.5;
  const wz = z0 + (H - EMISOR.oledWinC[1]) - 7;
  const oledFace = k.face([
    [wx, fy, wz],
    [wx + 25, fy, wz],
    [wx + 25, fy, wz + 14],
    [wx, fy, wz + 14],
  ]);
  const oledText =
    k.seg(k.iso(wx + 3, fy, wz + 10.5), k.iso(wx + 19, fy, wz + 10.5)) +
    k.seg(k.iso(wx + 3, fy, wz + 7.0), k.iso(wx + 15, fy, wz + 7.0)) +
    k.seg(k.iso(wx + 3, fy, wz + 3.5), k.iso(wx + 21, fy, wz + 3.5));

  let screws = '';
  for (const bx of [EMISOR.bossOff, L - EMISOR.bossOff]) {
    for (const bz of [EMISOR.bossOff, H - EMISOR.bossOff]) {
      screws += k.ring('y', [x0 + bx, fy, z0 + bz], 2.6, 12);
    }
  }
  const lidEtch =
    k.seg(k.iso(x0 + 16, fy, z0 + 80), k.iso(x0 + 88, fy, z0 + 80)) +
    k.seg(k.iso(x0 + 16, fy, z0 + 73), k.iso(x0 + 72, fy, z0 + 73)) +
    k.seg(k.iso(x0 + 16, fy, z0 + 63), k.iso(x0 + 78, fy, z0 + 63));

  // Right ear (in front of x0 + L)
  const earR = k.slab({ x: x0 + L - 2, y: y0, z: z0 + 10, w: 20, d: 6, h: 80, r: 2 });
  const earRHoles =
    k.ring('y', [x0 + L + 9, y0 + 6, z0 + 22], 2.75, 12) +
    k.ring('y', [x0 + L + 9, y0 + 6, z0 + 78], 2.75, 12);

  // Overhanging alero / rain roof on top (z = z0 + H .. z0 + H + 3.2, y = y0 .. y0 + D + 18)
  const roof = k.slab({ x: x0, y: y0, z: z0 + H + 0.4, w: L, d: D + EMISOR.roofExt, h: EMISOR.roofT, r: 1.5 });
  const gRight = k.face([
    [x0 + L, fy + 0.2, z0 + H + 0.4],
    [x0 + L, fy + EMISOR.roofExt, z0 + H + 0.4],
    [x0 + L, fy + 0.2, z0 + H - 14],
  ]);

  const out =
    below +
    solid(earL) +
    `<path class="edges" d="${earLHoles}"/>` +
    solid(body) +
    `<path class="etch" d="${seam}${lidEtch}"/>` +
    `<path class="etch-fill" d="${oledFace}"/>` +
    `<path class="etch" d="${oledText}"/>` +
    `<path class="edges" d="${screws}"/>` +
    `<path class="right" d="${gRight}"/><path class="edges" d="${gRight}"/>` +
    solid(earR) +
    `<path class="edges" d="${earRHoles}"/>` +
    solid(roof);

  return cls ? `<g class="${cls}">${out}</g>` : out;
}

/** Receptor Battery Compartment R4 (105.8 x 66 x 23.4 mm open box with cradle & 4 bosses). */
export function drawReceptorBattBox(k, { x0 = 0, y0 = 0, z0 = 0, clipId = 'rbatt-cav', innerFn = null, cls = '' } = {}) {
  const { L, W, H, wall, floor } = RECEPTOR.battBox;
  const box = k.openBox({ x: x0, y: y0, z: z0, w: L, d: W, h: H, wall, floor });
  const zF = z0 + floor;

  const innerSolids = [];
  for (const bx of [x0 + 6, x0 + L - 6]) {
    for (const by of [y0 + 6, y0 + W - 6]) {
      innerSolids.push({
        box: { x: bx - 3.6, y: by - 3.6, z: zF, w: 7.2, d: 7.2, h: H - floor },
        draw: () =>
          solid(k.cylinder({ x: bx, y: by, z: zF, radius: 3.6, h: H - floor })) +
          `<path class="edges" d="${k.ring('z', [bx, by, z0 + H], 1.3, 10)}"/>`,
      });
    }
  }
  // Cradle dividers
  const hx = x0 + 4.5;
  for (const yr of [y0 + 9.5, y0 + 31.5, y0 + 55.5]) {
    innerSolids.push({
      box: { x: hx + 6, y: yr, z: zF, w: 66, d: yr === y0 + 31.5 ? 3 : 1.4, h: 3.2 },
      draw: () => solid(k.slab({ x: hx + 6, y: yr, z: zF, w: 66, d: yr === y0 + 31.5 ? 3 : 1.4, h: 3.2 })),
    });
  }
  if (innerFn) {
    const extras = innerFn(z0, zF, H);
    if (Array.isArray(extras)) innerSolids.push(...extras);
  }
  const sortedInner = depthSort(innerSolids, (it) => it.box).map((it) => it.draw()).join('');
  const defs = `<clipPath id="${clipId}"><path d="${box.rim}"/></clipPath>`;
  const body = paintOpenBox(box, clipId, sortedInner, cls);
  return { defs, body, box };
}
