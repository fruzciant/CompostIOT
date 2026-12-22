/**
 * Shared styling, Oklab color-mixing roles, and SVG primitives for CompostIOT
 * isometric technical drawings.
 *
 * Palette tokens come directly from docs-typst/guia.typ:
 *   --iso-surface: #FFFFFF
 *   --iso-ink:     #141916
 *   --iso-accent:  #15613B
 *
 * Hex values are pre-mixed in Oklab so SVGs render identically in both browsers
 * and Typst's SVG renderer (usvg, which does not evaluate var()/color-mix()).
 */

// --- Exact sRGB <-> Oklab mixing (matches CSS color-mix(in oklab, a, b pct)) ---
function hexToRgb(hex) {
  const n = parseInt(hex.replace('#', ''), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function srgbToLin(c) {
  const v = c / 255;
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
}
function linToSrgb(v) {
  const c = Math.max(0, Math.min(1, v));
  const s = c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055;
  return Math.round(s * 255);
}
function rgbToOklab([r, g, b]) {
  const lr = srgbToLin(r), lg = srgbToLin(g), lb = srgbToLin(b);
  const l = Math.cbrt(0.4122214708 * lr + 0.5363325363 * lg + 0.0514459929 * lb);
  const m = Math.cbrt(0.2119034982 * lr + 0.6806995451 * lg + 0.1073969566 * lb);
  const s = Math.cbrt(0.0883024619 * lr + 0.2817188376 * lg + 0.6299787005 * lb);
  return [
    0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
  ];
}
function oklabToRgb([L, a, b]) {
  const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
  const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
  const s_ = L - 0.0894841775 * a - 1.2914855480 * b;
  const l = l_ ** 3, m = m_ ** 3, s = s_ ** 3;
  return [
    linToSrgb(+4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
    linToSrgb(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
    linToSrgb(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s),
  ];
}
export function mixOklab(hexA, hexB, pctB) {
  const t = pctB / 100;
  const A = rgbToOklab(hexToRgb(hexA));
  const B = rgbToOklab(hexToRgb(hexB));
  const [r, g, b] = oklabToRgb([
    A[0] * (1 - t) + B[0] * t,
    A[1] * (1 - t) + B[1] * t,
    A[2] * (1 - t) + B[2] * t,
  ]);
  return '#' + [r, g, b].map((v) => v.toString(16).padStart(2, '0')).join('');
}

export const TOKENS = {
  surface: '#FFFFFF',
  ink: '#141916',
  accent: '#15613B',
};

export const ROLES = {
  top: TOKENS.surface,
  left: mixOklab(TOKENS.surface, TOKENS.ink, 4),
  right: mixOklab(TOKENS.surface, TOKENS.ink, 9),
  edge: mixOklab(TOKENS.surface, TOKENS.ink, 38),
  etch: mixOklab(TOKENS.surface, TOKENS.ink, 19),
  // Accent state (newly installed / highlighted parts)
  acTop: mixOklab(TOKENS.surface, TOKENS.accent, 8),
  acLeft: mixOklab(TOKENS.surface, TOKENS.accent, 16),
  acRight: mixOklab(TOKENS.surface, TOKENS.accent, 26),
  acEdge: TOKENS.accent,
  acEtch: mixOklab(TOKENS.surface, TOKENS.accent, 42),
  // Subtle recessed / dark electronic detail (OLED glass, PCB chips — still neutral!)
  darkTop: mixOklab(TOKENS.surface, TOKENS.ink, 14),
  darkLeft: mixOklab(TOKENS.surface, TOKENS.ink, 20),
  darkRight: mixOklab(TOKENS.surface, TOKENS.ink, 28),
  // Labels
  name: mixOklab(TOKENS.surface, TOKENS.ink, 58),
  value: TOKENS.ink,
};

export function baseStyles(strokeWidth = 0.95) {
  return `<style>
  .iso {
    stroke-width: ${strokeWidth};
    stroke-linecap: round;
    stroke-linejoin: round;
    font-family: "Inter", sans-serif;
    font-size: 10px;
  }
  .top { fill: ${ROLES.top}; stroke: ${ROLES.edge}; }
  .left { fill: ${ROLES.left}; stroke: none; }
  .right { fill: ${ROLES.right}; stroke: none; }
  .edges, .rim, .cable { fill: none; stroke: ${ROLES.edge}; }
  .etch { fill: none; stroke: ${ROLES.etch}; }
  .etch-fill { fill: ${ROLES.left}; stroke: ${ROLES.etch}; }
  .dark .top { fill: ${ROLES.darkTop}; stroke: ${ROLES.edge}; }
  .dark .left { fill: ${ROLES.darkLeft}; }
  .dark .right { fill: ${ROLES.darkRight}; }
  .accent .top { fill: ${ROLES.acTop}; stroke: ${ROLES.acEdge}; }
  .accent .left { fill: ${ROLES.acLeft}; }
  .accent .right { fill: ${ROLES.acRight}; }
  .accent .edges, .accent .rim { stroke: ${ROLES.acEdge}; }
  .accent .etch { stroke: ${ROLES.acEtch}; }
  .accent .etch-fill { fill: ${ROLES.acLeft}; stroke: ${ROLES.acEdge}; }
  .accent .dark .top { fill: ${ROLES.acRight}; stroke: ${ROLES.acEdge}; }
  .accent .dark .left { fill: ${mixOklab(TOKENS.surface, TOKENS.accent, 34)}; }
  .accent .dark .right { fill: ${mixOklab(TOKENS.surface, TOKENS.accent, 44)}; }
  .dashed .top, .dashed .edges { stroke-dasharray: 3 2.5; }
  .guide { fill: none; stroke: ${ROLES.acEdge}; stroke-dasharray: 3.5 3; }
  .guide-head { fill: ${ROLES.acEdge}; stroke: none; }
  .wire { fill: none; stroke: ${ROLES.acEdge}; stroke-width: ${(strokeWidth * 1.45).toFixed(2)}; }
  .wire-bg { fill: none; stroke: ${ROLES.edge}; stroke-width: ${(strokeWidth * 1.35).toFixed(2)}; }
  .light { fill: ${ROLES.acEdge}; stroke: none; }
  .leader { fill: none; stroke: ${ROLES.edge}; stroke-width: ${(strokeWidth * 0.85).toFixed(2)}; }
  .leader-ac { fill: none; stroke: ${ROLES.acEdge}; stroke-width: ${(strokeWidth * 0.85).toFixed(2)}; }
  .anchor { fill: ${ROLES.top}; stroke: ${ROLES.edge}; }
  .anchor-ac { fill: ${ROLES.top}; stroke: ${ROLES.acEdge}; }
  .name { font-family: "Inter", sans-serif; font-size: 9.5px; font-weight: 600; fill: ${ROLES.value}; }
  .name-ac { font-family: "Inter", sans-serif; font-size: 9.5px; font-weight: 700; fill: ${ROLES.acEdge}; }
  .value { font-family: "IBM Plex Mono", monospace; font-size: 8.5px; fill: ${ROLES.name}; }
  .face-lbl { font-family: "IBM Plex Mono", monospace; fill: ${ROLES.name}; }
  .face-lbl-ac { font-family: "IBM Plex Mono", monospace; fill: ${ROLES.acEdge}; }
</style>`;
}

/** Paint a solid in exact back-to-front face order: left, right, edges, top. */
export function solid({ left, right, edges, top }, extra = '', cls = '') {
  const inner = `${left ? `<path class="left" d="${left}"/>` : ''}${right ? `<path class="right" d="${right}"/>` : ''}${edges ? `<path class="edges" d="${edges}"/>` : ''}${top ? `<path class="top" d="${top}"/>` : ''}${extra}`;
  return cls ? `<g class="${cls}">${inner}</g>` : inner;
}

/** Paint an open box with clipped interior contents. */
export function paintOpenBox(box, clipId, innerContent = '', cls = '') {
  const content = `${solid(box.outer)}<g clip-path="url(#${clipId})"><path class="right" d="${box.innerRight}"/><path class="left" d="${box.innerLeft}"/><path class="left" d="${box.floor}"/><path class="edges" d="${box.innerEdges}"/>${innerContent}</g><path class="rim" d="${box.rim}"/>`;
  return cls ? `<g class="${cls}">${content}</g>` : content;
}

/**
 * Horizontal cylinder along +y (from y0 to y0 + len, centred on (cx, cz), radius r).
 * Every point computed through k.iso().
 */
export function cylY(k, cx, y0, len, cz, r, n = 18, cls = '') {
  const y1 = y0 + len;
  const pt = (y, a) => k.iso(cx + r * Math.cos(a), y, cz + r * Math.sin(a));
  const a0 = -Math.PI / 4; // lower-right silhouette
  const aMid = Math.PI / 5; // seam between right (+x) and top (+z)
  const a1 = (3 * Math.PI) / 4; // upper-left silhouette
  const arc = (y, from, to, steps) =>
    Array.from({ length: steps + 1 }, (_, i) => pt(y, from + ((to - from) * i) / steps));

  const rightBack = arc(y0, a0, aMid, Math.max(4, Math.round(n / 3)));
  const rightFront = arc(y1, a0, aMid, Math.max(4, Math.round(n / 3)));
  const topBack = arc(y0, aMid, a1, Math.max(6, Math.round(n / 2)));
  const topFront = arc(y1, aMid, a1, Math.max(6, Math.round(n / 2)));

  const rightFace = k.pathOf([...rightBack, ...rightFront.slice().reverse()]);
  const topFace = k.pathOf([...topBack, ...topFront.slice().reverse()]);
  const backArc = k.pathOf(arc(y0, a0, a1, n), false);
  const edges = backArc + k.seg(pt(y0, a0), pt(y1, a0)) + k.seg(pt(y0, a1), pt(y1, a1));
  const cap = k.ring('y', [cx, y1, cz], r, n + 6);

  const inner = `<path class="right" d="${rightFace}"/><path class="top" style="stroke:none" d="${topFace}"/><path class="edges" d="${edges}"/><path class="left" d="${cap}"/><path class="edges" d="${cap}"/>`;
  return cls ? `<g class="${cls}">${inner}</g>` : inner;
}

/**
 * Horizontal cylinder along +x (from x0 to x0 + len, centred on (cy, cz), radius r).
 * Every point computed through k.iso().
 */
export function cylX(k, x0, len, cy, cz, r, n = 18, cls = '') {
  const x1 = x0 + len;
  const pt = (x, a) => k.iso(x, cy + r * Math.cos(a), cz + r * Math.sin(a));
  const a0 = -Math.PI / 4;
  const aMid = Math.PI / 5;
  const a1 = (3 * Math.PI) / 4;
  const arc = (x, from, to, steps) =>
    Array.from({ length: steps + 1 }, (_, i) => pt(x, from + ((to - from) * i) / steps));

  const leftBack = arc(x0, a0, aMid, Math.max(4, Math.round(n / 3)));
  const leftFront = arc(x1, a0, aMid, Math.max(4, Math.round(n / 3)));
  const topBack = arc(x0, aMid, a1, Math.max(6, Math.round(n / 2)));
  const topFront = arc(x1, aMid, a1, Math.max(6, Math.round(n / 2)));

  const leftFace = k.pathOf([...leftBack, ...leftFront.slice().reverse()]);
  const topFace = k.pathOf([...topBack, ...topFront.slice().reverse()]);
  const backArc = k.pathOf(arc(x0, a0, a1, n), false);
  const edges = backArc + k.seg(pt(x0, a0), pt(x1, a0)) + k.seg(pt(x0, a1), pt(x1, a1));
  const cap = k.ring('x', [x1, cy, cz], r, n + 6);

  const inner = `<path class="left" d="${leftFace}"/><path class="top" style="stroke:none" d="${topFace}"/><path class="edges" d="${edges}"/><path class="right" d="${cap}"/><path class="edges" d="${cap}"/>`;
  return cls ? `<g class="${cls}">${inner}</g>` : inner;
}

/** Hexagonal prism along +y (e.g. cable gland flange / locknut on bottom wall). */
export function hexY(k, cx, y0, len, cz, af, cls = '') {
  const r = af / 2 / Math.cos(Math.PI / 6);
  const pts = Array.from({ length: 6 }, (_, i) => {
    const a = ((30 + 60 * i) * Math.PI) / 180;
    return [cx + r * Math.cos(a), cz + r * Math.sin(a)];
  });
  const y1 = y0 + len;
  let right = '', top = '', edges = '';
  for (let i = 0; i < 6; i++) {
    const [ax, az] = pts[i];
    const [bx, bz] = pts[(i + 1) % 6];
    // Outward normal in xz plane (CCW pts -> outward normal is (bz-az, ax-bx))
    const nx = bz - az;
    const nz = ax - bx;
    // Viewer looks from (+x, +y, +z), so faces with nx + nz > 0 are visible
    if (nx + nz > 1e-6) {
      const f = k.face([
        [ax, y0, az],
        [bx, y0, bz],
        [bx, y1, bz],
        [ax, y1, az],
      ]);
      if (nx > nz) right += f;
      else top += f;
      edges += k.seg(k.iso(ax, y0, az), k.iso(bx, y0, bz));
      edges += k.seg(k.iso(ax, y0, az), k.iso(ax, y1, az));
      edges += k.seg(k.iso(bx, y0, bz), k.iso(bx, y1, bz));
    }
  }
  const cap = k.face(pts.map(([x, z]) => [x, y1, z]));
  const inner = `<path class="right" d="${right}"/><path class="top" style="stroke:none" d="${top}"/><path class="edges" d="${edges}"/><path class="left" d="${cap}"/><path class="edges" d="${cap}"/>`;
  return cls ? `<g class="${cls}">${inner}</g>` : inner;
}

/** Upright screw (axis along +z, tip at zTip, head on top). */
export function screwZ(k, cx, cy, zTip, len, d = 3, cls = 'accent') {
  const rShaft = d / 2;
  const rHead = d * 0.92;
  const hHead = d * 0.65;
  const shaft = k.cylinder({ x: cx, y: cy, z: zTip, radius: rShaft, h: len });
  const head = k.cylinder({ x: cx, y: cy, z: zTip + len, radius: rHead, h: hHead });
  const zTop = zTip + len + hHead;
  const s = rHead * 0.52;
  const cross =
    k.seg(k.iso(cx - s, cy, zTop), k.iso(cx + s, cy, zTop)) +
    k.seg(k.iso(cx, cy - s, zTop), k.iso(cx, cy + s, zTop));
  return `<g class="${cls}">${solid(shaft)}${solid(head)}<path class="etch" d="${cross}"/></g>`;
}

/** Dashed assembly trajectory line with crisp directional arrowhead in world coords. */
export function axisGuide(k, p0, p1, arrow = true) {
  const a = k.iso(...p0);
  const b = k.iso(...p1);
  let head = '';
  if (arrow) {
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const L = Math.hypot(dx, dy) || 1;
    const ux = dx / L, uy = dy / L;
    const px = -uy, py = ux;
    const hl = 6.5, hw = 2.6;
    const tip = b;
    const left = [b[0] - ux * hl + px * hw, b[1] - uy * hl + py * hw];
    const right = [b[0] - ux * hl - px * hw, b[1] - uy * hl - py * hw];
    head = `<path class="guide-head" d="M${tip[0].toFixed(1)} ${tip[1].toFixed(1)}L${left[0].toFixed(1)} ${left[1].toFixed(1)}L${right[0].toFixed(1)} ${right[1].toFixed(1)}Z"/>`;
  }
  return `<path class="guide" d="${k.seg(a, b)}"/>${head}`;
}

/** Outside label running straight up to the top label row. */
export function labelTop(k, worldPt, side, labelRow, name, value = '', accent = false) {
  const [x, y] = k.iso(...worldPt);
  const tx = side === 'end' ? x - 7 : x + 7;
  const lCls = accent ? 'leader-ac' : 'leader';
  const aCls = accent ? 'anchor-ac' : 'anchor';
  const nCls = accent ? 'name-ac' : 'name';
  return `
  <line class="${lCls}" x1="${x.toFixed(1)}" y1="${y.toFixed(1)}" x2="${x.toFixed(1)}" y2="${(labelRow - 6).toFixed(1)}"/>
  <circle class="${aCls}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.3"/>
  <text class="${nCls}" x="${tx.toFixed(1)}" y="${value ? 12 : 18}" text-anchor="${side}">${escXml(name)}</text>
  ${value ? `<text class="value" x="${tx.toFixed(1)}" y="24" text-anchor="${side}">${escXml(value)}</text>` : ''}`;
}

/** Outside label running sideways to a left or right column (ideal for exploded stacks). */
export function labelSide(k, worldPt, colX, side, name, value = '', accent = false, yOverride = null) {
  const [ax, ay] = k.iso(...worldPt);
  const ly = yOverride !== null ? yOverride : ay;
  const elbowX = side === 'start' ? colX - 10 : colX + 10;
  const tx = side === 'start' ? colX : colX;
  const lCls = accent ? 'leader-ac' : 'leader';
  const aCls = accent ? 'anchor-ac' : 'anchor';
  const nCls = accent ? 'name-ac' : 'name';
  const path =
    Math.abs(ly - ay) < 0.5
      ? `M${ax.toFixed(1)} ${ay.toFixed(1)}L${elbowX.toFixed(1)} ${ly.toFixed(1)}`
      : `M${ax.toFixed(1)} ${ay.toFixed(1)}L${(elbowX + (side === 'start' ? -10 : 10)).toFixed(1)} ${ay.toFixed(1)}L${elbowX.toFixed(1)} ${ly.toFixed(1)}`;
  return `
  <path class="${lCls}" d="${path}"/>
  <circle class="${aCls}" cx="${ax.toFixed(1)}" cy="${ay.toFixed(1)}" r="2.2"/>
  <text class="${nCls}" x="${tx.toFixed(1)}" y="${(ly + (value ? -1.5 : 3.5)).toFixed(1)}" text-anchor="${side}">${escXml(name)}</text>
  ${value ? `<text class="value" x="${tx.toFixed(1)}" y="${(ly + 10).toFixed(1)}" text-anchor="${side}">${escXml(value)}</text>` : ''}`;
}

/**
 * Automatic non-overlapping top-row label layout.
 * Computes exact label slots inside [6, width - 6] with >= 14 px gaps,
 * using straight vertical leaders (or a crisp top elbow when anchors are close).
 *
 * @param {object} k isometric kernel
 * @param {Array<{ pt: number[], name: string, value?: string, accent?: boolean }>} items
 * @param {number} labelRow height of top label band in px
 * @param {number} width total SVG width in px
 */
export function layoutTopLabels(k, items, labelRow, width) {
  if (!items.length) return '';
  const estW = (it) => Math.max(it.name.length * 5.6, (it.value || '').length * 5.1) + 6;
  const nodes = items
    .map((it) => {
      const [ax, ay] = k.iso(...it.pt);
      return { ...it, ax, ay, tw: estW(it) };
    })
    .sort((a, b) => a.ax - b.ax);

  const margin = 6;
  const gap = 14;

  // Special clean case: 1 label
  if (nodes.length === 1) {
    const n = nodes[0];
    const fitsRight = n.ax + 7 + n.tw <= width - margin;
    const side = fitsRight ? 'start' : 'end';
    return labelTop(k, n.pt, side, labelRow, n.name, n.value || '', !!n.accent);
  }

  // General case (2+ labels): assign each label a horizontal box [lx, lx + tw]
  // centered near its anchor, then resolve overlaps left-to-right and clamp to [margin, width - margin].
  const boxes = nodes.map((n) => ({
    ...n,
    lx: Math.max(margin, Math.min(width - margin - n.tw, n.ax - n.tw / 2)),
  }));

  // Forward pass: push overlapping boxes right
  for (let i = 1; i < boxes.length; i++) {
    const minX = boxes[i - 1].lx + boxes[i - 1].tw + gap;
    if (boxes[i].lx < minX) boxes[i].lx = minX;
  }
  // If rightmost overflows, push backward left
  const last = boxes[boxes.length - 1];
  if (last.lx + last.tw > width - margin) {
    last.lx = width - margin - last.tw;
    for (let i = boxes.length - 2; i >= 0; i--) {
      const maxX = boxes[i + 1].lx - gap - boxes[i].tw;
      if (boxes[i].lx > maxX) boxes[i].lx = maxX;
    }
  }
  // Final left clamp
  if (boxes[0].lx < margin) boxes[0].lx = margin;

  const yTop = labelRow - 6;
  const yElbow = labelRow + 4;
  return boxes
    .map((b) => {
      const lCls = b.accent ? 'leader-ac' : 'leader';
      const aCls = b.accent ? 'anchor-ac' : 'anchor';
      const nCls = b.accent ? 'name-ac' : 'name';
      // Pick leader attach X inside [b.lx, b.lx + b.tw] closest to anchor b.ax
      const attachX = Math.max(b.lx + 3, Math.min(b.lx + b.tw - 3, b.ax));
      const straight = Math.abs(attachX - b.ax) < 2.5;
      const leaderPath = straight
        ? `M${b.ax.toFixed(1)} ${b.ay.toFixed(1)}L${b.ax.toFixed(1)} ${yTop.toFixed(1)}`
        : `M${b.ax.toFixed(1)} ${b.ay.toFixed(1)}L${b.ax.toFixed(1)} ${Math.min(b.ay - 4, yElbow).toFixed(1)}L${attachX.toFixed(1)} ${yTop.toFixed(1)}`;
      return `
  <path class="${lCls}" d="${leaderPath}"/>
  <circle class="${aCls}" cx="${b.ax.toFixed(1)}" cy="${b.ay.toFixed(1)}" r="2.3"/>
  <text class="${nCls}" x="${b.lx.toFixed(1)}" y="${b.value ? 12 : 18}" text-anchor="start">${escXml(b.name)}</text>
  ${b.value ? `<text class="value" x="${b.lx.toFixed(1)}" y="24" text-anchor="start">${escXml(b.value)}</text>` : ''}`;
    })
    .join('');
}

/**
 * Automatic non-overlapping right-column side label layout (for exploded stacks).
 * Enforces >= minGap vertical separation between labels with crisp elbow leaders.
 */
export function layoutSideLabels(k, items, colX, height, { minGap = 28, padY = 16 } = {}) {
  if (!items.length) return '';
  const nodes = items
    .map((it) => {
      const [ax, ay] = k.iso(...it.pt);
      return { ...it, ax, ay, ly: Math.max(padY, Math.min(height - padY, ay)) };
    })
    .sort((a, b) => a.ay - b.ay);

  // Forward pass: push down
  for (let i = 1; i < nodes.length; i++) {
    if (nodes[i].ly < nodes[i - 1].ly + minGap) {
      nodes[i].ly = nodes[i - 1].ly + minGap;
    }
  }
  // Backward pass if bottom overflows
  const last = nodes[nodes.length - 1];
  if (last.ly > height - padY) {
    last.ly = height - padY;
    for (let i = nodes.length - 2; i >= 0; i--) {
      if (nodes[i].ly > nodes[i + 1].ly - minGap) {
        nodes[i].ly = nodes[i + 1].ly - minGap;
      }
    }
  }

  return nodes
    .map((n) => labelSide(k, n.pt, colX, 'start', n.name, n.value || '', !!n.accent, n.ly))
    .join('');
}

export function escXml(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

export function svgDoc({ width, height, defs = '', body = '', strokeWidth = 0.95 }) {
  return `<svg xmlns="http://www.w3.org/2000/svg" class="iso" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}">
${baseStyles(strokeWidth)}
${defs ? `<defs>\n${defs}\n</defs>` : ''}
${body}
</svg>\n`;
}
