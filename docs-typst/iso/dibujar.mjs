/** node dibujar.mjs [texto ...]: escribe en ../assets/iso/ las escenas cuyo nombre lo contiene. */
import fs from 'node:fs';
import path from 'node:path';
import { dibujar } from './motor.mjs';
import { GEO } from './formas.mjs';
import { escenas, medidas } from './escenas.mjs';

const SALIDA = process.env.CIOT_SALIDA || path.resolve(import.meta.dirname, '../assets/iso');
const FICHAS = path.join(GEO, 'fichas');
fs.mkdirSync(SALIDA, { recursive: true });
fs.mkdirSync(FICHAS, { recursive: true });
const filtro = process.argv.slice(2);
let fallas = 0;
for (const e of escenas()) {
  if (filtro.length && !filtro.some((f) => e.nombre.includes(f))) continue;
  const t0 = performance.now();
  try {
    const { svg, ficha } = dibujar(e);
    fs.writeFileSync(path.join(SALIDA, `${e.nombre}.svg`), svg);
    fs.writeFileSync(path.join(FICHAS, `${e.nombre}.json`), JSON.stringify(ficha));
    console.log(`${e.nombre.padEnd(26)} ${ficha.ancho}×${ficha.alto} pt  ${(svg.length / 1024).toFixed(0)} KB  ${((performance.now() - t0) / 1000).toFixed(1)} s`);
  } catch (err) {
    fallas++;
    console.error(`${e.nombre}: ${process.env.CIOT_TRAZA ? err.stack : err.message}`);
  }
}
if (!filtro.length) fs.writeFileSync(path.join(SALIDA, 'medidas.json'), JSON.stringify(medidas(), null, 1));
if (fallas) { console.error(`${fallas} figuras con error`); process.exit(1); }
