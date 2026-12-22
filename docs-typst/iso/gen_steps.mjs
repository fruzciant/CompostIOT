/**
 * Generates all 25 isometric assembly step, exploded, and finished-product SVGs
 * into docs-typst/assets/iso/.
 *
 * Visual rule (from /isometric-technical-drawing):
 *   - Already-mounted parts: neutral greyscale line art (surface / 4% / 9% / 38% ink)
 *   - Part(s) & fasteners installed in this step: accent green (#15613B)
 *   - Insertion paths: dashed accent guide lines along world axes
 *   - Exploded views: stacked along z with a clean right-hand label column
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createIso, depthSort, fit } from './isometric.js';
import { EMISOR, RECEPTOR, SENSORS, TTGO } from './dims.js';
import {
  drawAcrylicLens,
  drawAntenna,
  drawBlankPlug,
  drawBMS,
  drawBuck,
  drawEmisorBase,
  drawEmisorLid,
  drawEmisorLidInverted,
  drawEmisorUpright,
  drawFork,
  drawForkCap,
  drawGasket,
  drawGlandY,
  drawHolder18650,
  drawLM393,
  drawModulePlate,
  drawPerfboard,
  drawReceptorBase,
  drawReceptorBattBox,
  drawReceptorLid,
  drawReceptorStand,
  drawReceptorUpright,
  drawTTGO,
} from './parts.js';
import { axisGuide, layoutSideLabels, layoutTopLabels, screwZ, solid, svgDoc } from './style.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(__dirname, '../assets/iso');
fs.mkdirSync(OUT, { recursive: true });

function save(name, svg) {
  fs.writeFileSync(path.join(OUT, `${name}.svg`), svg);
}

/** Helper: draw all 4 glands on emisor bottom wall (y = 100), optionally offset outward by dy. */
function drawEmisorGlands(k, z0, { dy = 0, cls = '', showNut = false, skipPH = false, skip12V = false } = {}) {
  let out = '';
  for (const p of EMISOR.ports) {
    if (p.kind === 'ANT') continue;
    if (p.name === 'pH' && skipPH) continue;
    if (p.name === '12V' && skip12V) continue;
    out += drawGlandY(k, p.x, EMISOR.W + dy, z0 + p.z, p.kind, { cls, showNut });
  }
  return out;
}

/** Helper: interior mounted plate + modules item for emisor base. */
function mountedPlateItem(k, z0, battery = false) {
  const zP = z0 + (battery ? EMISOR.plate.zBat : EMISOR.plate.zRed);
  return {
    box: { x: EMISOR.plate.x, y: EMISOR.plate.y, z: zP, w: EMISOR.plate.w, d: EMISOR.plate.d, h: 16 },
    draw: () => drawModulePlate(k, { z0: zP, battery, withModules: true }),
  };
}

/** Helper: interior mounted TTGO item for emisor base. */
function mountedTTGOItem(k, z0, battery = false) {
  const [tcx, tcy] = EMISOR.ttgoC;
  const zT = z0 + (battery ? EMISOR.ttgoZBackBat : EMISOR.ttgoZBackRed);
  return {
    box: { x: tcx - 33, y: tcy - 14, z: zT, w: 66, d: 28, h: 5 },
    draw: () => drawTTGO(k, tcx, tcy, zT, { smaSide: '+y' }),
  };
}

/** Helper: interior mounted 2x 18650 + BMS items for E7 battery base. */
function mountedBatteriesItems(k, z0) {
  const zF = z0 + EMISOR.floor;
  const [bx, by] = EMISOR.bmsC;
  return [
    ...EMISOR.holders.map((h) => ({
      box: { x: h.x, y: h.y, z: zF, w: h.w, d: h.d, h: h.h },
      draw: () => drawHolder18650(k, h.x, h.y, zF),
    })),
    {
      box: { x: bx - 7, y: by - 17, z: zF, w: 14, d: 34, h: 5 },
      draw: () => drawBMS(k, bx, by, zF),
    },
  ];
}

// =============================================================================
// 1. PASO CAPUCHÓN (Parte 4)
// =============================================================================
{
  const boxes = [
    { x: -16, y: -12, z: 0, w: 32, d: 24, h: 128 },
  ];
  const labelColW = 148;
  const f = fit(boxes, { width: 200, pad: 14 });
  const k = createIso({ scale: f.scale, origin: f.origin });

  const fork = drawFork(k, 0, 0, 0);
  // Cable coming out from top of pins through the cap
  const cableLow = `<path class="wire-bg" d="${k.pathOf([[0, 3, 56], [0, 1.2, 84]].map((p) => k.iso(...p)), false)}"/>`;
  const cap = drawForkCap(k, 0, 0, 82, { cls: 'accent' });
  const cableHigh = `<path class="wire-bg" d="${k.pathOf([[0, 1.2, 111], [0, 1.2, 128]].map((p) => k.iso(...p)), false)}"/>`;
  const guide = axisGuide(k, [15, 0, 92], [15, 0, 62]);

  const colX = f.width + 6;
  const labels = layoutSideLabels(
    k,
    [
      { pt: [0, 1.2, 120], name: 'Cable 2 hilos', value: 'pasa antes de soldar' },
      { pt: [12, 0, 92], name: 'Capuchón E5', value: 'rellenar con silicona', accent: true },
      { pt: [10, 0, 36], name: 'Horquilla YL-69', value: 'puntas libres' },
    ],
    colX,
    f.height,
  );

  save('paso_capuchon', svgDoc({ width: f.width + labelColW, height: f.height, body: fork + cableLow + cap + cableHigh + guide + labels }));
}

