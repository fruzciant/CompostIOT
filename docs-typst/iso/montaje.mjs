/**
 * Lee hardware-cad/build/montaje.json, que escribe la comprobación del CAD: el movimiento real de
 * montaje de cada pieza, el asiento de cada tornillo y la pose del receptor en su soporte.
 */
import fs from 'node:fs';
import { componer, giro, mover, quieto } from './formas.mjs';

const M = JSON.parse(fs.readFileSync(new URL('../../hardware-cad/build/montaje.json', import.meta.url)));
const plana = (m) => m.slice(0, 3).flat();

/** Matrices de la pieza en cada parada, de donde empieza a su sitio (la última es la identidad). */
export function recorrido(nodo, pieza) {
  const p = M[nodo].pasos.find((q) => q.pieza === pieza || q.breps.includes(pieza));
  if (!p) throw new Error(`montaje.json no dice cómo entra ${pieza} en ${nodo}`);
  const Ms = [plana(p.matriz_inicial)];
  for (const { giro: g, traslacion: t } of p.movimientos) {
    // El giro se parte en tramos para que la guía dibuje el arco y no la cuerda
    const n = g ? 6 : 1;
    const ini = Ms.at(-1);
    for (let i = 1; i <= n; i++) {
      const s = i / n;
      Ms.push(componer(ini, g ? giro(g.eje, g.angulo * s, g.centro) : quieto, mover(...(t || [0, 0, 0]).map((q) => q * s))));
    }
  }
  if (Ms.at(-1).some((q, i) => Math.abs(q - quieto[i]) > 2e-3)) throw new Error(`${pieza}: el recorrido de montaje.json no termina en su sitio`);
  Ms[Ms.length - 1] = quieto;
  return Ms;
}

/** Asientos [x, y, z] de un grupo de tornillos (todos entran por -Z). */
export const asientos = (nodo, grupo) => M[nodo].tornillos.filter((t) => t.grupo === grupo).map((t) => t.asiento);

/** Pose del receptor, en coordenadas de ensamble, sobre el soporte R3 (o R5 con batería). */
export const enSoporte = (nodo = 'receptor') => plana(M[nodo].receptor_en_soporte.matriz);
