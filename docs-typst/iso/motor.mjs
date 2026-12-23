/**
 * Dibuja una escena: proyecta mallas con iso(), calcula qué se ve y escribe el SVG.
 *
 * - El CAD es de mano derecha y el núcleo isométrico de mano izquierda. VISTAS invierte un eje
 *   (determinante -1); sin eso, todo saldría en espejo.
 * - Rellenos: memoria de profundidad a SS muestras por punto; sus regiones se vuelven polígonos.
 * - Trazos: aristas vivas y siluetas de la malla, recortadas contra los triángulos que las tapan.
 *   Nada depende del orden en que se declaren las piezas.
 * - 1 unidad del SVG = 1 pt en el papel. La guía coloca cada figura a tamaño natural, así el
 *   trazo y la letra miden lo mismo en todas.
 */
import { createIso, fit } from './isometric.js';
import { cargar, quieto, aplicar } from './formas.mjs';
import { ESTILOS, TRAZO, documento, esc } from './estilo.mjs';
import { anchoTexto, colocar, NOMBRE, VALOR } from './etiquetas.mjs';

const SS = 6; // muestras por punto
const EPS = 0.15; // mm de profundidad por debajo de los que dos superficies se consideran en contacto
const DETALLE = 4; // pt: un detalle suelto más pequeño no se dibuja
const LETRA = 3.3; // pt: un renglón grabado más bajo no se lee; se omite entero
const DENSO = 4; // pt: lo mismo entre pines y conectores Dupont, que van cada 2.54 mm
const APRETADO = 1; // pt: dos líneas paralelas más juntas se leen como mancha; queda la más larga

export const VISTAS = {
  /** La caja acostada, con la tapa hacia arriba. La cara -Y (puertos) mira a la izquierda. */
  mesa: ([x, y, z]) => [x, -y, z],
  /** La caja de pie, como se usa: +Y hacia arriba y la tapa mirando a la izquierda. */
  campo: ([x, y, z]) => [x, z, y],
};

