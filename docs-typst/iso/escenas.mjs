/**
 * Tabla de figuras. Cada escena dice qué piezas aparecen, cuáles son nuevas (acento), cuánto se
 * separan de su sitio y qué se rotula. Ninguna posición se escribe a mano: salen de los BREP de
 * hardware-cad/build/ (posición de ensamble, agujeros de tornillo) y de build/montaje.json.
 */
import { cargar, componer, giro, mover, quieto, aplicar, tubo } from './formas.mjs';
import { recorrido, enSoporte, asientos } from './montaje.mjs';

const PASO = 330; // ancho de las figuras de paso, en pt del papel
const TEXTO = 371; // ancho de la columna de texto

// --- Piezas en su sitio --------------------------------------------------------------------
const nodo = (n) => {
  const g = (x) => `${n}/${x}`;
  const bat = n === 'emisor_bateria';
  const ref = (...q) => q.map((x) => g(`Ref_${x}`));
  const pg = (x) => ({ id: `PG_${x}`, geo: g(`Ref_prensaestopas_${x}`) });
  return {
    base: { id: bat ? 'E7' : 'E1', geo: g(bat ? 'EmisorBat_Base' : 'Emisor_Base') },
    tapa: { id: 'E2', geo: g('Emisor_Tapa') },
    empaque: { id: 'E3', geo: g('Emisor_Empaque_TPU') },
    placa: { id: bat ? 'E8' : 'E4', geo: g(bat ? 'EmisorBat_Placa_Modulos' : 'Emisor_Placa_Modulos') },
    reductor: { id: 'reductor', geo: ref('buck_pcb', 'buck_componentes') },
    comparador: { id: 'comparador', geo: ref('lm393_pcb', 'lm393_componentes') },
    conexiones: { id: 'conexiones', geo: ref('perf_pcb', 'perf_borneras', 'perf_header', 'perf_axiales') },
    ttgo: { id: 'TTGO', geo: ref('ttgo_pcb', 'ttgo_oled', 'ttgo_sma', 'ttgo_cabezal', 'ttgo_dupont') },
    ttgoSola: { id: 'TTGO', geo: ref('ttgo_pcb', 'ttgo_oled', 'ttgo_sma') }, // despieces: los Dupont taparían la placa
    hilos: { id: 'hilos', geo: ref('ttgo_cables_dupont') },
    // Sin diodos ni resistencias: dentro de la caja, a este tamaño, solo serían una mancha
    conexionesCaja: { id: 'conexiones', geo: ref('perf_pcb', 'perf_borneras', 'perf_header') },
    antena: { id: 'ANT', geo: g('Ref_ttgo_antena') },
    acrilico: { id: 'acrilico', geo: g('Ref_acrilico') },
    tapon: { id: 'E6', geo: g('Emisor_Tapon_PG9_TPU') },
    pg,
    pilas: { id: 'pilas', geo: ref('portapilas_1', 'celda_1', 'portapilas_2', 'celda_2') },
    bms: { id: 'bms', geo: ref('bms') },
  };
};
const e = nodo('emisor');
const b = nodo('emisor_bateria');
const r = {
  base: { id: 'R1', geo: 'receptor/Receptor_Base' },
  tapa: { id: 'R2', geo: 'receptor/Receptor_Tapa' },
  soporte: { id: 'R3', geo: 'receptor/Receptor_Soporte' },
  ttgo: { id: 'TTGO', geo: ['pcb', 'oled', 'sma'].map((q) => `receptor/Ref_ttgo_${q}`) },
  antena: { id: 'ANT', geo: 'receptor/Ref_ttgo_antena' },
  caja: { id: 'R4', geo: 'receptor_bateria/Receptor_Bateria_Caja' },
  tapaSoporte: { id: 'R5', geo: 'receptor_bateria/Receptor_Bateria_Tapa_Soporte' },
  pilas: { id: 'pilas', geo: ['portapilas_1', 'celda_1', 'portapilas_2', 'celda_2'].map((q) => `receptor_bateria/Ref_${q}`) },
  bms: { id: 'bms', geo: 'receptor_bateria/Ref_bms' },
};
const prensas = [e.pg('pH'), e.pg('12V'), e.pg('T'), e.pg('H')];
const e4 = { id: 'E4', sinTexto: true, geo: [e.placa, e.reductor, e.comparador, e.conexionesCaja].flatMap((p) => p.geo) };
const e8 = { id: 'E8', sinTexto: true, geo: [b.placa, b.comparador, b.conexionesCaja].flatMap((p) => p.geo) };

