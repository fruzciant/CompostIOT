/**
 * Mallas y movimientos. Todo está en milímetros y en las coordenadas de ensamble del CAD
 * (mano derecha). El paso a los ejes del núcleo isométrico se hace una sola vez, en motor.mjs.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const GEO = path.join(path.dirname(fileURLToPath(import.meta.url)), '.geo');
const cache = new Map();

/** Lee una malla de .geo/ y le agrega normales y aristas (una sola vez por pieza). */
export function cargar(nombre) {
  if (typeof nombre !== 'string') return nombre;
  if (!cache.has(nombre)) {
    const ruta = path.join(GEO, `${nombre}.json`);
    if (!fs.existsSync(ruta)) throw new Error(`Falta la geometría ${nombre}: ejecuta iso/generar.sh`);
    cache.set(nombre, preparar({ nombre, ...JSON.parse(fs.readFileSync(ruta)) }));
  }
  return cache.get(nombre);
}
export const existe = (nombre) => fs.existsSync(path.join(GEO, `${nombre}.json`));

function preparar(m) {
  const v = Float64Array.from(m.v, (q) => q / 1000);
  const t = Uint32Array.from(m.t);
  const nt = t.length / 3;
  const n = new Float64Array(nt * 3);
  for (let i = 0; i < nt; i++) {
    const [a, b, c] = [t[3 * i] * 3, t[3 * i + 1] * 3, t[3 * i + 2] * 3];
    const [ux, uy, uz] = [v[b] - v[a], v[b + 1] - v[a + 1], v[b + 2] - v[a + 2]];
    const [wx, wy, wz] = [v[c] - v[a], v[c + 1] - v[a + 1], v[c + 2] - v[a + 2]];
    const [x, y, z] = [uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx];
    const L = Math.hypot(x, y, z) || 1;
    n.set([x / L, y / L, z / L], 3 * i);
  }
  const grabada = new Set(m.g || []);
  // Caras grabadas: alto de su renglón en mm (0 = no es texto)
  const tinta = Float32Array.from(m.f, (f) => (grabada.has(f) ? m.alto[f] : 0));
  const nv = v.length / 3;
  const mapa = new Map();
  const ar = [];
  for (let i = 0; i < nt; i++) {
    for (let k = 0; k < 3; k++) {
      const [a, b] = [t[3 * i + k], t[3 * i + ((k + 1) % 3)]];
      const clave = Math.min(a, b) * nv + Math.max(a, b);
      const j = mapa.get(clave);
      if (j === undefined) {
        mapa.set(clave, ar.length);
        ar.push({ a, b, t1: i, t2: -1, viva: false });
      } else if (ar[j].t2 < 0) ar[j].t2 = i;
    }
  }
  const COS = Math.cos((30 * Math.PI) / 180);
  let sueltas = 0;
  for (const e of ar) {
    if (e.t2 < 0) { sueltas++; continue; }
    const [p, q] = [3 * e.t1, 3 * e.t2];
    const cos = n[p] * n[q] + n[p + 1] * n[q + 1] + n[p + 2] * n[q + 2];
    // Arista viva: dos caras BREP distintas que doblan más de 30°
    e.viva = m.f[e.t1] !== m.f[e.t2] && cos < COS;
  }
  return { ...m, v, t, n, tinta, aristas: ar.filter((e) => e.t2 >= 0), sueltas };
}