// =============================================================================
// 2. DESPIECE EMISOR (Exploded view along z, side column labels)
// =============================================================================
{
  const zBase = 0;
  const zPlate = 72;
  const zTTGO = 124;
  const zGasket = 160;
  const zLens = 186;
  const zLid = 212;

  const boxes = [
    { x: -18, y: -4, z: zBase, w: 192, d: 152, h: 58 }, // base + glands + antenna
    { x: 0, y: 0, z: zLid, w: 156, d: 100, h: 12 }, // lid
  ];
  const labelColW = 154;
  const f = fit(boxes, { width: 385, pad: 14 });
  const k = createIso({ scale: f.scale, origin: f.origin });

  const base = drawEmisorBase(k, { z0: zBase, clipId: 'exp-em', showPortLabels: true });
  const glands = drawEmisorGlands(k, zBase, { dy: 0 });
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');
  const ant = drawAntenna(k, antP.x, EMISOR.W + 8, zBase + antP.z, { dir: '+y', len: 42 });
  const antGuide = axisGuide(k, [antP.x, EMISOR.W + 7, zBase + antP.z], [antP.x, EMISOR.W, zBase + antP.z]);

  // Vertical corner alignment guides
  const guides =
    axisGuide(k, [EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zLid], [EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zBase + EMISOR.H], false) +
    axisGuide(k, [EMISOR.L - EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zLid], [EMISOR.L - EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zBase + EMISOR.H], false);

  const plate = drawModulePlate(k, { z0: zPlate, withModules: true });
  const ttgo = drawTTGO(k, EMISOR.ttgoC[0], EMISOR.ttgoC[1], zTTGO, { smaSide: '+y' });
  const gasket = drawGasket(k, { z0: zGasket, cls: 'accent' });
  const lens = drawAcrylicLens(k, EMISOR.oledWinC[0], EMISOR.oledWinC[1], zLens, { cls: 'accent' });
  const lid = drawEmisorLid(k, { z0: zLid });

  const colX = f.width + 6;
  const labels = layoutSideLabels(
    k,
    [
      { pt: [156, 40, zLid + 2], name: 'Tapa E2', value: '4 × M3×12' },
      { pt: [EMISOR.oledWinC[0] + 15, EMISOR.oledWinC[1], zLens + 1], name: 'Ventana acrílico', value: '30 × 19 × 2 mm', accent: true },
      { pt: [153, 50, zGasket + 1], name: 'Empaque E3', value: 'TPU 95A', accent: true },
      { pt: [EMISOR.ttgoC[0] + 32, EMISOR.ttgoC[1], zTTGO + 1], name: 'TTGO T3 V1.6.1', value: '2 × M2×6' },
      { pt: [142, 34, zPlate + 2], name: 'Placa E4 + módulos', value: '4 × M3×6' },
      { pt: [156, 50, zBase + 22], name: 'Base E1', value: 'alero + orejas' },
      { pt: [112, EMISOR.W + 16, zBase + 15], name: 'Antena + 4 prensa.', value: 'PG9 · PG7 · SMA' },
    ],
    colX,
    f.height,
    { minGap: 30 },
  );

  save(
    'despiece_emisor',
    svgDoc({
      width: f.width + labelColW,
      height: f.height,
      defs: base.defs,
      body: base.body + glands + antGuide + ant + guides + plate + ttgo + gasket + lens + lid + labels,
    }),
  );
}

