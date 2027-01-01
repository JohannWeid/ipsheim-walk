// Verkleidungen für die Halloween-Party. gear zieht dem Kopf etwas an, wear dem Oberkörper, beides aus Grundkörpern (siehe people.js).
import * as THREE from "three";

const BLACK = 0x2a2433, WHITE = 0xfffaf0, RED = 0xd8343a, ORANGE = 0xf0842a, STRAW = 0xe2bd74, BANDAGE = 0xe9dfc6, CANDLE = 0xffdc55;
const lump = (m, size, at, hex, detail = 1, options = {}) => m.add(new THREE.IcosahedronGeometry(1, detail).scale(...size), hex, { at, ...options });
const both = (draw) => [-1, 1].forEach(draw);
const HAIR = {
  brown: { hair: [0x5a3f2e, 0x6b4c36, 0x7a5840], sides: 0x4f3728 },
  blond: { hair: [0xe0bb62, 0xecca74, 0xd2a950], sides: 0xc39c4c },
  black: { hair: [0x2e2636, 0x3a3044, 0x26202e], sides: 0x26202e },
  red: { hair: [0xa8481f, 0xc05a2a, 0x94401c], sides: 0x8a3c1a },
  none: { hair: [0, 0, 0], sides: 0x3a2c2c, style: "none" },
};

const horns = (m) => both((s) => m.add(new THREE.ConeGeometry(0.026, 0.1, 6), RED, { at: [s * 0.068, 0.325, 0.02], turn: [0.1, 0, s * -0.35] }));
const cat = (m) => both((s) => {
  m.add(new THREE.ConeGeometry(0.04, 0.085, 4), BLACK, { at: [s * 0.066, 0.325, 0], turn: [0, 0.78, 0] });
  for (const k of [-1, 1]) m.box([0.055, 0.004, 0.004], [s * 0.072, 0.112 + k * 0.012, 0.098], BLACK, { turn: [0, s * 0.5, s * k * 0.16] });
  lump(m, [0.014, 0.01, 0.01], [0, 0.128, 0.142], BLACK);
});
const witchHat = (m) => m.rod(0.225, 0.014, [0, 0.262, -0.01], BLACK, { sides: 16, turn: [-0.08, 0, 0] }).rod(0.122, 0.055, [0, 0.29, -0.012], 0x9a4fd0, { top: 0.108, sides: 12 })
  .rod(0.108, 0.2, [0, 0.41, -0.02], BLACK, { top: 0.05, sides: 12, turn: [-0.08, 0, 0.05] }).rod(0.052, 0.14, [-0.03, 0.56, -0.045], BLACK, { top: 0.004, sides: 10, turn: [-0.35, 0, 0.42] });
export const strawHat = (m) => m.add(new THREE.CylinderGeometry(0.235, 0.225, 0.018, 16).scale(1, 1, 0.86), STRAW, { at: [0, 0.255, -0.005], turn: [-0.1, 0, 0] })
  .rod(0.125, 0.11, [0, 0.31, -0.015], STRAW, { top: 0.098, sides: 12 }).rod(0.128, 0.03, [0, 0.276, -0.012], RED, { sides: 12 });