// --- Movimientos ---------------------------------------------------------------------------
const nuevo = (p, M = quieto) => ({ ...p, nuevo: true, M: componer(p.M || quieto, M) });
const en = (p, M) => ({ ...p, M: componer(p.M || quieto, M) });
const caja = (geo) => [].concat(geo).map((g) => cargar(g).caja).reduce((a, c) => c.map((q, i) => (i % 2 ? Math.max(a[i], q) : Math.min(a[i], q))));
const centro = (geo) => { const c = caja(geo); return [0, 2, 4].map((i) => (c[i] + c[i + 1]) / 2); };

const LARGO = { m3x12: 12, m3x10: 10, m3x6: 6, m2x6: 6 };
/** Tornillos en su asiento; con `alto` quedan esa distancia por encima. */
const tornillos = (tipo, donde, alto = 0, extra = {}) => donde.map(([x, y, z]) => ({
  id: 'tornillos', geo: `comercial/${tipo}`, M: mover(x, y, z - LARGO[tipo] + alto), ...extra,
}));
/** Una sola línea punteada por tornillo: de la punta del tornillo separado a su asiento. */
const guiasTornillo = (tipo, donde, alto, baja = 0) => donde.map(([x, y, z]) => ({ puntos: [[x, y, z - LARGO[tipo] + alto], [x, y, z - baja]] }));

/** La trayectoria real de unos puntos de la pieza, desde donde se dibuja hasta su sitio. */
const guias = (puntos, Ms) => puntos.map((p) => ({ puntos: Ms.map((m) => aplicar(m, p)) }));

/** Guías por las dos esquinas de abajo que dan al lector. */
const frente = (geo) => { const c = caja(geo); return [[c[0], c[2], c[4]], [c[1], c[2], c[4]]]; };

/**
 * Cable completo de una sonda: el tramo de adentro sale del CAD (Ref_cable_*); aquí se le agregan
 * el tramo de afuera, por el eje del prensaestopas, y el de los hilos pelados hasta su bornera.
 */
function cable(n, x) {
  const [c, g] = [caja(`${n}/Ref_cable_${x}`), caja(`${n}/Ref_prensaestopas_${x}`)];
  const [cx, , cz] = centro(`${n}/Ref_prensaestopas_${x}`);
  const r = (cz - c[4]) * 0.98;
  const geo = [`${n}/Ref_cable_${x}`, tubo([[cx, g[2] + 1, cz], [cx, g[2] - 34, cz]], r)];
  // Centro de J1, J2 y J3 desde el canto de la bornera J1 (columnas 2, 11 y 16 de la placa, paso 2.54)
  const polos = { pH: 10.16, '12V': 27.94, T: 43.18 }[x];
  if (polos) {
    // Un solo trazo hasta el centro de la bornera: nueve hilos de 1.6 mm serían una mancha
    const b = caja(`${n}/Ref_perf_borneras`);
    const px = b[0] + polos;
    geo.push(tubo([[cx, c[3] - 1, cz], [cx, c[3] + 4, cz], [px, b[2] - 5, b[4] + 3.6], [px, b[2] + 1.5, b[4] + 3.6]], r * 0.62, 5));
  }
  return { id: `cable_${x}`, geo };
}