export function dibujar(escena) {
  const vista = VISTAS[escena.vista || 'mesa'];
  const piezas = escena.piezas.map((p) => ({ M: quieto, ...p, mallas: [].concat(p.geo).map(cargar) }));

  // 1. Vértices en los ejes del núcleo -----------------------------------------------------
  const cuerpos = [];
  piezas.forEach((p, idx) => {
    for (const m of p.mallas) {
      const nv = m.v.length / 3;
      const w = new Float64Array(m.v.length);
      for (let i = 0; i < nv; i++) {
        w.set(vista(aplicar(p.M, [m.v[3 * i], m.v[3 * i + 1], m.v[3 * i + 2]])), 3 * i);
      }
      const nt = m.t.length / 3;
      const n = new Float64Array(3 * nt);
      const o = vista(aplicar(p.M, [0, 0, 0]));
      for (let i = 0; i < nt; i++) {
        const q = vista(aplicar(p.M, [m.n[3 * i], m.n[3 * i + 1], m.n[3 * i + 2]]));
        n.set([q[0] - o[0], q[1] - o[1], q[2] - o[2]], 3 * i);
      }
      cuerpos.push({ idx, m, w, n, nv, nt, nuevo: !!p.nuevo, sinTexto: !!p.sinTexto, pantalla: /ttgo_oled$/.test(m.nombre) });
    }
  });

  // 2. Encuadre: fit() sobre los puntos extremos de todo lo que aparece ---------------------
  const extremos = [];
  for (const c of cuerpos) {
    const u = [[1, -1, 0], [-1, 1, 0], [1, 1, -2], [-1, -1, 2]].map((d) => ({ d, s: -Infinity, i: 0 }));
    for (let i = 0; i < c.nv; i++) {
      for (const e of u) {
        const s = e.d[0] * c.w[3 * i] + e.d[1] * c.w[3 * i + 1] + e.d[2] * c.w[3 * i + 2];
        if (s > e.s) { e.s = s; e.i = i; }
      }
    }
    for (const e of u) extremos.push([...c.w.subarray(3 * e.i, 3 * e.i + 3)]);
  }
  const guias = (escena.guias || []).map((g) => ({ ...g, w: g.puntos.map(vista) }));
  for (const g of guias) extremos.push(...g.w);
  for (const l of escena.lineas || []) extremos.push(...l.map(vista));
  const cajas = extremos.map(([x, y, z]) => ({ x, y, z, w: 0, d: 0, h: 0 }));
  const items = (escena.etiquetas || []).map((e) => ({
    ...e,
    ancho: Math.max(anchoTexto(e.nombre, NOMBRE), e.valor ? anchoTexto(e.valor, VALOR) : 0),
  }));
  const lado = escena.rotulos === 'lado';
  const columna = lado ? Math.ceil(Math.max(...items.map((e) => e.ancho)) + 14) : 0;
  const PAD = 3;
  let F = fit(cajas, { width: escena.ancho - columna, pad: PAD });
  const tope = escena.alto || Infinity;
  if (F.height > tope) {
    F = fit(cajas, { width: Math.floor(((F.width - 2 * PAD) * (tope - 2 * PAD)) / (F.height - 2 * PAD)) + 2 * PAD, pad: PAD });
  }
  if (escena.escala) { // escala impuesta (portada, camas): el ancho sale de ella
    const f1 = fit(cajas, { width: 1000, pad: 0 });
    F = fit(cajas, { width: Math.ceil(1000 / f1.scale * escena.escala) + 2 * PAD, pad: PAD });
  }
  const k = createIso({ scale: F.scale, origin: F.origin });

  // 3. Memoria de profundidad ---------------------------------------------------------------
  const W = F.width * SS;
  const H = F.height * SS;
  const prof = new Float32Array(W * H).fill(-Infinity);
  const quien = new Int16Array(W * H).fill(-1);
  const tono = new Uint8Array(W * H);
  const TESELA = 4;
  const TW = Math.ceil(F.width / TESELA) + 1;
  const TH = Math.ceil(F.height / TESELA) + 1;
  const teselas = Array.from({ length: TW * TH }, () => []);
  const tri = []; // x1 y1 x2 y2 x3 y3 a b c  (profundidad = a x + b y + c)

  for (const c of cuerpos) {
    c.px = new Float64Array(c.nv);
    c.py = new Float64Array(c.nv);
    c.pd = new Float64Array(c.nv);
    for (let i = 0; i < c.nv; i++) {
      const [x, y, z] = c.w.subarray(3 * i, 3 * i + 3);
      [c.px[i], c.py[i]] = k.iso(x, y, z);
      c.pd[i] = x + y + z;
    }
    c.frente = new Uint8Array(c.nt);
    for (let i = 0; i < c.nt; i++) {
      const [nx, ny, nz] = c.n.subarray(3 * i, 3 * i + 3);
      if (nx + ny + nz <= 1e-6) continue;
      c.frente[i] = 1;
      const [a, b, d] = [c.m.t[3 * i], c.m.t[3 * i + 1], c.m.t[3 * i + 2]];
      const [x1, y1, x2, y2, x3, y3] = [c.px[a], c.py[a], c.px[b], c.py[b], c.px[d], c.py[d]];
      const det = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1);
      if (Math.abs(det) < 1e-9) continue;
      const [d1, d2, d3] = [c.pd[a], c.pd[b], c.pd[d]];
      const A = ((d2 - d1) * (y3 - y1) - (d3 - d1) * (y2 - y1)) / det;
      const B = ((x2 - x1) * (d3 - d1) - (x3 - x1) * (d2 - d1)) / det;
      const C = d1 - A * x1 - B * y1;
      const s = Math.sign(det);
      const id = tri.length / 10;
      tri.push(x1, y1, x2, y2, x3, y3, A, B, C, s);
      const [mnx, mxx, mny, mxy] = [Math.min(x1, x2, x3), Math.max(x1, x2, x3), Math.min(y1, y2, y3), Math.max(y1, y2, y3)];
      for (let ty = Math.max(0, Math.floor(mny / TESELA)); ty <= Math.min(TH - 1, Math.floor(mxy / TESELA)); ty++) {
        for (let tx = Math.max(0, Math.floor(mnx / TESELA)); tx <= Math.min(TW - 1, Math.floor(mxx / TESELA)); tx++) {
          teselas[ty * TW + tx].push(id);
        }
      }
      const cara = c.m.tinta[i] * F.scale > LETRA && !c.sinTexto ? (c.pantalla ? 2 : 3) : nz >= nx - 0.02 && nz >= ny - 0.02 ? 0 : ny >= nx ? 1 : 2;
      const est = (c.nuevo ? 4 : 0) + cara + 1;
      const [e1x, e1y, e2x, e2y, e3x, e3y] = [x2 - x1, y2 - y1, x3 - x2, y3 - y2, x1 - x3, y1 - y3];
      for (let gy = Math.max(0, Math.ceil(mny * SS - 0.5)); gy <= Math.min(H - 1, Math.floor(mxy * SS - 0.5)); gy++) {
        const y = (gy + 0.5) / SS;
        for (let gx = Math.max(0, Math.ceil(mnx * SS - 0.5)); gx <= Math.min(W - 1, Math.floor(mxx * SS - 0.5)); gx++) {
          const x = (gx + 0.5) / SS;
          if (s * (e1x * (y - y1) - e1y * (x - x1)) < -1e-9) continue;
          if (s * (e2x * (y - y2) - e2y * (x - x2)) < -1e-9) continue;
          if (s * (e3x * (y - y3) - e3y * (x - x3)) < -1e-9) continue;
          const dd = A * x + B * y + C;
          const q = gy * W + gx;
          if (dd > prof[q] + 1e-4) { prof[q] = dd; quien[q] = c.idx; tono[q] = est; }
        }
      }
    }
  }
  const T = Float64Array.from(tri);

  /** ¿Hay algo delante del punto (x, y) a profundidad d? Prueba exacta contra los triángulos. */
  function tapado(x, y, d) {
    const [gx, gy] = [Math.floor(x * SS), Math.floor(y * SS)];
    if (gx > 0 && gy > 0 && gx < W - 1 && gy < H - 1) {
      let [mn, mx] = [Infinity, -Infinity];
      for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
        const q = prof[(gy + j) * W + gx + i];
        if (q < mn) mn = q;
        if (q > mx) mx = q;
      }
      if (mx <= d + EPS) return false;
      if (mn > d + 1) return true;
    }
    const lista = teselas[Math.floor(y / TESELA) * TW + Math.floor(x / TESELA)];
    if (!lista) return false;
    for (const id of lista) {
      const o = id * 10;
      if (T[o + 6] * x + T[o + 7] * y + T[o + 8] <= d + EPS) continue;
      const s = T[o + 9];
      const [x1, y1, x2, y2, x3, y3] = [T[o], T[o + 1], T[o + 2], T[o + 3], T[o + 4], T[o + 5]];
      if (s * ((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) < -1e-7) continue;
      if (s * ((x3 - x2) * (y - y2) - (y3 - y2) * (x - x2)) < -1e-7) continue;
      if (s * ((x1 - x3) * (y - y3) - (y1 - y3) * (x - x3)) < -1e-7) continue;
      return true;
    }
    return false;
  }

  /** Trozos visibles de un segmento, con los extremos afinados por bisección. */
  function visibles(p, q) {
    const L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const N = Math.max(1, Math.ceil(L / 0.4));
    const en = (s) => p.map((v, i) => v + (q[i] - v) * s);
    const libre = (s) => !tapado(...en(s));
    const cruce = (a, b) => {
      for (let i = 0; i < 7; i++) { const m = (a + b) / 2; if (libre(m)) a = m; else b = m; }
      return a;
    };
    const out = [];
    let ini = null;
    let ant = null;
    for (let i = 0; i < N; i++) {
      const s = (i + 0.5) / N;
      const v = libre(s);
      if (v && ini === null) ini = ant === null ? 0 : cruce(s, ant);
      if (!v && ini !== null) { out.push([en(ini), en(cruce(ant, s))]); ini = null; }
      ant = s;
    }
    if (ini !== null) out.push([en(ini), en(1)]);
    return out;
  }

  // 4. Aristas ------------------------------------------------------------------------------
  let cadenas = [];
  for (const c of cuerpos) {
    const cand = c.m.aristas.filter((e) => {
      const [f1, f2] = [c.frente[e.t1], c.frente[e.t2]];
      return (f1 || f2) && !(c.m.tinta[e.t1] || c.m.tinta[e.t2]) && (e.viva || f1 !== f2);
    });
    // Detalles sueltos: grupos de aristas conectadas que en el papel miden menos de DETALLE
    const padre = new Map();
    const raiz = (i) => { let r = i; while (padre.has(r) && padre.get(r) !== r) r = padre.get(r); padre.set(i, r); return r; };
    for (const e of cand) padre.set(raiz(e.a), raiz(e.b));
    const caja = new Map();
    for (const e of cand) {
      const r = raiz(e.a);
      const b = caja.get(r) || [Infinity, -Infinity, Infinity, -Infinity];
      for (const i of [e.a, e.b]) {
        b[0] = Math.min(b[0], c.px[i]); b[1] = Math.max(b[1], c.px[i]);
        b[2] = Math.min(b[2], c.py[i]); b[3] = Math.max(b[3], c.py[i]);
      }
      caja.set(r, b);
    }
    const trozos = [];
    for (const e of cand) {
      const b = caja.get(raiz(e.a));
      if (Math.max(b[1] - b[0], b[3] - b[2]) < DETALLE) continue;
      const [p, q] = [e.a, e.b].map((i) => [c.px[i], c.py[i], c.pd[i]]);
      if (Math.hypot(p[0] - q[0], p[1] - q[1]) < 1e-3) continue;
      trozos.push(...visibles(p, q));
    }
    for (const pts of unir(trozos)) cadenas.push({ pts, idx: c.idx, nuevo: c.nuevo, junta: /cabezal|dupont/.test(c.m.nombre) ? DENSO : APRETADO });
  }
  // Los contornos contra el papel van primero: son los que hacen reconocible la pieza
  const vacio = (x, y) => { const [i, j] = [Math.floor(x * SS), Math.floor(y * SS)]; return i < 0 || j < 0 || i >= W || j >= H || quien[j * W + i] < 0; };
  for (const c of cadenas) {
    let [n, v] = [0, 0];
    for (let i = 1; i < c.pts.length; i++) {
      const [a, b] = [c.pts[i - 1], c.pts[i]];
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const [mx, my, nx, ny] = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (-0.4 * (b[1] - a[1])) / L, (0.4 * (b[0] - a[0])) / L];
      n += L;
      if (vacio(mx + nx, my + ny) !== vacio(mx - nx, my - ny)) v += L;
    }
    c.contorno = v > 0.5 * n;
  }
  cadenas = aclarar(cadenas);

  // 5. Guías de montaje: se ocultan donde una pieza las tapa ---------------------------------
  const lineasGuia = [];
  for (const g of guias) {
    const p = g.w.map(([x, y, z]) => [...k.iso(x, y, z), x + y + z]);
    const tramos = [];
    for (let i = 1; i < p.length; i++) tramos.push(...visibles(p[i - 1], p[i]));
    const juntas = unir(tramos, false).filter((l) => largo(l) > 6);
    if (juntas.length) lineasGuia.push({ tramos: juntas, flecha: g.flecha !== false });
  }

  // Líneas de referencia sobre un plano (cuadrícula de la cama)
  const referencia = (escena.lineas || []).flatMap((l) => {
    const q = l.map((p) => { const w = vista(p); return [...k.iso(...w), w[0] + w[1] + w[2]]; });
    return visibles(q[0], q[1]);
  });

  // 6. Rótulos ------------------------------------------------------------------------------
  const R = colocar({ items, piezas, quien, tono, cadenas, W, H, SS, ancho: F.width, alto: F.height, lado, k, vista, total: escena.ancho, nombre: escena.nombre });
  const [ox, oy] = [Math.ceil(-R.minX), Math.ceil(-R.minY)];
  const [ancho, alto] = [Math.ceil(R.maxX) + ox, Math.ceil(R.maxY) + oy];
  const n2 = (q) => String(Math.round(q * 100) / 100);
  const trazo = (pts, cerrar) => 'M' + pts.map((p) => `${n2(p[0] + ox)} ${n2(p[1] + oy)}`).join('L') + (cerrar ? 'Z' : '');

  // 7. Rellenos -----------------------------------------------------------------------------
  let cuerpo = '';
  const presentes = [...new Set(tono)].filter(Boolean).sort((a, b) => a - b);
  presentes.forEach((e, i) => {
    const incluye = new Uint8Array(12);
    presentes.slice(i).forEach((q) => { incluye[q] = 1; });
    const d = contornos(tono, incluye, W, H, SS, e % 4 === 0 ? 0.5 : 5).map((l) => trazo(l, true)).join('');
    if (d) cuerpo += `<path class="${ESTILOS[e]}" d="${d}"/>\n`;
  });

  // 8. Trazos, guías y rótulos --------------------------------------------------------------
  if (referencia.length) cuerpo += `<path class="cama" d="${referencia.map((l) => trazo(l)).join('')}"/>\n`;
  for (const nuevo of [false, true]) {
    const d = cadenas.filter((c) => c.nuevo === nuevo).map((c) => trazo(c.pts)).join('');
    if (d) cuerpo += `<path class="${nuevo ? 'linea-n' : 'linea'}" d="${d}"/>\n`;
  }
  for (const g of lineasGuia) {
    const fin = g.tramos.at(-1);
    const [b, a] = [fin.at(-1), fin.at(-2)];
    let puntas = '';
    if (g.flecha) {
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const [ux, uy] = [(b[0] - a[0]) / L, (b[1] - a[1]) / L];
      puntas = `<path class="punta" d="${trazo([b, [b[0] - 5 * ux - 2 * uy, b[1] - 5 * uy + 2 * ux], [b[0] - 5 * ux + 2 * uy, b[1] - 5 * uy - 2 * ux]], true)}"/>`;
    }
    cuerpo += `<path class="guia" d="${g.tramos.map((l) => trazo(l)).join('')}"/>${puntas}\n`;
  }
  for (const e of R.puestas) {
    const s = e.nuevo ? '-n' : '';
    cuerpo += `<path class="linea${s}" d="${trazo([e.desde, e.hasta])}"/><circle class="ancla${s}" cx="${n2(e.ancla[0] + ox)}" cy="${n2(e.ancla[1] + oy)}" r="2"/>`;
    cuerpo += `<text class="nombre${s}" x="${n2(e.tx + ox)}" y="${n2(e.ty + oy)}" text-anchor="${e.lado}">${esc(e.nombre)}</text>`;
    if (e.valor) cuerpo += `<text class="valor" x="${n2(e.tx + ox)}" y="${n2(e.ty + 8.4 + oy)}" text-anchor="${e.lado}">${esc(e.valor)}</text>`;
    cuerpo += '\n';
  }
  return {
    svg: documento(ancho, alto, cuerpo),
    ficha: {
      nombre: escena.nombre, vista: escena.vista || 'mesa', escala: F.scale, origen: [F.origin[0] + ox, F.origin[1] + oy], ancho, alto, trazo: TRAZO,
      piezas: piezas.map((p) => ({ id: p.id, nuevo: !!p.nuevo, M: p.M, geo: p.mallas.map((m) => (m.nombre === 'tubo' ? { v: [...m.v], t: [...m.t] } : m.nombre)) })),
      etiquetas: R.puestas.map((e) => ({ a: e.a, nombre: e.nombre, valor: e.valor || '', ancla: [e.ancla[0] + ox, e.ancla[1] + oy], tx: e.tx + ox, ty: e.ty + oy, lado: e.lado })),
    },
  };
}