/** Weiße Torwartmaske mit Löchern. */
const mask = (m) => {
  lump(m, [0.104, 0.142, 0.07], [0, 0.128, 0.062], WHITE, 2);
  both((s) => {
    lump(m, [0.024, 0.017, 0.012], [s * 0.041, 0.158, 0.119], BLACK);
    m.add(new THREE.ConeGeometry(0.014, 0.045, 3), RED, { at: [s * 0.058, 0.098, 0.114], turn: [0, s * 0.5, s * 0.4] });
    for (const y of [0.075, 0.105]) lump(m, [0.005, 0.005, 0.005], [s * 0.022, y, 0.128], BLACK, 0);
  });
  m.add(new THREE.ConeGeometry(0.016, 0.05, 3).rotateX(Math.PI), RED, { at: [0, 0.225, 0.112], turn: [-0.45, 0, 0] });
};
const clown = (m) => {
  both((s) => {
    for (const k of [-1, 1]) m.add(new THREE.ConeGeometry(0.014, 0.05, 3).rotateX(k < 0 ? Math.PI : 0), BLACK, { at: [s * 0.041, 0.16 + k * 0.034, 0.099], turn: [k * -0.25, 0, 0] });
    m.box([0.036, 0.007, 0.006], [s * 0.054, 0.084, 0.09], RED, { turn: [0, s * 0.6, s * 0.55] });
  });
  lump(m, [0.024, 0.024, 0.024], [0, 0.128, 0.128], RED);
};
const fangs = (m) => both((s) => m.add(new THREE.ConeGeometry(0.006, 0.022, 4).rotateX(Math.PI), WHITE, { at: [s * 0.017, 0.068, 0.108] }));
/** Kürbis mit Gesicht, als Kopf oder als Laterne. */
export const pumpkin = (m) => {
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * 6.283;
    lump(m, [0.078, 0.162, 0.078], [Math.sin(a) * 0.09, 0.15, Math.cos(a) * 0.09], i % 2 ? ORANGE : 0xe2741f, 2);
  }
  m.rod(0.026, 0.08, [0.008, 0.335, 0], 0x5d7a35, { top: 0.018, sides: 6, turn: [0, 0, -0.25] });
  both((s) => m.add(new THREE.ConeGeometry(0.036, 0.055, 3), CANDLE, { at: [s * 0.056, 0.196, 0.142], turn: [0, s * 0.35, 0] }));
  for (let i = -2; i <= 2; i++) m.box([0.034, i % 2 ? 0.05 : 0.026, 0.02], [i * 0.032, 0.088 + Math.abs(i) * 0.011, 0.158 - Math.abs(i) * 0.007], CANDLE, { turn: [0, i * 0.2, 0] });
};
const skull = (m) => {
  both((s) => lump(m, [0.03, 0.033, 0.016], [s * 0.041, 0.156, 0.095], BLACK, 1));
  m.add(new THREE.ConeGeometry(0.015, 0.03, 3), BLACK, { at: [0, 0.112, 0.118] }).box([0.092, 0.03, 0.02], [0, 0.074, 0.093], WHITE);
  for (let i = -2; i <= 2; i++) m.box([0.004, 0.032, 0.004], [i * 0.017, 0.074, 0.105], BLACK);
};
const wraps = (m) => {
  for (const [y, r, tilt] of [[0.045, 0.082, 0.1], [0.085, 0.099, -0.12], [0.118, 0.108, 0.08], [0.2, 0.108, -0.1], [0.232, 0.092, 0.14], [0.258, 0.066, -0.1]]) m.rod(r, 0.026, [0, y, 0.004], y * 100 % 2 < 1 ? BANDAGE : 0xd8ccb0, { sides: 12, turn: [tilt, 0, tilt] });
  m.box([0.022, 0.15, 0.006], [-0.1, 0.06, -0.08], BANDAGE, { turn: [0.3, 0, 0.2] });
};
/** Kopfhörer und Kapuze für den DJ. */
const hood = (m) => {
  skull(m);
  lump(m, [0.142, 0.168, 0.128], [0, 0.17, -0.045], 0x4a3a66, 2);
  m.add(new THREE.TorusGeometry(0.152, 0.013, 6, 14, Math.PI), 0xff9a3c, { at: [0, 0.19, 0] });
  both((s) => m.rod(0.05, 0.045, [s * 0.152, 0.16, 0.005], 0xff9a3c, { sides: 10, turn: [0, 0, Math.PI / 2] }).rod(0.034, 0.05, [s * 0.158, 0.16, 0.005], BLACK, { sides: 10, turn: [0, 0, Math.PI / 2] }));
};

