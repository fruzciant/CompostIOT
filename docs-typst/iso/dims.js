/**
 * Exact real-world millimeter dimensions from FreeCAD CAD scripts
 * (build_emisor.py, build_receptor.py, ciot_common.py, sensors.py).
 *
 * 1 world unit = 1 mm.
 */

// --- LILYGO TTGO LoRa32 V2.1_1.6 (T3 V1.6.1) ---
export const TTGO = {
  pcbX: 27.13,
  pcbY: 64.47,
  pcbT: 1.0,
  oledW: 24.7, // along pcbY (-6.88..17.82)
  oledD: 16.8, // along pcbX (-8.54..8.26)
  oledH: 2.5,
  smaOffsetY: -17.73, // from PCB center along pcbY
  smaZBack: 7.5, // behind OLED face
  smaProtrude: 6.47,
  antLen: 50.0,
  antNutD: 9.3,
  antBodyD: 7.8,
  holesS: [
    [-10.12, 29.67],
    [12.03, 29.67],
  ],
};

// --- Emisor (rev. B) ---
// World mapping for flat open box:
//   x_iso = X_cad + 78   (0..156, long side along +x)
//   y_iso = 50 - Y_cad   (0..100, +y = bottom wall with 5 ports facing viewer)
//   z_iso = Z_cad        (0..H)
export const EMISOR = {
  L: 156,
  W: 100,
  H: 36,
  HBat: 54, // 36 + (21 - 3)
  wall: 3,
  floor: 3,
  rOut: 7,
  rimW: 6.5,
  lidT: 3.5,
  roofT: 3,
  roofExt: 18,
  earExt: 18,
  earY: 80,
  earT: 6,
  bossOff: 8,
  bossR: 4.5,
  glandZ: 15,
  // Ports on y = 100 (+y left face), left-to-right along x:
  ports: [
    { name: 'pH', x: 78 - 54, d: 15.4, z: 15, kind: 'PG9' },
    { name: '12V', x: 78 - 31, d: 15.4, z: 15, kind: 'PG9' },
    { name: 'T', x: 78 - 12, d: 12.7, z: 15, kind: 'PG7' },
    { name: 'ANT', x: 78 + 30 - 17.73, d: 11.0, z: 36 - 1.5 - 3.7 - 7.5, kind: 'ANT' },
    { name: 'H', x: 78 + 34, d: 12.7, z: 15, kind: 'PG7' },
  ],
  // Module plate E4/E8: CAD X = -64..64, Y = -12.5..46
  plate: {
    x: 78 - 64, // 14
    y: 50 - 46, // 4
    w: 128,
    d: 58.5,
    t: 2.5,
    zRed: 6, // FLOOR 3 + BOSS 3
    zBat: 24, // FLOOR 3 + BAY_H 21
    screws: [
      [78 - 58, 50 - -4],
      [78 + 58, 50 - -4],
      [78 + 58, 50 - 38],
      [78 - 4, 50 - 40],
    ],
  },
  // Modules on plate (centers in iso x,y):
  perfC: [78 - 6, 50 - 4], // [72, 46], size 70 x 30
  buckC: [78 - 36, 50 - 33], // [42, 17], size 43.5 x 21.2
  lm393C: [78 + 22, 50 - 33], // [100, 17], size 32 x 14
  // TTGO in emisor: cx=30 -> x=108, cy=-29.435 -> y=79.435
  ttgoC: [78 + 30, 50 - -29.435], // [108, 79.435], size 64.47 x 27.13
  ttgoZBackRed: 36 - 1.5 - 3.7 - 1.0, // 29.8
  ttgoZBackBat: 54 - 1.5 - 3.7 - 1.0, // 47.8
  // OLED window center in emisor:
  oledWinC: [78 + 30 + 5.5, 50 - (-29.435 - 1.0)], // [113.5, 80.435]
  oledWin: [25, 14],
  lens: [30, 19, 2],
  // Battery holders in E7: CAD x0=-50, y0a=-11.5, y0b=12.5 (W=21, gap=3, L=78)
  holders: [
    { x: 78 - 50, y: 50 - (12.5 + 21), w: 78, d: 21, h: 20 }, // upper holder (y=16.5..37.5)
    { x: 78 - 50, y: 50 - (-11.5 + 21), w: 78, d: 21, h: 20 }, // lower holder (y=40.5..61.5)
  ],
  bmsC: [78 + 41, 50 - 0], // [119, 50]
};

// --- Receptor (rev. B) ---
// Flat open box mapping:
//   x_iso = X_cad + 40.4  (0..80.8)
//   y_iso = 16.6 - Y_cad  (0..41.6, +y = bottom wall with ON/OFF & RST; -y = top wall with ANT)
//   z_iso = Z_cad         (0..20)
export const RECEPTOR = {
  L: 80.8,
  W: 41.6,
  H: 20.0,
  wall: 2.4,
  floor: 2.4,
  rOut: 5.0,
  lidT: 2.5,
  // 3 corner bosses: (XI0+5, YI1-4.5), (XI0+5, YI0+4.5), (XI1-2.5, YI0+4.5)
  bosses: [
    [40.4 - 33.0, 16.6 - 9.7],
    [40.4 - 33.0, 16.6 - -18.1],
    [40.4 + 35.5, 16.6 - -18.1],
  ],
  // TTGO in receptor (sma_arriba): cx=38-0.3-32.235=5.465, cy=14.2-0.6-13.565=0.035
  ttgoC: [40.4 + 5.465, 16.6 - 0.035], // [45.865, 16.565]
  ttgoZBack: 20 - 1.0 - 3.7 - 1.0, // 14.3
  antX: 40.4 + 5.465 - -17.73, // 63.6
  antZ: 20 - 1.0 - 3.7 - 7.5, // 7.8
  oledWinC: [40.4 + 5.465 - 5.5, 16.6 - (0.035 + 1.0)], // [40.365, 15.565]
  oledWin: [25, 14],
  // Stand R3: base 105.8 x 62 x 3, tilted 12 deg
  stand: {
    L: 105.8,
    W: 62,
    Wbat: 66,
    baseT: 3,
    chLen: 87,
    chDepth: 28.3,
    backH: 28.6,
    frontH: 6.6,
    tiltDeg: 12,
  },
  // Battery box R4: 105.8 x 66 x 23.4
  battBox: {
    L: 105.8,
    W: 66,
    H: 23.4,
    wall: 2.4,
    floor: 2.4,
  },
};

export const SENSORS = {
  perf: { w: 70, d: 30, t: 1.6 },
  buck: { w: 43.5, d: 21.2, t: 1.6, h: 12 },
  lm393: { w: 32, d: 14, t: 1.6, h: 8.5 },
  fork: { w: 20, l: 60, t: 1.6, headL: 12 },
  cap: { w: 24.4, d: 15.2, h: 20, nozzleH: 9 },
  glands: {
    PG7: { threadD: 12.5, hexAF: 15, flangeH: 3, domeD: 16, domeH: 17, nutAF: 15, nutH: 4 },
    PG9: { threadD: 15.2, hexAF: 19, flangeH: 3, domeD: 20, domeH: 21, nutAF: 19, nutH: 4.5 },
  },
};