const largo = (l) => l.reduce((s, p, i) => (i ? s + Math.hypot(p[0] - l[i - 1][0], p[1] - l[i - 1][1]) : 0), 0);

/** Une segmentos que comparten extremo, siguiendo la dirección más recta, y quita puntos colineales. */
function unir(segs, reordenar = true) {
  const clave = (p) => `${Math.round(p[0] * 50)},${Math.round(p[1] * 50)}`;
  if (!reordenar) {
    const out = [];
    for (const s of segs) {
      const u = out.at(-1);
      if (u && clave(u.at(-1)) === clave(s[0])) u.push(s[1]);
      else out.push([...s]);
    }
    return out;
  }
  const nudo = new Map();
  segs.forEach((s, i) => s.forEach((p) => { const c = clave(p); if (!nudo.has(c)) nudo.set(c, []); nudo.get(c).push(i); }));
  const usado = new Uint8Array(segs.length);
  const seguir = (l) => {
    for (;;) {
      const [a, b] = [l.at(-2), l.at(-1)];
      const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
      let mejor = null;
      for (const i of nudo.get(clave(b)) || []) {
        if (usado[i]) continue;
        const s = segs[i];
        const q = clave(s[0]) === clave(b) ? s[1] : s[0];
        const [ex, ey] = [q[0] - b[0], q[1] - b[1]];
        const cos = (dx * ex + dy * ey) / (Math.hypot(dx, dy) * Math.hypot(ex, ey) || 1);
        if (cos > 0.7 && (!mejor || cos > mejor.cos)) mejor = { i, q, cos };
      }
      if (!mejor) return;
      usado[mejor.i] = 1;
      l.push(mejor.q);
    }
  };
  const out = [];
  segs.forEach((s, i) => {
    if (usado[i]) return;
    usado[i] = 1;
    const l = [s[0], s[1]];
    seguir(l);
    l.reverse();
    seguir(l);
    out.push(simplificar(l, 0.06));
  });
  return out;
}