// =============================================================================
// 3. PASO E1: VENTANA DE ACRÍLICO (Tapa boca abajo)
// =============================================================================
{
  const wx = EMISOR.oledWinC[0];
  const wy = EMISOR.W - EMISOR.oledWinC[1]; // flipped Y
  const zLens = 26;
  const boxes = [
    { x: 0, y: 0, z: 0, w: 156, d: 100, h: 32 },
  ];
  const labelRow = 34;
  const f = fit(boxes, { width: 380, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const lid = drawEmisorLidInverted(k, { z0: 0 });
  const g1 = axisGuide(k, [wx - 15, wy + 9.5, zLens], [wx - 15, wy + 9.5, 4]);
  const g2 = axisGuide(k, [wx + 15, wy + 9.5, zLens], [wx + 15, wy + 9.5, 4]);
  const lens = drawAcrylicLens(k, wx, wy, zLens, { cls: 'accent' });

  const labels = layoutTopLabels(
    k,
    [
      { pt: [42, 42, 4], name: 'Tapa E2 (interior)', value: 'rebaje 31 × 20 mm' },
      { pt: [wx, wy, zLens + 2], name: 'Acrílico 30 × 19 × 2', value: 'silicona neutra', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e1_ventana', svgDoc({ width: f.width, height: f.height + labelRow, body: lid + g1 + g2 + lens + labels }));
}

// =============================================================================
// 4. PASO E2: PRENSAESTOPAS (Base neutral, 4 glands entering from +y in accent)
// =============================================================================
{
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 148, h: 58 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 380, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, { z0: 0, clipId: 'e2-cav', showPortLabels: true });
  let guides = '';
  for (const p of EMISOR.ports) {
    if (p.kind === 'ANT') continue;
    guides += axisGuide(k, [p.x, EMISOR.W + 17, p.z], [p.x, EMISOR.W + 1, p.z]);
  }
  const glands = drawEmisorGlands(k, 0, { dy: 18, cls: 'accent', showNut: true });
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');

  const labels = layoutTopLabels(
    k,
    [
      { pt: [24, EMISOR.W + 26, 20], name: '2 × PG9 (pH · 12V)', value: 'rosca Ø15.2 mm', accent: true },
      { pt: [antP.x, EMISOR.W, antP.z + 6], name: 'ANT libre', value: 'paso 5.6' },
      { pt: [112, EMISOR.W + 14, 18], name: '2 × PG7 (T · H)', value: 'rosca Ø12.5 mm', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e2_prensaestopas', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + guides + glands + labels }));
}

// =============================================================================
// 5. PASO E3: ARMAR PLACA DE MÓDULOS (E4 neutral, modules & screws in accent)
// =============================================================================
{
  const zMod = 24;
  const boxes = [{ x: 14, y: 4, z: 0, w: 128, d: 59, h: 48 }];
  const labelRow = 36;
  const f = fit(boxes, { width: 440, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const plate = drawModulePlate(k, { z0: 0, battery: false, withModules: false });
  // Alignment guides for the 3 modules
  const guides =
    axisGuide(k, [EMISOR.buckC[0], EMISOR.buckC[1], zMod], [EMISOR.buckC[0], EMISOR.buckC[1], 4]) +
    axisGuide(k, [EMISOR.lm393C[0] - 11.5, EMISOR.lm393C[1], zMod], [EMISOR.lm393C[0] - 11.5, EMISOR.lm393C[1], 6.5]) +
    axisGuide(k, [EMISOR.perfC[0] - 33, EMISOR.perfC[1] + 13, zMod], [EMISOR.perfC[0] - 33, EMISOR.perfC[1] + 13, 6.5]) +
    axisGuide(k, [EMISOR.perfC[0] + 33, EMISOR.perfC[1] + 13, zMod], [EMISOR.perfC[0] + 33, EMISOR.perfC[1] + 13, 6.5]);

  const mods = depthSort([
    { box: { x: EMISOR.buckC[0] - 22, y: EMISOR.buckC[1] - 11, z: zMod, w: 44, d: 22, h: 12 }, draw: () => drawBuck(k, EMISOR.buckC[0], EMISOR.buckC[1], zMod, { cls: 'accent' }) },
    { box: { x: EMISOR.lm393C[0] - 16, y: EMISOR.lm393C[1] - 7, z: zMod, w: 32, d: 14, h: 9 }, draw: () => drawLM393(k, EMISOR.lm393C[0], EMISOR.lm393C[1], zMod, { cls: 'accent' }) },
    { box: { x: EMISOR.perfC[0] - 35, y: EMISOR.perfC[1] - 15, z: zMod, w: 70, d: 30, h: 11 }, draw: () => drawPerfboard(k, EMISOR.perfC[0], EMISOR.perfC[1], zMod, { cls: 'accent' }) },
  ], (it) => it.box).map((it) => it.draw()).join('');

  // Screws above modules (4x M2x6 on perfboard + 1x M3x6 on LM393)
  let screws = screwZ(k, EMISOR.lm393C[0] - 11.5, EMISOR.lm393C[1], zMod + 12, 6, 3);
  for (const dx of [-33, 33]) {
    for (const dy of [-13, 13]) {
      screws += screwZ(k, EMISOR.perfC[0] + dx, EMISOR.perfC[1] + dy, zMod + 11, 6, 2.2);
    }
  }

  const labels = layoutTopLabels(
    k,
    [
      { pt: [EMISOR.buckC[0], EMISOR.buckC[1], zMod + 11], name: 'Reductor LM2596', value: 'cinta + amarre', accent: true },
      { pt: [EMISOR.perfC[0] + 10, EMISOR.perfC[1] + 10, zMod + 11], name: 'Placa conexiones', value: '4 × M2×6', accent: true },
      { pt: [EMISOR.lm393C[0], EMISOR.lm393C[1], zMod + 10], name: 'Comparador LM393', value: '1 × M3×6', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e3_placa', svgDoc({ width: f.width, height: f.height + labelRow, body: plate + guides + mods + screws + labels }));
}

// =============================================================================
// 6. PASO E4: PLACA DE MÓDULOS EN LA BASE
// =============================================================================
{
  const zDrop = 54;
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 126, h: 86 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 420, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, { z0: 0, clipId: 'e4-cav', showPortLabels: true });
  const glands = drawEmisorGlands(k, 0);
  const guides = EMISOR.plate.screws.map(([sx, sy]) => axisGuide(k, [sx, sy, zDrop], [sx, sy, 6.5])).join('');
  const plate = drawModulePlate(k, { z0: zDrop, battery: false, cls: 'accent', withModules: true, modulesCls: 'accent' });
  const screws = EMISOR.plate.screws.map(([sx, sy]) => screwZ(k, sx, sy, zDrop + 12, 6, 3)).join('');

  const labels = layoutTopLabels(
    k,
    [
      { pt: [EMISOR.buckC[0], EMISOR.buckC[1], zDrop + 14], name: 'Placa E4 armada', value: 'reductor arriba-izq.', accent: true },
      { pt: [EMISOR.plate.screws[1][0], EMISOR.plate.screws[1][1], zDrop + 20], name: '4 × M3×6', value: 'en las 4 torretas', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e4_placa_base', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + glands + guides + plate + screws + labels }));
}

// =============================================================================
// 7. PASO E5: MONTAR LA TTGO
// =============================================================================
{
  const zDrop = 58;
  const [tcx, tcy] = EMISOR.ttgoC;
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 126, h: 82 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 420, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, {
    z0: 0,
    clipId: 'e5-cav',
    innerFn: (z0) => [mountedPlateItem(k, z0, false)],
  });
  const glands = drawEmisorGlands(k, 0);
  const g1 = axisGuide(k, [tcx + 29.67, tcy - 10.12, zDrop], [tcx + 29.67, tcy - 10.12, EMISOR.ttgoZBackRed]);
  const g2 = axisGuide(k, [tcx + 29.67, tcy + 12.03, zDrop], [tcx + 29.67, tcy + 12.03, EMISOR.ttgoZBackRed]);
  const ttgo = drawTTGO(k, tcx, tcy, zDrop, { smaSide: '+y', cls: 'accent' });
  const screws =
    screwZ(k, tcx + 29.67, tcy - 10.12, zDrop + 10, 6, 2.2) +
    screwZ(k, tcx + 29.67, tcy + 12.03, zDrop + 10, 6, 2.2);

  const labels = layoutTopLabels(
    k,
    [
      { pt: [tcx - 17.73, tcy + 15, zDrop + 2], name: 'SMA frente a ANT', value: 'interruptor en ON', accent: true },
      { pt: [tcx + 29.67, tcy, zDrop + 18], name: 'TTGO + 2 × M2×6', value: 'OLED hacia arriba', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e5_ttgo', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + glands + g1 + g2 + ttgo + screws + labels }));
}

// =============================================================================
// 8. PASO E6: ANTENA 433 MHz
// =============================================================================
{
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 170, h: 58 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 380, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, {
    z0: 0,
    clipId: 'e6-cav',
    innerFn: (z0) => [mountedPlateItem(k, z0, false), mountedTTGOItem(k, z0, false)],
  });
  const glands = drawEmisorGlands(k, 0);
  const guide = axisGuide(k, [antP.x, EMISOR.W + 17, antP.z], [antP.x, EMISOR.W + 1, antP.z]);
  const ant = drawAntenna(k, antP.x, EMISOR.W + 18, antP.z, { dir: '+y', len: 48, cls: 'accent' });

  const labels = layoutTopLabels(
    k,
    [{ pt: [antP.x, EMISOR.W + 38, antP.z + 5], name: 'Antena 433 MHz', value: 'roscar hasta el tope', accent: true }],
    labelRow,
    f.width,
  );

  save('paso_e6_antena', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + glands + guide + ant + labels }));
}

// =============================================================================
// 9. PASO E7: ENTRAR LOS CABLES (routed orthogonally along world axes!)
// =============================================================================
{
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 170, h: 58 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 380, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const cablePath = (pts) => `<path class="wire" d="${k.pathOf(pts.map((p) => k.iso(...p)), false)}"/>`;
  // Inside segments routed along world axes to J1, J2, J3, LM393
  const innerCables = [
    // pH -> J1
    [[24, 97, 15], [24, 58, 15], [46, 58, 15]],
    // 12V -> J2
    [[47, 97, 15], [47, 58, 15], [64, 58, 15]],
    // T -> J3
    [[66, 97, 15], [66, 58, 15], [76, 58, 15]],
    // H -> LM393
    [[112, 97, 15], [112, 46, 15], [100, 46, 15], [100, 24, 15]],
  ];

  const base = drawEmisorBase(k, {
    z0: 0,
    clipId: 'e7-cav',
    innerFn: (z0) => [
      mountedPlateItem(k, z0, false),
      {
        box: { x: 20, y: 20, z: 14, w: 96, d: 78, h: 2 },
        draw: () => innerCables.map(cablePath).join(''),
      },
      mountedTTGOItem(k, z0, false),
    ],
  });
  const glands = drawEmisorGlands(k, 0);
  const ant = drawAntenna(k, antP.x, EMISOR.W, antP.z, { dir: '+y', len: 46 });

  // Outer cables entering from outside with drip-loop start
  const outerCables = [
    [[24, EMISOR.W + 24, 15], [24, EMISOR.W + 52, 15]],
    [[47, EMISOR.W + 24, 15], [47, EMISOR.W + 52, 15]],
    [[66, EMISOR.W + 20, 15], [66, EMISOR.W + 48, 15]],
    [[112, EMISOR.W + 20, 15], [112, EMISOR.W + 48, 15]],
  ].map(cablePath).join('');

  const guides = [24, 47, 66, 112]
    .map((x) => axisGuide(k, [x, EMISOR.W + 58, 15], [x, EMISOR.W + 40, 15]))
    .join('');

  const labels = layoutTopLabels(
    k,
    [
      { pt: [24, EMISOR.W + 42, 16], name: 'pH · 12V · T → J1/J2/J3', value: 'apretar tapas al final', accent: true },
      { pt: [112, EMISOR.W + 38, 16], name: 'H → LM393', value: 'sin polaridad', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e7_cables', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + glands + ant + outerCables + guides + labels }));
}

// =============================================================================
// 10. PASO E8: EMPAQUE E3 + GEL DE SÍLICE
// =============================================================================
{
  const zGask = 56;
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 152, h: 66 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 410, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, {
    z0: 0,
    clipId: 'e8-cav',
    innerFn: (z0) => [
      mountedPlateItem(k, z0, false),
      // 2 silica gel packets tucked in free space on the right
      {
        box: { x: 118, y: 12, z: 10, w: 22, d: 30, h: 7 },
        draw: () =>
          solid(k.slab({ x: 118, y: 12, z: 10, w: 22, d: 14, h: 5, r: 1.5 }), '', 'accent') +
          solid(k.slab({ x: 118, y: 28, z: 10, w: 22, d: 14, h: 5, r: 1.5 }), '', 'accent'),
      },
      mountedTTGOItem(k, z0, false),
    ],
  });
  const glands = drawEmisorGlands(k, 0);
  const ant = drawAntenna(k, antP.x, EMISOR.W, antP.z, { dir: '+y', len: 42 });
  const guides =
    axisGuide(k, [4, 96, zGask], [4, 96, 36.5]) +
    axisGuide(k, [152, 96, zGask], [152, 96, 36.5]);
  const gasket = drawGasket(k, { z0: zGask, cls: 'accent' });

  const labels = layoutTopLabels(
    k,
    [
      { pt: [48, 4, zGask + 2], name: 'Empaque E3 (TPU)', value: 'encajar en el canal', accent: true },
      { pt: [129, 25, 16], name: '2 × gel de sílice', value: 'espacio derecho', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e8_empaque', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + glands + ant + guides + gasket + labels }));
}

// =============================================================================
// 11. PASO E9: CERRAR LA TAPA E2 + 4 × M3×12
// =============================================================================
{
  const zLid = 62;
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 152, h: 86 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 410, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, {
    z0: 0,
    clipId: 'e9-cav',
    innerFn: (z0) => [mountedPlateItem(k, z0, false), mountedTTGOItem(k, z0, false)],
  });
  const glands = drawEmisorGlands(k, 0);
  const ant = drawAntenna(k, antP.x, EMISOR.W, antP.z, { dir: '+y', len: 42 });
  const gasket = drawGasket(k, { z0: 34.5 });

  let guides = '';
  let screws = '';
  for (const bx of [EMISOR.bossOff, EMISOR.L - EMISOR.bossOff]) {
    for (const by of [EMISOR.bossOff, EMISOR.W - EMISOR.bossOff]) {
      guides += axisGuide(k, [bx, by, zLid], [bx, by, 37]);
      screws += screwZ(k, bx, by, zLid + 10, 12, 3);
    }
  }
  const lid = drawEmisorLid(k, { z0: zLid, cls: 'accent', withLens: true });

  const labels = layoutTopLabels(
    k,
    [
      { pt: [54, 48, zLid + 3.5], name: 'Tapa E2', value: 'entra bajo el alero', accent: true },
      { pt: [EMISOR.L - EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zLid + 24], name: '4 × M3×12', value: 'apretar en cruz', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_e9_tapa', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + glands + ant + gasket + guides + lid + screws + labels }));
}

// =============================================================================
// 12 & 13. PASO E10: EMISOR TERMINADO (Frente upright + Vista inferior puertos)
// =============================================================================
{
  const boxes = [{ x: -18, y: 0, z: -48, w: 192, d: 60, h: 152 }];
  const labelRow = 32;
  const f = fit(boxes, { width: 255, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });
  const body =
    drawEmisorUpright(k, 0, 0, 0) +
    layoutTopLabels(k, [{ pt: [78, 30, 103.5], name: 'Alero superior', value: 'cara ciega' }], labelRow, f.width);
  save('paso_e10_frente', svgDoc({ width: f.width, height: f.height + labelRow, body, strokeWidth: 0.9 }));
}
{
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 154, h: 58 }];
  const labelRow = 32;
  const f = fit(boxes, { width: 255, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });
  const base = drawEmisorBase(k, { z0: 0, clipId: 'e10b-cav', showPortLabels: true });
  const lid = drawEmisorLid(k, { z0: EMISOR.H, withLens: true });
  const glands = drawEmisorGlands(k, 0);
  const ant = drawAntenna(k, antP.x, EMISOR.W, antP.z, { dir: '+y', len: 46 });
  const labels = layoutTopLabels(k, [{ pt: [EMISOR.oledWinC[0], EMISOR.oledWinC[1], EMISOR.H + 3.5], name: 'Puertos inferiores', value: 'pH · 12V · T · ANT · H' }], labelRow, f.width);
  save('paso_e10_abajo', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + lid + glands + ant + labels, strokeWidth: 0.9 }));
}

// =============================================================================
// 14. DESPIECE RECEPTOR (Exploded along z, side column labels)
// =============================================================================
{
  const zBase = 0, zTTGO = 44, zLid = 76;
  const boxes = [
    { x: 0, y: -48, z: 0, w: 82, d: 90, h: 102 },
  ];
  const labelColW = 136;
  const f = fit(boxes, { width: 280, pad: 12 });
  const k = createIso({ scale: f.scale, origin: f.origin });

  // Antenna behind box (-y) drawn first
  const ant = drawAntenna(k, RECEPTOR.antX, -8, RECEPTOR.antZ, { dir: '-y', len: 42 });
  const antGuide = axisGuide(k, [RECEPTOR.antX, -7, RECEPTOR.antZ], [RECEPTOR.antX, 0, RECEPTOR.antZ]);
  const base = drawReceptorBase(k, { z0: zBase, clipId: 'exp-rec' });
  const guides = RECEPTOR.bosses.map(([bx, by]) => axisGuide(k, [bx, by, zLid], [bx, by, RECEPTOR.H], false)).join('');
  const ttgo = drawTTGO(k, RECEPTOR.ttgoC[0], RECEPTOR.ttgoC[1], zTTGO, { smaSide: '-y', cls: 'accent' });
  const lid = drawReceptorLid(k, { z0: zLid });
  const screws = RECEPTOR.bosses.map(([bx, by]) => screwZ(k, bx, by, zLid + 7, 10, 3)).join('');

  const colX = f.width + 6;
  const labels = layoutSideLabels(
    k,
    [
      { pt: [RECEPTOR.L, 20, zLid + 12], name: '3 × M3×10', value: 'cierre tapa', accent: true },
      { pt: [RECEPTOR.L, 20, zLid + 1], name: 'Tapa R2', value: 'ventana OLED' },
      { pt: [RECEPTOR.ttgoC[0] + 32, RECEPTOR.ttgoC[1], zTTGO + 1], name: 'TTGO T3 V1.6.1', value: '2 × M2×6', accent: true },
      { pt: [RECEPTOR.antX, -28, RECEPTOR.antZ], name: 'Antena 433 MHz', value: 'vertical arriba' },
      { pt: [RECEPTOR.L, 22, 10], name: 'Base R1', value: 'USB/SD derecha' },
    ],
    colX,
    f.height,
    { minGap: 28 },
  );

  save('despiece_receptor', svgDoc({ width: f.width + labelColW, height: f.height, defs: base.defs, body: ant + antGuide + base.body + guides + ttgo + lid + screws + labels }));
}

// =============================================================================
// 15. PASO R1: TTGO EN BASE RECEPTOR
// =============================================================================
{
  const zDrop = 36;
  const [tcx, tcy] = RECEPTOR.ttgoC;
  const boxes = [{ x: 0, y: -6, z: 0, w: 84, d: 48, h: 56 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 340, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawReceptorBase(k, { z0: 0, clipId: 'r1-cav' });
  const g1 = axisGuide(k, [tcx - 29.67, tcy + 10.12, zDrop], [tcx - 29.67, tcy + 10.12, RECEPTOR.ttgoZBack]);
  const g2 = axisGuide(k, [tcx - 29.67, tcy - 12.03, zDrop], [tcx - 29.67, tcy - 12.03, RECEPTOR.ttgoZBack]);
  const ttgo = drawTTGO(k, tcx, tcy, zDrop, { smaSide: '-y', cls: 'accent' });
  const screws =
    screwZ(k, tcx - 29.67, tcy + 10.12, zDrop + 8, 6, 2.2) +
    screwZ(k, tcx - 29.67, tcy - 12.03, zDrop + 8, 6, 2.2);

  const labels = layoutTopLabels(
    k,
    [
      { pt: [tcx - 29.67, tcy, zDrop + 16], name: '2 × M2×6', value: 'interruptor en ON', accent: true },
      { pt: [RECEPTOR.L, 21, 14], name: 'USB / microSD', value: 'a ras de pared' },
    ],
    labelRow,
    f.width,
  );

  save('paso_r1_ttgo', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + g1 + g2 + ttgo + screws + labels }));
}

// =============================================================================
// 16. PASO R2: ANTENA RECEPTOR
// =============================================================================
{
  const boxes = [{ x: 0, y: -62, z: 0, w: 82, d: 105, h: 24 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 310, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const ant = drawAntenna(k, RECEPTOR.antX, -14, RECEPTOR.antZ, { dir: '-y', len: 46, cls: 'accent' });
  const guide = axisGuide(k, [RECEPTOR.antX, -13, RECEPTOR.antZ], [RECEPTOR.antX, 0, RECEPTOR.antZ]);
  const base = drawReceptorBase(k, {
    z0: 0,
    clipId: 'r2-cav',
    innerFn: () => [{
      box: { x: RECEPTOR.ttgoC[0] - 33, y: RECEPTOR.ttgoC[1] - 14, z: RECEPTOR.ttgoZBack, w: 66, d: 28, h: 5 },
      draw: () => drawTTGO(k, RECEPTOR.ttgoC[0], RECEPTOR.ttgoC[1], RECEPTOR.ttgoZBack, { smaSide: '-y' }),
    }],
  });

  const labels = layoutTopLabels(k, [{ pt: [RECEPTOR.antX, -32, RECEPTOR.antZ + 4], name: 'Antena 433 MHz', value: 'roscar hasta el tope', accent: true }], labelRow, f.width);

  save('paso_r2_antena', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: ant + guide + base.body + labels }));
}

// =============================================================================
// 17. PASO R3: TAPA RECEPTOR + 3 × M3×10
// =============================================================================
{
  const zLid = 42;
  const boxes = [{ x: 0, y: -48, z: 0, w: 82, d: 90, h: 68 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 340, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const ant = drawAntenna(k, RECEPTOR.antX, 0, RECEPTOR.antZ, { dir: '-y', len: 44 });
  const base = drawReceptorBase(k, {
    z0: 0,
    clipId: 'r3-cav',
    innerFn: () => [{
      box: { x: RECEPTOR.ttgoC[0] - 33, y: RECEPTOR.ttgoC[1] - 14, z: RECEPTOR.ttgoZBack, w: 66, d: 28, h: 5 },
      draw: () => drawTTGO(k, RECEPTOR.ttgoC[0], RECEPTOR.ttgoC[1], RECEPTOR.ttgoZBack, { smaSide: '-y' }),
    }],
  });
  const guides = RECEPTOR.bosses.map(([bx, by]) => axisGuide(k, [bx, by, zLid], [bx, by, RECEPTOR.H])).join('');
  const lid = drawReceptorLid(k, { z0: zLid, cls: 'accent' });
  const screws = RECEPTOR.bosses.map(([bx, by]) => screwZ(k, bx, by, zLid + 7, 10, 3)).join('');

  const labels = layoutTopLabels(
    k,
    [{ pt: [RECEPTOR.bosses[0][0], RECEPTOR.bosses[0][1], zLid + 18], name: 'Tapa R2 + 3 × M3×10', value: 'sin tornillo arriba-der.', accent: true }],
    labelRow,
    f.width,
  );

  save('paso_r3_tapa', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: ant + base.body + guides + lid + screws + labels }));
}

// =============================================================================
// 18 & 19. PASO R4 (SOPORTE) Y R5 (TERMINADO)
// =============================================================================
{
  const zHover = 32;
  const boxes = [{ x: 0, y: 0, z: 0, w: 108, d: 64, h: 124 }];
  const labelRow = 32;
  const f = fit(boxes, { width: 255, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const st = drawReceptorStand(k, { x0: 0, y0: 0, z0: 0 });
  const rx = 12.5, ry = 25;
  const g1 = axisGuide(k, [rx + 12, ry + 11, zHover], [rx + 12, ry + 11, 8]);
  const g2 = axisGuide(k, [rx + 68, ry + 11, zHover], [rx + 68, ry + 11, 8]);
  const rec = drawReceptorUpright(k, rx, ry, zHover, { withAntenna: true, cls: 'accent' });
  const labels = layoutTopLabels(k, [{ pt: [rx + 40, ry + 12, zHover + 42], name: 'Encajar en canal', value: 'inclinación 12°', accent: true }], labelRow, f.width);

  save('paso_r4_soporte', svgDoc({ width: f.width, height: f.height + labelRow, body: st.drawBack() + g1 + g2 + rec + st.drawFrontLip() + labels, strokeWidth: 0.9 }));
}
{
  const boxes = [{ x: 0, y: 0, z: 0, w: 108, d: 64, h: 98 }];
  const labelRow = 32;
  const f = fit(boxes, { width: 255, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const st = drawReceptorStand(k, { x0: 0, y0: 0, z0: 0 });
  const rx = 12.5, ry = 25, rz = 5.5;
  const rec = drawReceptorUpright(k, rx, ry, rz, { withAntenna: true });
  const labels = layoutTopLabels(k, [{ pt: [rx + RECEPTOR.antX, ry + RECEPTOR.antZ, rz + 41.6 + 46], name: 'Antena vertical', value: 'polarización = emisor' }], labelRow, f.width);

  save('paso_r5_terminado', svgDoc({ width: f.width, height: f.height + labelRow, body: st.drawBack() + rec + st.drawFrontLip() + labels, strokeWidth: 0.9 }));
}

// =============================================================================
// 20. DESPIECE EMISOR CON BATERÍA (Parte 7 — Exploded along z)
// =============================================================================
{
  const zBase = 0, zBatt = 84, zPlate = 128, zTTGO = 172, zGask = 206, zLid = 234;
  const boxes = [
    { x: -18, y: -4, z: zBase, w: 192, d: 152, h: 76 },
    { x: 0, y: 0, z: zLid, w: 156, d: 100, h: 12 },
  ];
  const labelColW = 154;
  const f = fit(boxes, { width: 380, pad: 14 });
  const k = createIso({ scale: f.scale, origin: f.origin });

  const base = drawEmisorBase(k, { z0: zBase, battery: true, clipId: 'exp-bat' });
  const glands = drawEmisorGlands(k, zBase, { skipPH: true, skip12V: true });
  const plugs =
    drawBlankPlug(k, 24, EMISOR.W, zBase + 15) +
    drawBlankPlug(k, 47, EMISOR.W, zBase + 15);
  const antP = EMISOR.ports.find((p) => p.name === 'ANT');
  const ant = drawAntenna(k, antP.x, EMISOR.W, zBase + antP.z + 18, { dir: '+y', len: 42 });

  const guides =
    axisGuide(k, [EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zLid], [EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zBase + EMISOR.HBat], false) +
    axisGuide(k, [EMISOR.L - EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zLid], [EMISOR.L - EMISOR.bossOff, EMISOR.W - EMISOR.bossOff, zBase + EMISOR.HBat], false);

  const batts =
    EMISOR.holders.map((h) => drawHolder18650(k, h.x, h.y, zBatt, { cls: 'accent' })).join('') +
    drawBMS(k, EMISOR.bmsC[0], EMISOR.bmsC[1], zBatt, { cls: 'accent' });
  const plate = drawModulePlate(k, { z0: zPlate, battery: true, withModules: true });
  const ttgo = drawTTGO(k, EMISOR.ttgoC[0], EMISOR.ttgoC[1], zTTGO, { smaSide: '+y' });
  const gasket = drawGasket(k, { z0: zGask });
  const lid = drawEmisorLid(k, { z0: zLid, withLens: true });

  const colX = f.width + 6;
  const labels = layoutSideLabels(
    k,
    [
      { pt: [156, 40, zLid + 2], name: 'Tapa E2 + acrílico', value: '4 × M3×12' },
      { pt: [153, 50, zGask + 1], name: 'Empaque E3', value: 'TPU 95A' },
      { pt: [EMISOR.ttgoC[0] + 32, EMISOR.ttgoC[1], zTTGO + 1], name: 'TTGO T3 V1.6.1', value: 'conector JST' },
      { pt: [142, 34, zPlate + 2], name: 'Placa E8', value: 'sin reductor' },
      { pt: [EMISOR.bmsC[0] + 7, EMISOR.bmsC[1], zBatt + 2], name: '2 × 18650 + BMS', value: 'en paralelo', accent: true },
      { pt: [156, 50, zBase + 30], name: 'Base E7', value: '54 mm · 2×E6 + 2×PG7' },
    ],
    colX,
    f.height,
    { minGap: 30 },
  );

  save('despiece_emisor_bateria', svgDoc({ width: f.width + labelColW, height: f.height, defs: base.defs, body: base.body + glands + plugs + ant + guides + batts + plate + ttgo + gasket + lid + labels }));
}

// =============================================================================
// 21. PASO B1: PORTAPILAS EN BASE E7
// =============================================================================
{
  const zDrop = 74;
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 106, h: 100 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 410, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, { z0: 0, battery: true, clipId: 'b1-cav' });
  const g1 = axisGuide(k, [66, 27, zDrop], [66, 27, 6]);
  const g2 = axisGuide(k, [66, 51, zDrop], [66, 51, 6]);
  const g3 = axisGuide(k, [EMISOR.bmsC[0], EMISOR.bmsC[1], zDrop], [EMISOR.bmsC[0], EMISOR.bmsC[1], 6]);
  const batts =
    EMISOR.holders.map((h) => drawHolder18650(k, h.x, h.y, zDrop, { cls: 'accent' })).join('') +
    drawBMS(k, EMISOR.bmsC[0], EMISOR.bmsC[1], zDrop, { cls: 'accent' });

  const labels = layoutTopLabels(
    k,
    [
      { pt: [66, 27, zDrop + 20], name: '2 × 18650 en paralelo', value: '2 amarres encima', accent: true },
      { pt: [EMISOR.bmsC[0], EMISOR.bmsC[1], zDrop + 4], name: 'Protección 1S (BMS)', value: 'cinta doble faz', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_b1_portapilas', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + g1 + g2 + g3 + batts + labels }));
}

// =============================================================================
// 22. PASO B3: PRENSAESTOPAS PG7 + TAPONES CIEGOS E6
// =============================================================================
{
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 148, h: 76 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 380, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, {
    z0: 0,
    battery: true,
    clipId: 'b3-cav',
    innerFn: (z0) => mountedBatteriesItems(k, z0),
  });
  const guides = [24, 47, 66, 112].map((x) => axisGuide(k, [x, EMISOR.W + 17, 15], [x, EMISOR.W + 1, 15])).join('');
  const plugs =
    drawBlankPlug(k, 24, EMISOR.W + 18, 15, { cls: 'accent' }) +
    drawBlankPlug(k, 47, EMISOR.W + 18, 15, { cls: 'accent' });
  const glands = drawEmisorGlands(k, 0, { dy: 18, cls: 'accent', showNut: true, skipPH: true, skip12V: true });

  const labels = layoutTopLabels(
    k,
    [
      { pt: [35, EMISOR.W + 20, 20], name: '2 × tapón E6 (TPU)', value: 'cierran pH y 12V', accent: true },
      { pt: [112, EMISOR.W + 24, 20], name: '2 × PG7 (T · H)', value: 'sondas activas', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_b3_tapones', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + guides + plugs + glands + labels }));
}

// =============================================================================
// 23. PASO B2: PLACA E8 SOBRE COLUMNAS DE 21 mm
// =============================================================================
{
  const zDrop = 78;
  const boxes = [{ x: -18, y: -4, z: 0, w: 192, d: 126, h: 108 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 410, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const base = drawEmisorBase(k, {
    z0: 0,
    battery: true,
    clipId: 'b2-cav',
    innerFn: (z0) => mountedBatteriesItems(k, z0),
  });
  const glands = drawEmisorGlands(k, 0, { skipPH: true, skip12V: true });
  const plugs =
    drawBlankPlug(k, 24, EMISOR.W, 15) +
    drawBlankPlug(k, 47, EMISOR.W, 15);

  const guides = EMISOR.plate.screws.map(([sx, sy]) => axisGuide(k, [sx, sy, zDrop], [sx, sy, 24])).join('');
  const plate = drawModulePlate(k, { z0: zDrop, battery: true, cls: 'accent', withModules: true, modulesCls: 'accent' });
  const screws = EMISOR.plate.screws.map(([sx, sy]) => screwZ(k, sx, sy, zDrop + 11, 6, 3)).join('');

  const labels = layoutTopLabels(
    k,
    [
      { pt: [EMISOR.buckC[0], EMISOR.buckC[1], zDrop + 4], name: 'Ventana cable JST', value: 'sin reductor ni D1', accent: true },
      { pt: [EMISOR.plate.screws[1][0], EMISOR.plate.screws[1][1], zDrop + 18], name: 'Placa E8 + 4 × M3×6', value: 'columnas 21 mm', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_b2_placa', svgDoc({ width: f.width, height: f.height + labelRow, defs: base.defs, body: base.body + glands + plugs + guides + plate + screws + labels }));
}

// =============================================================================
// 24. PASO RB1: COMPARTIMENTO R4 + BATERÍAS + TAPA-SOPORTE R5
// =============================================================================
{
  const zBatt = 38;
  const zLid = 76;
  const boxes = [{ x: 0, y: 0, z: 0, w: 108, d: 68, h: 118 }];
  const labelColW = 136;
  const f = fit(boxes, { width: 290, pad: 12 });
  const k = createIso({ scale: f.scale, origin: f.origin });

  const box = drawReceptorBattBox(k, { z0: 0, clipId: 'rb1-cav' });
  const g1 = axisGuide(k, [40, 21, zBatt], [40, 21, 5]);
  const g2 = axisGuide(k, [40, 44, zBatt], [40, 44, 5]);
  const batts =
    drawHolder18650(k, 4.5, 10.5, zBatt, { cls: 'accent' }) +
    drawHolder18650(k, 4.5, 34.5, zBatt, { cls: 'accent' }) +
    drawBMS(k, 92, 33, zBatt, { cls: 'accent' });

  const gLid =
    axisGuide(k, [6, 60, zLid], [6, 60, 24], false) +
    axisGuide(k, [99.8, 60, zLid], [99.8, 60, 24], false);
  const st = drawReceptorStand(k, { x0: 0, y0: 0, z0: zLid, battery: true, cls: 'accent' });
  let screws = '';
  for (const hx of [6, 99.8]) {
    for (const hy of [6, 60]) {
      screws += screwZ(k, hx, hy, zLid + 6, 10, 3);
    }
  }

  const colX = f.width + 6;
  const labels = layoutSideLabels(
    k,
    [
      { pt: [99.8, 33, zLid + 12], name: 'Tapa-soporte R5', value: '4 × M3×10 · paso JST', accent: true },
      { pt: [92, 33, zBatt + 4], name: '2 × 18650 + BMS', value: '2 amarres encima', accent: true },
      { pt: [105.8, 33, 12], name: 'Compartimento R4', value: 'base con topes' },
    ],
    colX,
    f.height,
    { minGap: 30 },
  );

  save('paso_rb1_compartimento', svgDoc({ width: f.width + labelColW, height: f.height, defs: box.defs, body: box.body + g1 + g2 + batts + gLid + st.drawBack() + st.drawFrontLip() + screws + labels }));
}

// =============================================================================
// 25. PASO RB2: RECEPTOR SOBRE COMPARTIMENTO DE BATERÍAS + CABLE JST
// =============================================================================
{
  const zTop = RECEPTOR.battBox.H; // 23.4
  const boxes = [{ x: 0, y: 0, z: 0, w: 112, d: 68, h: 122 }];
  const labelRow = 34;
  const f = fit(boxes, { width: 310, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const battBox = drawReceptorBattBox(k, { z0: 0, clipId: 'rb2-cav' });
  const st = drawReceptorStand(k, { x0: 0, y0: 0, z0: zTop, battery: true });
  const rx = 12.5, ry = 27, rz = zTop + 5.5;
  const rec = drawReceptorUpright(k, rx, ry, rz, { withAntenna: true });

  // JST cable rising from right cable hole (99.3, 33, zTop+3) into right USB/SD window (rx+80.8, ry+14, rz+20)
  const jstCable = `<path class="wire" d="${k.pathOf(
    [
      [99.3, 33, zTop + 3],
      [99.3, 33, rz + 20],
      [rx + RECEPTOR.L, 33, rz + 20],
      [rx + RECEPTOR.L, ry + 14, rz + 20],
    ].map((p) => k.iso(...p)),
    false,
  )}"/>`;

  const labels = layoutTopLabels(
    k,
    [
      { pt: [rx + RECEPTOR.antX, ry + RECEPTOR.antZ, rz + 41.6 + 46], name: 'Receptor en R5', value: 'respaldo 2 × 18650' },
      { pt: [99.3, 33, rz + 20], name: 'Cable JST', value: 'por ventana USB/SD', accent: true },
    ],
    labelRow,
    f.width,
  );

  save('paso_rb2_terminado', svgDoc({ width: f.width, height: f.height + labelRow, defs: battBox.defs, body: battBox.body + st.drawBack() + rec + st.drawFrontLip() + jstCable + labels }));
}

console.log('Total SVGs in assets/iso:', fs.readdirSync(OUT).length);