const ribs = (m) => {
  for (let i = 0; i < 4; i++) m.box([0.3 - Math.abs(i - 1.6) * 0.045, 0.026, 0.014], [0, 0.2 + i * 0.075, 0.152], WHITE);
  m.box([0.028, 0.36, 0.016], [0, 0.29, 0.155], WHITE);
};
const cape = (m) => {
  m.box([0.5, 1.02, 0.024], [0, 0.03, -0.2], 0x2c2238, { turn: [0.09, 0, 0] }).box([0.44, 0.98, 0.012], [0, 0.03, -0.184], RED, { turn: [0.09, 0, 0] });
  both((s) => m.box([0.15, 0.17, 0.02], [s * 0.115, 0.645, -0.05], RED, { turn: [-0.3, s * -0.9, s * -0.2] }).box([0.16, 0.18, 0.02], [s * 0.127, 0.645, -0.062], 0x2c2238, { turn: [-0.3, s * -0.9, s * -0.2] }));
  m.box([0.07, 0.035, 0.03], [0, 0.545, 0.13], RED).box([0.12, 0.34, 0.01], [0, 0.34, 0.15], WHITE);
};
const bandana = (m) => m.add(new THREE.ConeGeometry(0.13, 0.17, 4).rotateX(Math.PI).scale(1, 1, 0.55), RED, { at: [0, 0.5, 0.09], turn: [-0.2, 0, 0] });
const tatters = (m) => {
  for (let i = 0; i < 6; i++) m.add(new THREE.CylinderGeometry(0.226, 0.226, 0.03, 8).rotateY(Math.PI / 8).scale(1, 1, 0.7), i % 2 ? BANDAGE : 0xcfc2a4, { at: [0, 0.07 + i * 0.082, 0], turn: [0.06 * (i % 2 ? 1 : -1), 0, 0.09 * (i % 3 - 1)] });
};
/** Bettlaken von Kopf bis Knie. */
const sheet = (m) => {
  const cloth = new THREE.CylinderGeometry(0.17, 0.44, 1.32, 14, 3).scale(1, 1, 0.82), p = cloth.attributes.position;
  for (let i = 0; i < p.count; i++) if (p.getY(i) < 0) { // Falten am Saum
    const k = 1 + 0.09 * Math.sin(Math.atan2(p.getX(i), p.getZ(i)) * 7) * -p.getY(i);
    p.setXYZ(i, p.getX(i) * k, p.getY(i), p.getZ(i) * k);
  }
  m.add(cloth, WHITE, { at: [0, 0.13, 0], shade: 0.12 });
  lump(m, [0.171, 0.19, 0.16], [0, 0.79, 0], WHITE, 2);
  both((s) => lump(m, [0.027, 0.042, 0.02], [s * 0.056, 0.83, 0.146], BLACK));
  lump(m, [0.022, 0.03, 0.02], [0, 0.745, 0.156], BLACK);
};

const DARK = { legs: 0x3d3a50, shoe: 0x2a2433 };
/** Gäste der Party. */
export const GUESTS = [
  { skin: 0xf4c6a4, ...HAIR.red, style: "tails", jersey: 0x7a3fb0, trim: 0x4fc24a, ...DARK, gear: witchHat },
  { skin: 0xf0bd98, ...HAIR.brown, style: "spikes", jersey: 0xd8343a, trim: BLACK, ...DARK, gear: horns },
  { skin: 0xf4c6a4, ...HAIR.black, style: "bun", jersey: 0x3a3448, trim: 0xe85aa0, ...DARK, gear: cat },
  { skin: 0xf4c6a4, ...HAIR.blond, style: "tails", jersey: WHITE, trim: 0x4a78b8, legs: 0x4a6fa8, shoe: 0x8a5a38, gear: strawHat, wear: bandana },
  { skin: WHITE, ...HAIR.none, jersey: WHITE, trim: WHITE, legs: 0x4a6fa8, shoe: WHITE, wear: sheet },
  { skin: BANDAGE, ...HAIR.none, jersey: BANDAGE, trim: 0xcfc2a4, legs: 0xd8ccb0, shoe: BANDAGE, gear: wraps, wear: tatters },
  { skin: 0xeab694, ...HAIR.none, jersey: 0x4a7a3c, trim: ORANGE, legs: 0x4a3f3a, shoe: BLACK, gear: pumpkin },
  { skin: 0xe6dcea, ...HAIR.black, style: "mop", jersey: 0x3a3044, sleeve: WHITE, trim: RED, ...DARK, gear: fangs, wear: cape },
  { skin: 0xc68a62, ...HAIR.black, style: "curls", jersey: 0x4d5a78, trim: 0x9aa4c0, ...DARK, gear: mask },
  { skin: WHITE, ...HAIR.red, style: "curls", jersey: 0xf2c53d, trim: 0x3fa0d8, legs: 0xd8343a, shoe: BLACK, gear: clown },
];
/** Skelett mit Kapuze, ein ausgedachter DJ. */
export const DJ = { skin: 0xf4f0e2, ...HAIR.none, jersey: 0x4a3a66, trim: 0xff9a3c, legs: 0x3d3a50, shoe: 0xf4f0e2, gear: hood, wear: ribs };
