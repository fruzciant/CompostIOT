/**
 * Generates Cover hero, all 13 printed part cards, all 9 commercial component cards,
 * print orientation overview, and the 4 vector print-bed layouts into docs-typst/assets/iso/.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createIso, fit } from './isometric.js';
import { EMISOR, RECEPTOR, SENSORS, TTGO } from './dims.js';
import {
  drawAntenna,
  drawBlankPlug,
  drawBuck,
  drawDS18B20,
  drawEmisorBase,
  drawEmisorLid,
  drawEmisorLidInverted,
  drawEmisorUpright,
  drawFork,
  drawForkCap,
  drawGasket,
  drawGlandZ,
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
import { layoutTopLabels, ROLES, svgDoc } from './style.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(__dirname, '../assets/iso');
fs.mkdirSync(OUT, { recursive: true });

function save(name, svg) {
  fs.writeFileSync(path.join(OUT, `${name}.svg`), svg);
}

function makeCard(name, boxes, drawFn, { width = 185, maxHeight = 135, pad = 10, strokeWidth = 0.9 } = {}) {
  let f = fit(boxes, { width, pad });
  if (f.height > maxHeight) {
    const ratio = (maxHeight - 2 * pad) / (f.height - 2 * pad);
    const newW = Math.max(60, Math.round(pad * 2 + (width - 2 * pad) * ratio));
    f = fit(boxes, { width: newW, pad });
  }
  const k = createIso({ scale: f.scale, origin: f.origin });
  const res = drawFn(k);
  const defs = typeof res === 'object' ? res.defs || '' : '';
  const body = typeof res === 'object' ? res.body : res;
  save(name, svgDoc({ width: f.width, height: f.height, defs, body, strokeWidth }));
}

// =============================================================================
// 1. PORTADA HERO: Emisor + Receptor side by side at real scale (1 unit = 1 mm)
// =============================================================================
{
  const emBox = { x: -18, y: 0, z: -48, w: 192, d: 58, h: 152 };
  const recX = 228, recY = 8, recZ = 0;
  const recBox = { x: recX - 12, y: recY - 12, z: recZ - 2, w: 108, d: 66, h: 95 };
  const labelRow = 38;
  const f = fit([emBox, recBox], { width: 540, pad: 14 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const em = drawEmisorUpright(k, 0, 0, 0);
  const st = drawReceptorStand(k, { x0: recX - 12, y0: recY - 14, z0: recZ });
  const rec = drawReceptorUpright(k, recX, recY + 12, recZ + 5.5, { withAntenna: true });

  const labels = layoutTopLabels(
    k,
    [
      { pt: [60, 28, 103.5], name: 'Nodo Emisor', value: '156 × 100 × 40 mm · intemperie', accent: true },
      { pt: [recX + RECEPTOR.antX, recY + 12 + RECEPTOR.antZ, recZ + 5.5 + 41.6 + 46], name: 'Nodo Receptor', value: '81 × 42 × 23 mm · 433 MHz' },
    ],
    labelRow,
    f.width,
  );

  // Subtle ground reference line linking both units
  const body = em + st.drawBack() + rec + st.drawFrontLip() + labels;
  save('portada_iso', svgDoc({ width: f.width, height: f.height + labelRow, body, strokeWidth: 0.95 }));
}

// =============================================================================
// 2. PRINTED PARTS CATALOG (13 parts)
// =============================================================================
makeCard('pieza_E1', [{ x: -18, y: -4, z: 0, w: 192, d: 104, h: 58 }], (k) =>
  drawEmisorBase(k, { battery: false, clipId: 'p-e1', showPortLabels: false }),
);

makeCard('pieza_E2', [{ x: 0, y: 0, z: 0, w: 156, d: 100, h: 5 }], (k) => drawEmisorLid(k));

makeCard('pieza_E3', [{ x: 0, y: 0, z: 0, w: 156, d: 100, h: 4 }], (k) => drawGasket(k));

makeCard('pieza_E4', [{ x: 14, y: 4, z: 0, w: 128, d: 58.5, h: 8 }], (k) => drawModulePlate(k, { battery: false }));

makeCard('pieza_E5', [{ x: -13, y: -8, z: 0, w: 26, d: 16, h: 30 }], (k) => drawForkCap(k, 0, 0, 0));

makeCard('pieza_E6', [{ x: -11, y: -11, z: 0, w: 22, d: 22, h: 8 }], (k) => drawBlankPlug(k, 0, 0, 0, { dir: '+z' }));

makeCard('pieza_E7', [{ x: -18, y: -4, z: 0, w: 192, d: 104, h: 76 }], (k) =>
  drawEmisorBase(k, { battery: true, clipId: 'p-e7', showPortLabels: false }),
);

makeCard('pieza_E8', [{ x: 14, y: 4, z: 0, w: 128, d: 58.5, h: 8 }], (k) => drawModulePlate(k, { battery: true }));

makeCard('pieza_R1', [{ x: 0, y: 0, z: 0, w: 81, d: 42, h: 21 }], (k) =>
  drawReceptorBase(k, { clipId: 'p-r1', showFaceLabels: false }),
);

makeCard('pieza_R2', [{ x: 0, y: 0, z: 0, w: 81, d: 42, h: 4 }], (k) => drawReceptorLid(k));

makeCard('pieza_R3', [{ x: 0, y: 0, z: 0, w: 106, d: 62, h: 35 }], (k) => {
  const st = drawReceptorStand(k, { battery: false });
  return st.drawBack() + st.drawFrontLip();
});

makeCard('pieza_R4', [{ x: 0, y: 0, z: 0, w: 106, d: 66, h: 24 }], (k) =>
  drawReceptorBattBox(k, { clipId: 'p-r4' }),
);

makeCard('pieza_R5', [{ x: 0, y: 0, z: 0, w: 106, d: 66, h: 35 }], (k) => {
  const st = drawReceptorStand(k, { battery: true });
  return st.drawBack() + st.drawFrontLip();
});

// =============================================================================
// 3. COMMERCIAL COMPONENTS CATALOG (9 parts)
// =============================================================================
makeCard('comp_ttgo', [{ x: -34, y: -15, z: -3, w: 68, d: 38, h: 8 }], (k) =>
  drawTTGO(k, 0, 0, 0, { smaSide: '+y', compact: true }),
);

makeCard('comp_antena', [{ x: -6, y: -6, z: 0, w: 12, d: 12, h: 52 }], (k) =>
  drawAntenna(k, 0, 0, 0, { dir: '+z', len: 50 }),
);

makeCard('comp_perfboard', [{ x: -36, y: -16, z: 0, w: 72, d: 32, h: 12 }], (k) =>
  drawPerfboard(k, 0, 0, 0, { compact: true }),
);

makeCard('comp_reductor', [{ x: -23, y: -12, z: 0, w: 46, d: 24, h: 13 }], (k) => drawBuck(k, 0, 0, 0));

makeCard('comp_lm393', [{ x: -17, y: -8, z: 0, w: 34, d: 16, h: 10 }], (k) => drawLM393(k, 0, 0, 0));

makeCard('comp_horquilla', [{ x: -11, y: -2, z: 0, w: 22, d: 12, h: 61 }], (k) => drawFork(k, 0, 0, 0));

makeCard('comp_ds18b20', [{ x: 0, y: -20, z: -4, w: 78, d: 24, h: 8 }], (k) => drawDS18B20(k, 0, 0, 0));

makeCard('comp_pg9', [{ x: -11, y: -11, z: 0, w: 22, d: 22, h: 33 }], (k) => drawGlandZ(k, 0, 0, 0, 'PG9'));

makeCard('comp_pg7', [{ x: -9, y: -9, z: 0, w: 18, d: 18, h: 29 }], (k) => drawGlandZ(k, 0, 0, 0, 'PG7'));

// =============================================================================
// 4. PRINT ORIENTATION OVERVIEW (6 emisor pieces on the bed)
// =============================================================================
{
  const boxes = [
    { x: -18, y: -4, z: 0, w: 192, d: 104, h: 58 }, // E1 at x=0..156
    { x: 196, y: 0, z: 0, w: 156, d: 100, h: 6 }, // E2 inverted at x=196
    { x: 14, y: 128, z: 0, w: 128, d: 59, h: 8 }, // E4 at y=128
    { x: 196, y: 124, z: 0, w: 156, d: 100, h: 4 }, // E3 at x=196, y=124
    { x: 158, y: 140, z: 0, w: 28, d: 20, h: 30 }, // E5
    { x: 158, y: 185, z: 0, w: 24, d: 24, h: 8 }, // E6
  ];
  const labelRow = 36;
  const f = fit(boxes, { width: 540, pad: 12 });
  const k = createIso({ scale: f.scale, origin: [f.origin[0], f.origin[1] + labelRow] });

  const kShift = (dx, dy) =>
    createIso({ scale: f.scale, origin: [k.iso(dx, dy, 0)[0], k.iso(dx, dy, 0)[1]] });

  const e1 = drawEmisorBase(k, { clipId: 'or-e1', showPortLabels: false });
  const e2 = drawEmisorLidInverted(kShift(196, 0));
  const e4 = drawModulePlate(kShift(0, 124));
  const e5 = drawForkCap(k, 170, 150, 0);
  const e6 = drawBlankPlug(k, 170, 195, 0, { dir: '+z' });
  const e3 = drawGasket(kShift(196, 124));

  const labels = layoutTopLabels(
    k,
    [
      { pt: [78, 158, 4], name: 'E4 · Placa', value: 'plana' },
      { pt: [78, 50, 36], name: 'E1 · Base', value: 'fondo en cama' },
      { pt: [170, 150, 29], name: 'E5 · Capuchón', value: 'boquilla arriba' },
      { pt: [274, 174, 3], name: 'E3 · Empaque', value: 'TPU 95A' },
      { pt: [274, 50, 4], name: 'E2 · Tapa', value: 'grabado abajo', accent: true },
    ],
    labelRow,
    f.width,
  );

  // Subtle build-bed frame
  const bed = `<path class="etch" d="${k.quad(-26, -12, 390, 245, 0)}"/>`;
  save(
    'orientacion',
    svgDoc({ width: f.width, height: f.height + labelRow, defs: e1.defs, body: bed + e1.body + e2 + e4 + e5 + e6 + e3 + labels, strokeWidth: 0.9 }),
  );
}

// =============================================================================
// 5. VECTOR PRINT BEDS (4 plates, 220 x 220 mm, 10 mm grid)
// =============================================================================
function makeBed(name, items) {
  const S = 220; // 220 mm bed -> 1 px = 1 mm
  const pad = 6;
  const W = S + 2 * pad;
  let grid = '';
  for (let i = 0; i <= 220; i += 10) {
    const major = i % 50 === 0;
    const stroke = major ? ROLES.edge : ROLES.etch;
    const op = major ? 0.55 : 0.35;
    grid += `<line x1="${pad + i}" y1="${pad}" x2="${pad + i}" y2="${pad + S}" stroke="${stroke}" stroke-width="0.5" opacity="${op}"/>`;
    grid += `<line x1="${pad}" y1="${pad + i}" x2="${pad + S}" y2="${pad + i}" stroke="${stroke}" stroke-width="0.5" opacity="${op}"/>`;
  }
  let shapes = '';
  for (const it of items) {
    const x = pad + it.x;
    const y = pad + it.y;
    if (it.circle) {
      shapes += `<circle cx="${x}" cy="${y}" r="${it.r}" fill="${ROLES.acTop}" stroke="${ROLES.acEdge}" stroke-width="1.2"/>`;
      shapes += `<text x="${x}" y="${y + 3}" text-anchor="middle" font-family="IBM Plex Mono" font-size="8" font-weight="600" fill="${ROLES.acEdge}">${it.code}</text>`;
    } else if (it.ring) {
      shapes += `<rect x="${x}" y="${y}" width="${it.w}" height="${it.h}" rx="5" fill="none" stroke="${ROLES.acEdge}" stroke-width="4.5"/>`;
      shapes += `<rect x="${x}" y="${y}" width="${it.w}" height="${it.h}" rx="5" fill="none" stroke="${ROLES.acTop}" stroke-width="2.2"/>`;
      shapes += `<text x="${x + it.w / 2}" y="${y + it.h / 2 + 4}" text-anchor="middle" font-family="IBM Plex Mono" font-size="11" font-weight="700" fill="${ROLES.acEdge}">${it.code}</text>`;
    } else {
      shapes += `<rect x="${x}" y="${y}" width="${it.w}" height="${it.h}" rx="${it.rx || 4}" fill="${ROLES.acTop}" stroke="${ROLES.acEdge}" stroke-width="1.2"/>`;
      if (it.ears) {
        shapes += `<rect x="${x - 18}" y="${y + 10}" width="18" height="80" rx="3" fill="${ROLES.acLeft}" stroke="${ROLES.acEdge}" stroke-width="1.1"/>`;
        shapes += `<rect x="${x + it.w}" y="${y + 10}" width="18" height="80" rx="3" fill="${ROLES.acLeft}" stroke="${ROLES.acEdge}" stroke-width="1.1"/>`;
      }
      if (it.win) {
        shapes += `<rect x="${x + it.win[0]}" y="${y + it.win[1]}" width="${it.win[2]}" height="${it.win[3]}" rx="1" fill="#FFFFFF" stroke="${ROLES.acEdge}" stroke-width="0.9"/>`;
      }
      const lx = x + (it.labelOff ? it.labelOff[0] : it.w / 2);
      const ly = y + (it.labelOff ? it.labelOff[1] : it.h / 2 + 4);
      shapes += `<text x="${lx}" y="${ly}" text-anchor="middle" font-family="IBM Plex Mono" font-size="10" font-weight="700" fill="${ROLES.acEdge}">${it.code}</text>`;
    }
  }
  const border = `<rect x="${pad}" y="${pad}" width="${S}" height="${S}" fill="none" stroke="${ROLES.ink || '#141916'}" stroke-width="1.1"/>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${W}" width="${W}" height="${W}">
${grid}
${shapes}
${border}
</svg>\n`;
  save(name, svg);
}

makeBed('placa_1', [{ code: 'E1', x: 32, y: 60, w: 156, h: 100, rx: 7, ears: true }]);
makeBed('placa_2', [
  { code: 'E2', x: 32, y: 20, w: 156, h: 100, rx: 7, win: [101, 73, 25, 14] },
  { code: 'E4', x: 32, y: 136, w: 128, h: 58.5, rx: 2 },
  { code: 'E5', x: 174, y: 152, w: 24.4, h: 15.2, rx: 2 },
]);
makeBed('placa_3', [
  { code: 'R1', x: 24, y: 34, w: 80.8, h: 41.6, rx: 5 },
  { code: 'R2', x: 118, y: 34, w: 80.8, h: 41.6, rx: 5, win: [28, 8, 25, 14], labelOff: [40.4, 34] },
  { code: 'R3', x: 57, y: 104, w: 105.8, h: 62, rx: 6 },
]);
makeBed('placa_4', [
  { code: 'E3', x: 34, y: 50, w: 151.5, h: 95.5, ring: true },
  { code: 'E6', x: 110, y: 174, r: 10.7, circle: true },
]);

console.log('Catalog & bed SVGs generated:', fs.readdirSync(OUT).length);