// --- Movimientos rígidos: matrices 3 × 4 por filas ---------------------------------------
export const quieto = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
export const mover = (dx, dy, dz) => [1, 0, 0, dx, 0, 1, 0, dy, 0, 0, 1, dz];
export function giro(eje, grados, [cx, cy, cz] = [0, 0, 0]) {
  const L = Math.hypot(...eje);
  const [x, y, z] = eje.map((q) => q / L);
  const [c, s] = [Math.cos((grados * Math.PI) / 180), Math.sin((grados * Math.PI) / 180)];
  const C = 1 - c;
  const r = [
    c + x * x * C, x * y * C - z * s, x * z * C + y * s,
    y * x * C + z * s, c + y * y * C, y * z * C - x * s,
    z * x * C - y * s, z * y * C + x * s, c + z * z * C,
  ];
  const d = [0, 1, 2].map((i) => [cx, cy, cz][i] - r[3 * i] * cx - r[3 * i + 1] * cy - r[3 * i + 2] * cz);
  return [r[0], r[1], r[2], d[0], r[3], r[4], r[5], d[1], r[6], r[7], r[8], d[2]];
}
export const aplicar = (m, [x, y, z]) => [
  m[0] * x + m[1] * y + m[2] * z + m[3],
  m[4] * x + m[5] * y + m[6] * z + m[7],
  m[8] * x + m[9] * y + m[10] * z + m[11],
];
/** componer(a, b): primero a, después b. */
export function componer(...ms) {
  return ms.reduce((a, b) => {
    const o = [];
    for (let i = 0; i < 3; i++) {
      for (let j = 0; j < 4; j++) {
        o.push(b[4 * i] * a[j] + b[4 * i + 1] * a[4 + j] + b[4 * i + 2] * a[8 + j] + (j === 3 ? b[4 * i + 3] : 0));
      }
    }
    return o;
  });
}

// --- Cables: un tubo a lo largo de una ruta con esquinas redondeadas ----------------------
export function tubo(puntos, r, curva = 6) {
  const resta = (a, b) => a.map((q, i) => q - b[i]);
  const largo = (a) => Math.hypot(...a);
  const uni = (a) => a.map((q) => q / largo(a));
  const ruta = [puntos[0]];
  for (let i = 1; i < puntos.length - 1; i++) {
    const [p, a, b] = [puntos[i], resta(puntos[i - 1], puntos[i]), resta(puntos[i + 1], puntos[i])];
    const c = Math.min(curva, largo(a) * 0.49, largo(b) * 0.49);
    const [p0, p1] = [uni(a), uni(b)].map((u) => p.map((q, k) => q + u[k] * c));
    for (let s = 0; s <= 8; s++) {
      const w = s / 8;
      ruta.push(p.map((q, k) => (1 - w) ** 2 * p0[k] + 2 * w * (1 - w) * q + w * w * p1[k]));
    }
  }
  ruta.push(puntos.at(-1));
  const N = 14;
  const cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  let u = null;
  const v = [];
  const t = [];
  const f = [];
  ruta.forEach((p, i) => {
    const d = uni(resta(ruta[Math.min(i + 1, ruta.length - 1)], ruta[Math.max(i - 1, 0)]));
    if (!u) u = uni(cruz(d, Math.abs(d[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0]));
    const w = uni(cruz(d, u));
    u = uni(cruz(w, d));
    for (let k = 0; k < N; k++) {
      const [c, s] = [Math.cos((2 * Math.PI * k) / N), Math.sin((2 * Math.PI * k) / N)];
      v.push(...p.map((q, j) => (q + r * (c * u[j] + s * w[j])) * 1000));
    }
    if (i) {
      for (let k = 0; k < N; k++) {
        const [a, b] = [(i - 1) * N + k, (i - 1) * N + ((k + 1) % N)];
        t.push(a, b, b + N, a, b + N, a + N);
        f.push(0, 0);
      }
    }
  });
  const [ini, fin] = [v.length / 3, v.length / 3 + 1];
  v.push(...ruta[0].map((q) => q * 1000), ...ruta.at(-1).map((q) => q * 1000));
  const base = (ruta.length - 1) * N;
  for (let k = 0; k < N; k++) {
    t.push(ini, (k + 1) % N, k, fin, base + k, base + ((k + 1) % N));
    f.push(1, 2);
  }
  return preparar({ nombre: 'tubo', v, t, f, g: [], cil: [] });
}