function simplificar(l, tol) {
  if (l.length < 3) return l;
  const vale = new Uint8Array(l.length);
  vale[0] = vale[l.length - 1] = 1;
  const pila = [[0, l.length - 1]];
  while (pila.length) {
    const [a, b] = pila.pop();
    const [ax, ay] = l[a];
    const [dx, dy] = [l[b][0] - ax, l[b][1] - ay];
    const L = Math.hypot(dx, dy);
    let [m, mi] = [tol, -1];
    for (let i = a + 1; i < b; i++) {
      const d = L < 1e-9 ? Math.hypot(l[i][0] - ax, l[i][1] - ay) : Math.abs((l[i][0] - ax) * dy - (l[i][1] - ay) * dx) / L;
      if (d > m) { m = d; mi = i; }
    }
    if (mi > 0) { vale[mi] = 1; pila.push([a, mi], [mi, b]); }
  }
  return l.filter((_, i) => vale[i]);
}

/** Quita las líneas que corren casi paralelas y pegadas a otra más larga. */
function aclarar(cadenas) {
  const C = DENSO;
  const rejilla = new Map();
  const orden = cadenas.map((c) => ({ ...c, L: largo(c.pts) })).filter((c) => c.L > 0.8).sort((a, b) => b.contorno - a.contorno || a.junta - b.junta || b.nuevo - a.nuevo || b.L - a.L);
  return orden.filter((c) => {
    const m = [];
    for (let i = 1; i < c.pts.length; i++) {
      const [a, b] = [c.pts[i - 1], c.pts[i]];
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const n = Math.max(1, Math.ceil(L / 0.6));
      for (let j = 0; j < n; j++) {
        const s = (j + 0.5) / n;
        m.push([a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, (b[0] - a[0]) / L, (b[1] - a[1]) / L]);
      }
    }
    let choca = 0;
    for (const [x, y, ux, uy] of m) {
      const [cx, cy] = [Math.floor(x / C), Math.floor(y / C)];
      let si = false;
      for (let j = -1; j <= 1 && !si; j++) for (let i = -1; i <= 1 && !si; i++) {
        for (const o of rejilla.get(`${cx + i},${cy + j}`) || []) {
          if (Math.hypot(o[0] - x, o[1] - y) < c.junta && Math.abs(o[2] * ux + o[3] * uy) > 0.94) { si = true; break; }
        }
      }
      if (si) choca++;
    }
    if (choca > 0.6 * m.length) return false;
    for (const p of m) {
      const q = `${Math.floor(p[0] / C)},${Math.floor(p[1] / C)}`;
      if (!rejilla.has(q)) rejilla.set(q, []);
      rejilla.get(q).push(p);
    }
    return true;
  });
}