// --- Orientación de impresión ----------------------------------------------------------------
const VOLTEAR = giro([1, 0, 0], 180);
const IMPRESAS = {
  E1: [e.base], E2: [e.tapa, VOLTEAR], E3: [e.empaque], E4: [e.placa], E5: [{ id: 'E5', geo: 'emisor/Sonda_Humedad_Capuchon' }],
  E6: [e.tapon, giro([1, 0, 0], 90)], R1: [r.base], R2: [r.tapa, VOLTEAR], R3: [r.soporte],
  E7: [b.base], E8: [b.placa], R4: [r.caja], R5: [r.tapaSoporte],
};
/** Caja de una pieza ya movida, a partir de sus vértices. */
function cajaMovida(p) {
  const lim = [Infinity, -Infinity, Infinity, -Infinity, Infinity, -Infinity];
  for (const g of [].concat(p.geo)) {
    const { v } = cargar(g);
    for (let i = 0; i < v.length; i += 3) {
      aplicar(p.M, [v[i], v[i + 1], v[i + 2]]).forEach((q, k) => { lim[2 * k] = Math.min(lim[2 * k], q); lim[2 * k + 1] = Math.max(lim[2 * k + 1], q); });
    }
  }
  return lim;
}
/** La pieza como sale de la impresora, con su centro en (x, y) y apoyada en z = 0. */
function impresa(codigo, x = 0, y = 0) {
  const [p, M = quieto] = IMPRESAS[codigo];
  const c = cajaMovida({ ...p, M });
  return { ...p, id: codigo, M: componer(M, mover(x - (c[0] + c[1]) / 2, y - (c[2] + c[3]) / 2, -c[4])) };
}
export const medidas = () => Object.fromEntries(Object.keys(IMPRESAS).map((k) => {
  const c = cajaMovida(impresa(k));
  return [k, [0, 2, 4].map((i) => Math.round((c[i + 1] - c[i]) * 10) / 10)];
}));

/** Cama de 220 × 220 mm con cuadrícula de 10 mm. */
function cama(nombre, piezas) {
  const lineas = [];
  for (let i = -110; i <= 110; i += 10) lineas.push([[i, -110, 0], [i, 110, 0]], [[-110, i, 0], [110, i, 0]]);
  return {
    nombre, ancho: 178, lineas, piezas: piezas.map(([c, x, y]) => impresa(c, x, y)),
    etiquetas: piezas.map(([c]) => ({ a: c, nombre: c })),
  };
}

// --- Escenas -----------------------------------------------------------------------------------
const DE_PIE = giro([1, 0, 0], 90);
const ficha = (nombre, piezas, o = {}) => ({ nombre, ancho: 114, alto: 96, piezas, ...o });
const comercial = (id, geo, M = quieto) => ({ id, geo, M });

