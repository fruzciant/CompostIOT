/**
 * Coloca los rótulos fuera del dibujo. El ancla se busca entre los puntos VISIBLES de la pieza
 * nombrada (nunca se escribe a mano) y la línea sale recta: hacia arriba o hacia abajo, o hacia una
 * columna a la derecha en los despieces. Entre las combinaciones sin choques gana la que menos cruza.
 */
import fs from 'node:fs';

export const NOMBRE = { archivo: 'Inter-SemiBold.ttf', cuerpo: 8.5 };
export const VALOR = { archivo: 'IBMPlexMono-Regular.ttf', cuerpo: 7.2 };
const fuentes = new Map();

/** Avances de una fuente TrueType (tablas cmap 4 y hmtx): basta para medir un renglón. */
function fuente(archivo) {
  if (fuentes.has(archivo)) return fuentes.get(archivo);
  const b = fs.readFileSync(new URL(`../fonts/${archivo}`, import.meta.url));
  const tabla = {};
  for (let i = 0; i < b.readUInt16BE(4); i++) tabla[b.toString('latin1', 12 + 16 * i, 16 + 16 * i)] = b.readUInt32BE(20 + 16 * i);
  const nh = b.readUInt16BE(tabla.hhea + 34);
  const em = b.readUInt16BE(tabla.head + 18);
  let s = 0;
  for (let i = 0; i < b.readUInt16BE(tabla.cmap + 2); i++) {
    const o = tabla.cmap + b.readUInt32BE(tabla.cmap + 8 + 8 * i);
    if (b.readUInt16BE(o) === 4) s = o;
  }
  const n = b.readUInt16BE(s + 6);
  const glifo = (c) => {
    for (let i = 0; i < n; i += 2) {
      if (c > b.readUInt16BE(s + 14 + i)) continue;
      const ini = b.readUInt16BE(s + 16 + n + i);
      if (c < ini) return 0;
      const ro = s + 16 + 3 * n + i;
      const r = b.readUInt16BE(ro);
      const d = b.readUInt16BE(s + 16 + 2 * n + i);
      return r ? b.readUInt16BE(ro + r + 2 * (c - ini)) : (c + d) & 0xffff;
    }
    return 0;
  };
  const f = (c) => b.readUInt16BE(tabla.hmtx + 4 * Math.min(glifo(c), nh - 1)) / em;
  fuentes.set(archivo, f);
  return f;
}
export const anchoTexto = (t, { archivo, cuerpo }) => [...t].reduce((s, c) => s + fuente(archivo)(c.codePointAt(0)), 0) * cuerpo;