/** Contornos de las muestras cuyo tono está en `incluye`, en puntos del papel. */
function contornos(tono, incluye, W, H, ss, minArea) {
  const en = (x, y) => (x >= 0 && y >= 0 && x < W && y < H && incluye[tono[y * W + x]] ? 1 : 0);
  const VW = W + 1;
  const TOL = minArea < 1 ? 1 : 1.35; // muestras: borra el escalonado sin comerse las letras
  const sal = new Map(); // vértice -> direcciones de salida (0 der, 1 abajo, 2 izq, 3 arriba)
  const pon = (x, y, d) => { const q = y * VW + x; sal.set(q, (sal.get(q) || 0) | (1 << d)); };
  for (let y = 0; y <= H; y++) {
    for (let x = 0; x <= W; x++) {
      const c = en(x, y);
      const a = en(x, y - 1);
      const i = en(x - 1, y);
      if (c && !a) pon(x, y, 0);
      if (!c && a) pon(x + 1, y, 2);
      if (c && !i) pon(x, y + 1, 3);
      if (!c && i) pon(x, y, 1);
    }
  }
  const DX = [1, 0, -1, 0];
  const DY = [0, 1, 0, -1];
  const out = [];
  for (const q0 of sal.keys()) {
    while (sal.get(q0)) {
      let q = q0;
      let d = 0;
      while (!(sal.get(q) & (1 << d))) d++;
      const l = [];
      do {
        const m = sal.get(q);
        if (!(m & (1 << d))) {
          const izq = (d + 3) % 4;
          const der = (d + 1) % 4;
          d = m & (1 << der) ? der : izq;
          if (!(m & (1 << d))) break;
        } else if (m & (1 << ((d + 1) % 4))) d = (d + 1) % 4;
        sal.set(q, m & ~(1 << d));
        l.push([q % VW, Math.floor(q / VW)]);
        q += DX[d] + DY[d] * VW;
      } while (q !== q0);
      let area = 0;
      for (let i = 0; i < l.length; i++) { const [a, b] = [l[i], l[(i + 1) % l.length]]; area += a[0] * b[1] - a[1] * b[0]; }
      if (Math.abs(area) / 2 / ss / ss < minArea) continue;
      let lejos = 0;
      l.forEach((p, i) => { if (Math.hypot(p[0] - l[0][0], p[1] - l[0][1]) > Math.hypot(l[lejos][0] - l[0][0], l[lejos][1] - l[0][1])) lejos = i; });
      const s = [...simplificar(l.slice(0, lejos + 1), TOL), ...simplificar([...l.slice(lejos), l[0]], TOL).slice(1, -1)];
      if (s.length > 2) out.push(s.map(([x, y]) => [x / ss, y / ss]));
    }
  }
  return out;
}