export function escenas() {
  const E = [];
  const pone = (nombre, s) => E.push({ nombre, ancho: PASO, ...s });

  // Piezas impresas, como salen de la impresora (las tapas se muestran por su cara exterior)
  for (const c of Object.keys(IMPRESAS)) {
    E.push(ficha(`pieza_${c}`, [c === 'E2' ? e.tapa : c === 'R2' ? r.tapa : { ...impresa(c), sinTexto: c === 'E1' || c === 'E7' }]));
  }
  // Componentes comprados
  E.push(
    ficha('comp_ttgo', [{ id: 'TTGO', geo: ['pcb', 'oled', 'sma'].map((q) => `emisor/Ref_ttgo_${q}`) }]),
    ficha('comp_antena', [e.antena]),
    ficha('comp_perfboard', [e.conexiones]),
    ficha('comp_reductor', [e.reductor]),
    ficha('comp_lm393', [e.comparador]),
    ficha('comp_horquilla', [comercial('horquilla', 'comercial/horquilla')]),
    ficha('comp_ds18b20', [comercial('ds', ['comercial/ds18b20_tubo', 'comercial/ds18b20_cable'], giro([0, 1, 0], -90))]),
    ficha('comp_pg9', [comercial('pg9', 'comercial/pg9')]),
    ficha('comp_pg7', [comercial('pg7', 'comercial/pg7')]),
  );

  // Portada: los dos nodos como se usan, a la misma escala
  {
    const em = [e.base, e.tapa, ...prensas, e.antena, e.ttgo].map((p) => en(p, DE_PIE));
    const re = [en(r.soporte, mover(205, 20, -40)), ...[r.base, r.tapa, r.ttgo, r.antena].map((p) => en(p, componer(enSoporte(), mover(205, 20, -40))))];
    pone('portada_iso', { ancho: 430, alto: 330, piezas: [...em, ...re], etiquetas: [
      { a: 'E2', nombre: 'Nodo Emisor', valor: 'intemperie' }, { a: 'R2', nombre: 'Nodo Receptor', valor: 'interior' }] });
  }
  pone('orientacion', { ancho: 300, piezas: [impresa('E1', 0, 0), impresa('E2', 190, -14), impresa('E4', 0, -112), impresa('E3', 104, 112), impresa('E5', -122, -70), impresa('E6', -122, -112)],
    etiquetas: ['E1', 'E2', 'E3', 'E4', 'E5', 'E6'].map((a, i) => ({ a, nombre: `${a} · ${['Base', 'Tapa', 'Empaque', 'Placa', 'Capuchón', 'Tapón'][i]}` })) });
  E.push(cama('placa_1', [['E1', 0, 0]]), cama('placa_2', [['E2', 0, 50], ['E4', -30, -45], ['E5', 70, -45]]),
    cama('placa_3', [['R1', -45, 60], ['R2', 45, 60], ['R3', 0, -20]]), cama('placa_4', [['E3', 0, 20], ['E6', 0, -60]]));

  // Capuchón: baja por el cable hasta tapar la cabeza de la horquilla
  {
    const h = 34;
    const horq = comercial('horquilla', 'comercial/horquilla', componer(giro([0, 0, 1], 180), mover(0, 5, 6)));
    const cap = { id: 'E5', geo: 'emisor/Sonda_Humedad_Capuchon' };
    pone('paso_capuchon', { ancho: 170, piezas: [horq, { id: 'cable', geo: tubo([[0, 1.2, 14], [0, 1.2, 82]], 2.1) }, nuevo(cap, mover(0, 0, h))],
      guias: guias([[-12.2, -7.6, 0], [12.2, -7.6, 0], [12.2, 7.6, 0]], [mover(0, 0, h), quieto]), rotulos: 'lado', ancho: 260, alto: 250,
      etiquetas: [{ a: 'cable', nombre: 'Cable de 2 hilos', valor: 'pasa antes de soldar' }, { a: 'E5', nombre: 'Capuchón E5', valor: 'relleno de silicona' }, { a: 'horquilla', nombre: 'Horquilla YL-69', valor: 'puntas libres' }] });
  }

  // --- Emisor -------------------------------------------------------------------------------
  const T = (g, n = 'emisor') => asientos(n, g);
  const cables = ['pH', '12V', 'T', 'H'].map((x) => cable('emisor', x));
  {
    const z = { placa: 45, ttgo: 86, empaque: 108, acrilico: 134, tapa: 172, tornillos: 192 };
    pone('despiece_emisor', { ancho: TEXTO, alto: 395, rotulos: 'lado', piezas: [e.base, ...prensas, e.antena, en(e4, mover(0, 0, z.placa)), en(e.ttgoSola, mover(0, 0, z.ttgo)),
      en(e.empaque, mover(0, 0, z.empaque)), en(e.acrilico, mover(0, 0, z.acrilico)), en(e.tapa, mover(0, 0, z.tapa)), ...tornillos('m3x12', T('tapa'), z.tornillos)],
    etiquetas: [{ a: 'tornillos', nombre: '4 × M3 × 12' }, { a: 'E2', nombre: 'Tapa E2' }, { a: 'acrilico', nombre: 'Ventana', valor: '30 × 19 × 2 mm' }, { a: 'E3', nombre: 'Empaque E3', valor: 'TPU 95A' },
      { a: 'TTGO', nombre: 'TTGO' }, { a: 'E4', nombre: 'Placa E4 armada' }, { a: 'E1', nombre: 'Base E1' }, { a: 'PG_H', nombre: 'Prensaestopas', valor: '2 PG9 · 2 PG7' }, { a: 'ANT', nombre: 'Antena' }] });
  }
  {
    // Tapa boca abajo: su cara interior queda arriba y la lámina baja al rebaje
    const Ms = recorrido('emisor', 'acrilico').map((m) => componer(m, VOLTEAR));
    const c = caja(e.acrilico.geo);
    const esquinas = [[c[0], c[2]], [c[1], c[2]], [c[1], c[3]]].map(([x, y]) => [x, y, c[4]]);
    pone('paso_e1_ventana', { piezas: [en(e.tapa, VOLTEAR), nuevo(e.acrilico, Ms[0])], guias: guias(esquinas, Ms),
      etiquetas: [{ a: 'E2', nombre: 'Tapa E2', valor: 'cara interior' }, { a: 'acrilico', nombre: 'Acrílico', valor: '30 × 19 × 2 mm' }] });
  }
  /** El eje de un prensaestopas o tapón, en su cara de adentro. */
  const eje = (geo) => { const q = centro(geo); return [q[0], caja(geo)[3], q[2]]; };
  {
    const Ms = recorrido('emisor', 'prensaestopas_pH');
    pone('paso_e2_prensaestopas', { piezas: [e.base, ...prensas.map((p) => nuevo(p, Ms[0]))], guias: guias(prensas.map((p) => eje(p.geo)), Ms),
      etiquetas: [{ a: 'PG_12V', nombre: 'PG9', valor: 'pH y 12V' }, { a: 'PG_H', nombre: 'PG7', valor: 'T y H' }] });
  }
  {
    // Los módulos de atrás van más altos para que no se confundan con los de adelante
    const [h, h2] = [22, 40];
    const M = mover(0, 0, h2);
    const m2 = T('perforada');
    const abajo = (p) => guias(frente(p.geo).slice(0, 1), [M, quieto]).map((g) => ({ ...g, flecha: false }));
    pone('paso_e3_placa', { piezas: [e.placa, nuevo(e.conexiones, mover(0, 0, h)), nuevo(e.reductor, M), nuevo(e.comparador, M), ...tornillos('m2x6', m2, h + 9, { nuevo: true })],
      guias: [...guiasTornillo('m2x6', m2, h + 9, 1.6), ...abajo(e.reductor), ...abajo(e.comparador)],
      etiquetas: [{ a: 'reductor', nombre: 'Reductor', valor: 'cinta y amarre' }, { a: 'comparador', nombre: 'Comparador', valor: 'amarre' }, { a: 'conexiones', nombre: 'Placa de conexiones', valor: '4 × M2 × 6' }] });
  }
  const SEPARA = 26; // mm entre un tornillo y su asiento cuando la pieza ya está puesta
  {
    // Entra inclinada: primero el canto de atrás bajo el borde de la base
    const Ms = recorrido('emisor', 'Emisor_Placa_Modulos');
    const c = caja('emisor/Emisor_Placa_Modulos');
    pone('paso_e4_placa_base', { ancho: 250, piezas: [e.base, ...prensas, nuevo(e4, Ms[0])], guias: guias([[c[0], c[2], c[4]], [c[1], c[3], c[4]]], Ms),
      etiquetas: [{ a: 'E4', nombre: 'Placa E4 armada', valor: 'canto superior primero' }] });
    const t = T('placa_modulos');
    pone('paso_e4_tornillos', { ancho: 234, piezas: [e.base, ...prensas, nuevo(e4), ...tornillos('m3x6', t, 46, { nuevo: true })], guias: guiasTornillo('m3x6', t, 46),
      etiquetas: [{ a: 'tornillos', nombre: '4 × M3 × 6' }] });
  }
  {
    const Ms = recorrido('emisor', 'ttgo');
    const c = caja('emisor/Ref_ttgo_pcb');
    pone('paso_e5_ttgo', { ancho: 310, piezas: [e.base, ...prensas, e4, nuevo(e.ttgo, Ms[0])], guias: guias([[c[0] + 4, c[2], c[4]], [c[1], c[3], c[4]]], Ms),
      etiquetas: [{ a: 'TTGO', nombre: 'TTGO', valor: 'inclinada, antena primero' }] });
    const t = T('ttgo');
    pone('paso_e5_tornillos', { ancho: 222, piezas: [e.base, ...prensas, e4, nuevo(e.ttgo), ...tornillos('m2x6', t, SEPARA, { nuevo: true })], guias: guiasTornillo('m2x6', t, SEPARA),
      etiquetas: [{ a: 'TTGO', nombre: 'TTGO', valor: 'OLED hacia la tapa' }, { a: 'tornillos', nombre: '2 × M2 × 6' }] });
  }
  {
    const Ms = recorrido('emisor', 'antena');
    pone('paso_e6_antena', { ancho: 296, piezas: [e.base, ...prensas, e4, e.ttgo, nuevo(e.antena, Ms[0])], guias: guias([eje(e.antena.geo)], Ms),
      etiquetas: [{ a: 'ANT', nombre: 'Antena 433 MHz', valor: 'enroscar a mano' }] });
  }
  pone('paso_e7_cables', { ancho: 296, piezas: [e.base, ...prensas, e4, e.ttgo, e.antena, ...cables.map((p) => nuevo(p))],
    etiquetas: [['pH', 'pH', 'a J1'], ['12V', '12 V', 'a J2'], ['T', 'Temperatura', 'a J3'], ['H', 'Humedad', 'al comparador']].map(([x, n, v]) => ({ a: `cable_${x}`, nombre: n, valor: v })) });
  const dentro = [e.base, ...prensas, e4, e.ttgo, e.antena, ...cables];
  {
    const Ms = recorrido('emisor', 'Emisor_Empaque_TPU');
    const q = caja(e.empaque.geo);
    const sup = caja('emisor/Emisor_Placa_Modulos');
    pone('paso_e8_empaque', { piezas: [...dentro, nuevo(e.empaque, Ms[0]), ...[0, 1].map((i) => nuevo({ id: 'gel', geo: 'comercial/gel', M: mover(sup[1] - 33, sup[3] - 24, sup[5] + 1 + 4.3 * i) }))],
      guias: guias([[q[0] + 5, q[2], q[4]], [q[1] - 5, q[2], q[4]], [q[1], q[3] - 5, q[4]]], Ms),
      etiquetas: [{ a: 'E3', nombre: 'Empaque E3', valor: 'labio hacia la tapa' }, { a: 'gel', nombre: 'Gel de sílice', valor: '2 sobres' }] });
  }
  const guiaRecta = (tipo, t, Ms, separa) => ({ alto: Ms[0][11] + separa, guias: guiasTornillo(tipo, t, Ms[0][11] + separa) });
  {
    const Ms = recorrido('emisor', 'Emisor_Tapa');
    const t = T('tapa');
    const g = guiaRecta('m3x12', t, Ms, 20);
    pone('paso_e9_tapa', { ancho: 268, piezas: [...dentro, e.empaque, nuevo(e.tapa, Ms[0]), ...tornillos('m3x12', t, g.alto, { nuevo: true })], guias: g.guias,
      etiquetas: [{ a: 'E2', nombre: 'Tapa E2', valor: 'ventana frente al OLED' }, { a: 'tornillos', nombre: '4 × M3 × 12', valor: 'apretar en cruz' }] });
  }
  {
    const cerrado = [...dentro, e.empaque, e.tapa, ...tornillos('m3x12', T('tapa'))];
    pone('paso_e10_frente', { ancho: 172, piezas: cerrado.map((p) => en(p, DE_PIE)), etiquetas: [{ a: 'E1', nombre: 'Alero', cerca: aplicar(DE_PIE, [0, 52, caja(e.base.geo)[5] - 6]), radio: 60 }] });
    pone('paso_e10_abajo', { ancho: 172, piezas: cerrado, etiquetas: [{ a: 'ANT', nombre: 'Antena' }] });
  }

  // --- Receptor -------------------------------------------------------------------------------
  pone('despiece_receptor', { ancho: 330, rotulos: 'lado', alto: 330, piezas: [r.base, en(r.antena, mover(0, 22, 0)), en(r.ttgo, mover(0, 0, 32)), en(r.tapa, mover(0, 0, 68)), ...tornillos('m3x10', T('tapa', 'receptor'), 86)],
    etiquetas: [{ a: 'tornillos', nombre: '3 × M3 × 10' }, { a: 'R2', nombre: 'Tapa R2' }, { a: 'TTGO', nombre: 'TTGO' }, { a: 'R1', nombre: 'Base R1' }, { a: 'ANT', nombre: 'Antena 433 MHz' }] });
  {
    const Ms = recorrido('receptor', 'ttgo');
    const t = T('ttgo', 'receptor');
    const g = guiaRecta('m2x6', t, Ms, 12);
    pone('paso_r1_ttgo', { ancho: 290, piezas: [r.base, nuevo(r.ttgo, Ms[0]), ...tornillos('m2x6', t, g.alto, { nuevo: true })], guias: g.guias,
      etiquetas: [{ a: 'TTGO', nombre: 'TTGO', valor: 'entra recta' }, { a: 'tornillos', nombre: '2 × M2 × 6' }] });
  }
  {
    const Ms = recorrido('receptor', 'antena');
    const [q, c] = [caja(r.antena.geo), centro(r.antena.geo)];
    pone('paso_r2_antena', { ancho: 232, piezas: [r.base, r.ttgo, nuevo(r.antena, Ms[0])], guias: guias([[c[0], q[2], c[2]]], Ms), etiquetas: [{ a: 'ANT', nombre: 'Antena 433 MHz', valor: 'enroscar a mano' }] });
  }
  {
    const Ms = recorrido('receptor', 'Receptor_Tapa');
    const t = T('tapa', 'receptor');
    const g = guiaRecta('m3x10', t, Ms, 16);
    pone('paso_r3_tapa', { ancho: 238, piezas: [r.base, r.ttgo, r.antena, nuevo(r.tapa, Ms[0]), ...tornillos('m3x10', t, g.alto, { nuevo: true })], guias: g.guias,
      etiquetas: [{ a: 'R2', nombre: 'Tapa R2', valor: 'ventana frente al OLED' }, { a: 'tornillos', nombre: '3 × M3 × 10' }] });
  }
  const receptor = [r.base, r.tapa, r.ttgo, r.antena, ...tornillos('m3x10', T('tapa', 'receptor'))];
  {
    const pose = enSoporte();
    const arriba = componer(mover(0, 45, 0), pose); // baja a lo largo de su propio eje Y, ya inclinado
    const [q, f] = [caja(r.base.geo), caja(r.tapa.geo)[5]];
    pone('paso_r4_soporte', { ancho: 184, piezas: [r.soporte, ...receptor.map((p) => nuevo(p, arriba))], guias: guias([[q[0], q[2], f], [q[1], q[2], f]], [arriba, pose]), etiquetas: [{ a: 'R3', nombre: 'Soporte R3' }] });
    pone('paso_r5_terminado', { ancho: 184, piezas: [r.soporte, ...receptor.map((p) => en(p, pose))], etiquetas: [{ a: 'ANT', nombre: 'Antena hacia arriba' }] });
  }

  // --- Variantes con batería --------------------------------------------------------------------
  const B = 'emisor_bateria';
  const prensasB = [b.pg('T'), b.pg('H')];
  const otro = mover(centro(`${B}/Ref_prensaestopas_12V`)[0] - centro(b.tapon.geo)[0], 0, 0);
  const tapones = [b.tapon, en(b.tapon, otro)];
  {
    const z = { pilas: 62, placa: 88, ttgo: 118, empaque: 140, tapa: 178, tornillos: 198 };
    pone('despiece_emisor_bateria', { ancho: TEXTO, rotulos: 'lado', piezas: [b.base, ...prensasB, ...tapones, b.antena, en(b.pilas, mover(0, 0, z.pilas)), en(b.bms, mover(0, 0, z.pilas)), en(e8, mover(0, 0, z.placa)),
      en(b.ttgoSola, mover(0, 0, z.ttgo)), en(b.empaque, mover(0, 0, z.empaque)), en(b.tapa, mover(0, 0, z.tapa)), ...tornillos('m3x12', T('tapa', B), z.tornillos)],
    etiquetas: [{ a: 'tornillos', nombre: '4 × M3 × 12' }, { a: 'E2', nombre: 'Tapa E2' }, { a: 'E3', nombre: 'Empaque E3' }, { a: 'TTGO', nombre: 'TTGO' }, { a: 'E8', nombre: 'Placa E8', valor: 'sin reductor' }, { a: 'pilas', nombre: '2 × 18650', valor: 'en paralelo' },
      { a: 'bms', nombre: 'Protección 1S' }, { a: 'E7', nombre: 'Base E7' }, { a: 'ANT', nombre: 'Antena' }] });
  }
  {
    const Ms = recorrido(B, 'portapilas_1');
    pone('paso_b1_portapilas', { ancho: 320, piezas: [b.base, nuevo(b.pilas, Ms[0]), nuevo(b.bms, Ms[0])], guias: guias([...frente(b.pilas.geo), frente(b.bms.geo)[1]], Ms),
      etiquetas: [{ a: 'pilas', nombre: '2 × 18650', valor: 'en paralelo' }, { a: 'bms', nombre: 'Protección 1S', valor: 'cinta doble faz' }] });
  }
  {
    const Ms = recorrido(B, 'prensaestopas_T');
    const pts = [...prensasB, b.tapon].map((p) => eje(p.geo));
    pts.push(aplicar(otro, pts[2]));
    pone('paso_b3_tapones', { ancho: 320, piezas: [b.base, b.pilas, b.bms, ...[...prensasB, ...tapones].map((p) => nuevo(p, Ms[0]))], guias: guias(pts, Ms),
      etiquetas: [{ a: 'E6', nombre: 'Tapón E6', valor: 'pH y 12V' }, { a: 'PG_H', nombre: 'PG7', valor: 'T y H' }] });
  }
  {
    const Ms = recorrido(B, 'EmisorBat_Placa_Modulos');
    const c = caja(`${B}/EmisorBat_Placa_Modulos`);
    pone('paso_b2_placa', { piezas: [b.base, b.pilas, b.bms, ...prensasB, ...tapones, nuevo(e8, Ms[0])], guias: guias([[c[0], c[2], c[4]], [c[1], c[3], c[4]]], Ms),
      etiquetas: [{ a: 'E8', nombre: 'Placa E8 armada', valor: 'canto superior primero' }] });
  }
  {
    const Ms = recorrido('receptor_bateria', 'portapilas_1');
    const t = T('tapa_soporte', 'receptor_bateria');
    const alto = 86;
    pone('paso_rb1_compartimento', { ancho: 330, rotulos: 'lado', alto: 236, piezas: [r.caja, nuevo(r.pilas, mover(0, 0, 40)), nuevo(r.bms, mover(0, 0, 40)), nuevo(r.tapaSoporte, mover(0, 0, alto)), ...tornillos('m3x10', t, alto + 18, { nuevo: true })],
      guias: [...guiasTornillo('m3x10', t, alto + 18), ...guias([frente(r.pilas.geo)[1], frente(r.bms.geo)[1]], [mover(0, 0, 40), Ms.at(-1)])],
      etiquetas: [{ a: 'tornillos', nombre: '4 × M3 × 10' }, { a: 'R5', nombre: 'Tapa-soporte R5' }, { a: 'pilas', nombre: '2 × 18650', valor: 'en paralelo' }, { a: 'bms', nombre: 'Protección 1S' }, { a: 'R4', nombre: 'Compartimento R4' }] });
  }
  {
    // El cable sale por el agujero de R5 (cilindro de 3.2 de radio) y entra por la ventana USB/SD
    const [, hx, hy, , , , hz] = cargar(r.tapaSoporte.geo).cil.find((c) => c[0] === 2 && Math.abs(c[4] - 3.2) < 0.05);
    const pose = enSoporte('receptor_bateria');
    const q = caja(r.ttgo.geo);
    const entra = aplicar(pose, [q[1] - 1, (q[2] + q[3]) / 2, q[5] - 6]);
    pone('paso_rb2_terminado', { ancho: 330, alto: 280, rotulos: 'lado', piezas: [r.caja, r.tapaSoporte, ...tornillos('m3x10', T('tapa_soporte', 'receptor_bateria')), ...receptor.map((p) => en(p, pose)), nuevo({ id: 'jst', geo: tubo([[hx, hy, hz - 1], [hx + 1, hy, entra[2]], entra], 1.6, 9) })],
      etiquetas: [{ a: 'jst', nombre: 'Cable JST', valor: 'por la ventana USB/SD' }, { a: 'R4', nombre: 'Compartimento R4' }] });
  }
  return E;
}