export function colocar({ items, piezas, quien, tono, cadenas, W, SS, ancho, alto, lado, k, vista, total, nombre }) {
  const vacio = { puestas: [], minX: 0, minY: 0, maxX: ancho, maxY: alto };
  if (!items.length) return vacio;
  // Varias piezas pueden compartir nombre (los cuatro tornillos): cualquiera de ellas sirve de ancla
  const grupo = piezas.map((p) => piezas.findIndex((q) => q.id === p.id));
  const de = new Int16Array(ancho * alto);
  const letra = new Uint8Array(ancho * alto); // cruzar un texto grabado cuesta caro
  for (let y = 0; y < alto; y++) for (let x = 0; x < ancho; x++) {
    const q = quien[(y * SS + 3) * W + x * SS + 3];
    de[y * ancho + x] = q < 0 ? -1 : grupo[q];
    letra[y * ancho + x] = tono[(y * SS + 3) * W + x * SS + 3] % 4 === 0 && q >= 0 ? 40 : 0;
  }

  // Las líneas dibujadas cuentan como borde: el ancla busca un claro, no el canto de un agujero
  const raya = new Uint8Array(ancho * alto);
  for (const { pts } of cadenas) {
    for (let i = 1; i < pts.length; i++) {
      const [a, b] = [pts[i - 1], pts[i]];
      const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5) || 1;
      for (let j = 0; j <= n; j++) {
        const [x, y] = [0, 1].map((q) => Math.floor(a[q] + ((b[q] - a[q]) * j) / n));
        if (x >= 0 && y >= 0 && x < ancho && y < alto) raya[y * ancho + x] = 1;
      }
    }
  }

  const FILA = 21;
  const lista = items.map((it) => {
    const id = piezas.findIndex((p) => p.id === it.a);
    if (id < 0) throw new Error(`${nombre}: la etiqueta «${it.nombre}» nombra una pieza que no está (${it.a})`);
    // Distancia de cada punto visible de la pieza a su borde visible
    const d = new Float32Array(ancho * alto);
    const en = (x, y) => (x < 0 || y < 0 || x >= ancho || y >= alto ? 0 : d[y * ancho + x]);
    for (let y = 0; y < alto; y++) for (let x = 0; x < ancho; x++) {
      if (de[y * ancho + x] === id && !raya[y * ancho + x] && !letra[y * ancho + x]) d[y * ancho + x] = Math.min(en(x - 1, y) + 1, en(x, y - 1) + 1, en(x - 1, y - 1) + 1.4, en(x + 1, y - 1) + 1.4);
    }
    let max = 0;
    for (let y = alto - 1; y >= 0; y--) for (let x = ancho - 1; x >= 0; x--) {
      const q = y * ancho + x;
      if (!d[q]) continue;
      d[q] = Math.min(d[q], en(x + 1, y) + 1, en(x, y + 1) + 1, en(x + 1, y + 1) + 1.4, en(x - 1, y + 1) + 1.4);
      max = Math.max(max, d[q]);
    }
    if (!max) throw new Error(`${nombre}: «${it.nombre}» no se ve en la figura; no se puede etiquetar`);
    const c = it.cerca && k.iso(...vista(it.cerca));
    const mejores = new Map();
    for (let y = 0; y < alto; y++) for (let x = 0; x < ancho; x++) {
      const q = d[y * ancho + x];
      if (q < Math.min(max, 3.4)) continue;
      const lejos = c ? Math.hypot(x - c[0], y - c[1]) : 0;
      if (c && lejos > (it.radio || 9)) continue;
      const paso = (q2) => { const o = de[q2]; return o < 0 ? 0 : (o === id ? 0.15 : 1) + letra[q2]; };
      for (const dir of lado ? [0] : [-1, 1]) {
        let cruza = 0;
        if (lado) for (let i = x; i < ancho; i++) cruza += paso(y * ancho + i);
        else for (let j = y; j >= 0 && j < alto; j += dir) cruza += paso(j * ancho + x);
        const costo = cruza - 2 * Math.min(q, 6) + 3 * lejos + (lado ? 0 : 0.08 * (dir < 0 ? y : alto - y) + (dir > 0 ? 18 : 0));
        const b = `${Math.floor((lado ? y : x) / 3)},${dir}`;
        if (!mejores.has(b) || mejores.get(b).costo > costo) mejores.set(b, { x: x + 3.5 / SS, y: y + 3.5 / SS, costo, dir });
      }
    }
    if (!mejores.size) throw new Error(`${nombre}: «${it.nombre}» no se ve cerca del punto pedido`);
    const ops = [];
    for (const m of mejores.values()) {
      if (lado) {
        if (m.y > 8 && m.y < alto - 8) ops.push({ ...m, it, y0: m.y - 8, y1: m.y + 9, x0: 0, x1: 1, fila: 0 });
      } else {
        const holgura = Math.max(0, total - ancho) / 2;
        for (const fila of [0, 1, 2, 3]) for (const s of [1, -1]) {
          const x0 = s > 0 ? m.x + 3 : m.x - 4 - it.ancho;
          const x1 = s > 0 ? m.x + 4 + it.ancho : m.x - 3;
          if (x0 < -holgura || x1 > ancho + holgura) continue;
          ops.push({ ...m, it, x0, x1, fila, s, costo: m.costo + [0, 14, 34, 60][fila] });
        }
      }
    }
    return ops.sort((a, b) => a.costo - b.costo);
  }).sort((a, b) => a.length - b.length);

  const choca = (a, b) => {
    if (lado) return Math.abs(a.y - b.y) < FILA;
    if (Math.abs(a.x - b.x) < 6) return true;
    if (a.dir !== b.dir) return false;
    if (a.fila === b.fila) return Math.min(a.x, a.x0) < Math.max(b.x, b.x1) + 9 && Math.min(b.x, b.x0) < Math.max(a.x, a.x1) + 9;
    const [bajo, altoF] = a.fila < b.fila ? [a, b] : [b, a];
    return altoF.x > bajo.x0 - 3 && altoF.x < bajo.x1 + 3;
  };
  let mejor = null;
  let nodos = 0;
  const minimo = lista.map((l) => (l.length ? l[0].costo : Infinity));
  const resto = minimo.map((_, i) => minimo.slice(i).reduce((s, q) => s + q, 0));
  const busca = (i, puestas, costo) => {
    if (i === lista.length) { mejor = { puestas: [...puestas], costo }; return; }
    for (const o of lista[i]) {
      if (nodos++ > 4e6) return;
      if (mejor && costo + o.costo + (resto[i + 1] || 0) >= mejor.costo) return;
      if (puestas.some((p) => choca(p, o))) continue;
      busca(i + 1, [...puestas, o], costo + o.costo);
    }
  };
  busca(0, [], 0);
  if (!mejor) throw new Error(`${nombre}: los rótulos no caben sin solaparse`);

  const out = { ...vacio, puestas: [] };
  for (const o of mejor.puestas) {
    const { it } = o;
    if (lado) {
      const tx = ancho + 9;
      out.puestas.push({ ...it, ancla: [o.x, o.y], desde: [o.x + 2, o.y], hasta: [tx - 4, o.y], tx, ty: it.valor ? o.y - 0.6 : o.y + 2.7, lado: 'start', nuevo: it.nuevo ?? !!piezas.find((p) => p.id === it.a).nuevo });
      out.maxX = Math.max(out.maxX, tx + it.ancho + 1);
    } else {
      const base = -3 - o.fila * FILA;
      const ty = o.dir < 0 ? (it.valor ? base - 10.4 : base - 1.8) : alto + 9 + o.fila * FILA;
      out.puestas.push({ ...it, ancla: [o.x, o.y], desde: [o.x, o.y + 2 * o.dir], hasta: [o.x, o.dir < 0 ? ty - 5.5 : ty + (it.valor ? 8.4 : 0)], tx: o.x + 4 * o.s, ty, lado: o.s > 0 ? 'start' : 'end', nuevo: it.nuevo ?? !!piezas.find((p) => p.id === it.a).nuevo });
      if (o.dir < 0) out.minY = Math.min(out.minY, ty - 8.5);
      else out.maxY = Math.max(out.maxY, ty + (it.valor ? 11 : 3));
      out.minX = Math.min(out.minX, o.x0 - 1);
      out.maxX = Math.max(out.maxX, o.x1 + 1);
    }
  }
  return out;
}
