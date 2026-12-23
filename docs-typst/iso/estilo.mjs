/**
 * Colores por papel y hoja de estilos. Tokens de docs-typst/guia.typ.
 * Los hex están ya mezclados en Oklab: Typst (usvg) no evalúa var() ni color-mix().
 */
export const TRAZO = 0.6; // pt en el papel, el mismo en todas las figuras

const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const gam = (v) => { const c = Math.max(0, Math.min(1, v)); return Math.round(255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)); };
function oklab(hex) {
  const n = parseInt(hex.slice(1), 16);
  const [r, g, b] = [n >> 16, (n >> 8) & 255, n & 255].map((q) => lin(q / 255));
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}
export function mezcla(a, b, pct) {
  const [A, B] = [oklab(a), oklab(b)];
  const [L, u, v] = A.map((q, i) => q + ((B[i] - q) * pct) / 100);
  const l = (L + 0.3963377774 * u + 0.2158037573 * v) ** 3;
  const m = (L - 0.1055613458 * u - 0.0638541728 * v) ** 3;
  const s = (L - 0.0894841775 * u - 1.291485548 * v) ** 3;
  return '#' + [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s]
    .map((q) => gam(q).toString(16).padStart(2, '0')).join('');
}

const [PAPEL, TINTA, ACENTO] = ['#ffffff', '#141916', '#15613b'];
export const PAPELES = {
  arriba: PAPEL, izquierda: mezcla(PAPEL, TINTA, 4), derecha: mezcla(PAPEL, TINTA, 10),
  arista: mezcla(PAPEL, TINTA, 48), grabado: mezcla(PAPEL, TINTA, 55), detalle: mezcla(PAPEL, TINTA, 26),
  arribaN: mezcla(PAPEL, ACENTO, 8), izquierdaN: mezcla(PAPEL, ACENTO, 16), derechaN: mezcla(PAPEL, ACENTO, 26),
  aristaN: ACENTO, tinta: TINTA, tintaSuave: mezcla(PAPEL, TINTA, 62),
};
/** Clase del relleno según el tono que deja motor.mjs: 1-4 piezas puestas, 5-8 piezas del paso. */
export const ESTILOS = ['', 'arriba', 'izquierda', 'derecha', 'grabado', 'arriba-n', 'izquierda-n', 'derecha-n', 'grabado-n'];

export const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

export function documento(ancho, alto, cuerpo) {
  const P = PAPELES;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${ancho} ${alto}" width="${ancho}pt" height="${alto}pt">
<style>
path, circle { stroke-width: ${TRAZO}; stroke-linecap: round; stroke-linejoin: round; stroke: none; fill-rule: evenodd; }
.arriba { fill: ${P.arriba}; } .izquierda { fill: ${P.izquierda}; } .derecha { fill: ${P.derecha}; } .grabado { fill: ${P.grabado}; }
.arriba-n { fill: ${P.arribaN}; } .izquierda-n { fill: ${P.izquierdaN}; } .derecha-n { fill: ${P.derechaN}; } .grabado-n { fill: ${P.aristaN}; }
.linea { fill: none; stroke: ${P.arista}; } .linea-n { fill: none; stroke: ${P.aristaN}; }
.cama { fill: none; stroke: ${P.detalle}; }
.guia { fill: none; stroke: ${P.aristaN}; stroke-dasharray: 3 2.4; } .punta { fill: ${P.aristaN}; }
.ancla { fill: ${P.arriba}; stroke: ${P.arista}; } .ancla-n { fill: ${P.arriba}; stroke: ${P.aristaN}; }
.nombre, .nombre-n { font-family: "Inter", sans-serif; font-size: 8.5px; font-weight: 600; fill: ${P.tinta}; } .nombre-n { fill: ${P.aristaN}; }
.valor { font-family: "IBM Plex Mono", monospace; font-size: 7.2px; fill: ${P.tintaSuave}; }
</style>
${cuerpo}</svg>
`;
}
