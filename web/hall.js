// Die Festhalle von innen, wenn Halloween-Party ist. Bauart nach Ansichten der echten Halle: graue Holzlatten mit Querband, hohe Fenster
// mit blauen Rahmen, helle Decke auf Leimbindern, Körbe, Ringe, Hallenuhr, Bühne. Maße geschätzt, Bar und Deko erfunden.
// Alles liegt auf einer eigenen Ebene (LAYER) am Platz der Halle: Wer drin ist, sieht nur sie, draußen ist sie unsichtbar.
// Gerechnet wird in Saalkoordinaten: Ursprung am Boden in der Mitte, +z zeigt zum Haupteingang, -z zur Bühne.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { DJ, GUESTS } from "./costumes.js";
import { paint } from "./facades.js";
import { addPerson, statues } from "./people.js";
import { Model } from "./props.js";
import { randomizer } from "./style.js";

export const LAYER = 1;
export const COUNTER = { x: 2.6, z0: 4.45, z1: 5.96, high: 1.05 }; // Theke, bedient wird an der Seite mit dem größeren z
export const TAPS = [-1.11, -0.37, 0.37, 1.11], TAP_Z = 5.08; // hier stehen die Becher unter den Hähnen
export const STAGE = { x: 4.2, z: -8.6, high: 0.95 }, DECKS = { z: -9.35, high: STAGE.high + 1.02 };
export const CUP = { high: 0.2, top: 0.06, bottom: 0.043 };
const WIDE = 8.5, LONG = 13, EAVE = 5, RIDGE = 7.1, BAY = (LONG * 2) / 6; // halbe Breite, halbe Länge, Traufe, First, Abstand der Binder
const DANCERS = 50;

const BEAM = 0xb98a58, BLUE = 0x4467cc, WHITE = 0xfffaf0, BLACK = 0x26222e, STEEL = 0x8a8f9c, ORANGE = 0xf0842a, CANDLE = 0xffd34a;
const LIGHTS = { groove: [0x4a3cff, 0x2f7bff], rise: [0x7a2cff, 0xb02cff], drop: [0xff2a4a, 0xff7a1e], stop: [0xb8b4c8, 0xb8b4c8] }; // Farben der Scheinwerfer

/** Leerer Becher aus dünnem Kunststoff mit Eichstrich bei mark (Anteil der Höhe). */
export const cupGlass = (mark) => {
  const { high, top, bottom } = CUP, r = bottom + (top - bottom) * mark;
  return new Model().add(new THREE.CylinderGeometry(top, bottom, high, 14, 1, true), 0xf4f6ff, { at: [0, high / 2, 0] }).rod(bottom, 0.006, [0, 0.003, 0], 0xf4f6ff, { sides: 14 })
    .add(new THREE.TorusGeometry(top, 0.004, 5, 16).rotateX(Math.PI / 2), 0xffffff, { at: [0, high, 0] }).add(new THREE.TorusGeometry(r + 0.001, 0.0028, 4, 16).rotateX(Math.PI / 2), 0x2f3cff, { at: [0, high * mark, 0] }).build();
};
/** Inhalt des vollen Bechers in Weiß, für Instanzfarben. */
export const cupDrink = () => new Model().rod(CUP.bottom * 0.93, CUP.high, [0, CUP.high / 2, 0], 0xffffff, { top: CUP.top * 0.93, sides: 14, shade: 0.35 }).build();

/** Kürbis: Körper in m, leuchtendes Gesicht in g. */
function pumpkin(m, g, [x, y, z], r, turn = 0) {
  const at = (u, v, w) => [x + Math.cos(turn) * u * r + Math.sin(turn) * w * r, y + v * r, z - Math.sin(turn) * u * r + Math.cos(turn) * w * r];
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * 6.283 + 0.39;
    m.add(new THREE.IcosahedronGeometry(1, 1).scale(r * 0.52, r * 0.82, r * 0.52), i % 2 ? ORANGE : 0xdc701c, { at: at(Math.sin(a) * 0.5, 0.78, Math.cos(a) * 0.5) });
  }
  m.rod(r * 0.13, r * 0.4, at(0, 1.66, 0), 0x5d7a35, { top: r * 0.09, sides: 5, turn: [0, 0, 0.2] });
  for (const s of [-1, 1]) g.add(new THREE.ConeGeometry(r * 0.2, r * 0.3, 3), CANDLE, { at: at(s * 0.33, 1.02, 0.94), turn: [0, turn, 0] });
  for (let i = -2; i <= 2; i++) g.box([r * 0.19, r * (i % 2 ? 0.27 : 0.15), r * 0.1], at(i * 0.18, 0.5 + Math.abs(i) * 0.05, 1.0 - Math.abs(i) * 0.05), CANDLE, { turn: [0, turn + i * 0.2, 0] });
}

/** Wände: Latten 12 cm breit, dazwischen auf halber Höhe und an der Traufe glatte Bänder. Kachel 1,2 x 7,2 m. */
function slats() {
  const map = paint(192, 1152, (c, w, h) => {
    const random = randomizer(4), y = (m) => h * (1 - m / 7.2);
    c.fillStyle = "#6f7684";
    c.fillRect(0, 0, w, h);
    for (let i = 0; i < 10; i++) {
      const k = 0.92 + random() * 0.14;
      c.fillStyle = `rgb(${184 * k},${192 * k},${206 * k})`;
      c.fillRect(i * 19.2 + 1.5, 0, 16.5, h);
      c.fillStyle = "rgba(110,118,134,0.35)"; // Äste
      for (let q = 0; q < 6; q++) c.fillRect(i * 19.2 + 4 + random() * 9, random() * h, 3, 3);
    }
    for (const [low, high] of [[2.2, 2.85], [4.85, 5.15]]) {
      c.fillStyle = "#6f7684";
      c.fillRect(0, y(high) - 2, w, y(low) - y(high) + 4);
      c.fillStyle = "#c6ccd8";
      c.fillRect(1, y(high), w - 2, y(low) - y(high));
    }
  });
  map.wrapS = THREE.RepeatWrapping;
  map.repeat.set(1 / 1.2, 1 / 7.2);
  map.anisotropy = 4;
  return map;
}
/** Deckenplatten mit dünnen Fugen. */
function panels() {
  const map = paint(128, 128, (c, w, h) => {
    c.fillStyle = "#a9a7ae";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#e9e7e6";
    c.fillRect(1, 1, w - 2, h - 2);
  });
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(7, 21);
  map.anisotropy = 4;
  return map;
}
/** Grauer Hallenboden mit den Linien mehrerer Spielfelder. */
const floorMap = () => paint(1024, 1536, (c, w, h) => {
  const random = randomizer(9), k = w / (WIDE * 2), at = (x, z) => [(x + WIDE) * k, (z + LONG) * k];
  c.fillStyle = "#8d8a8c";
  c.fillRect(0, 0, w, h);
  for (let i = 0; i < 2600; i++) {
    c.fillStyle = `rgba(${random() < 0.5 ? "60,58,64" : "190,186,184"},0.13)`;
    c.fillRect(random() * w, random() * h, 2 + random() * 3, 10 + random() * 50);
  }
  const box = (color, x, z) => {
    c.strokeStyle = color;
    c.lineWidth = 0.05 * k;
    c.strokeRect(...at(-x, -z), x * 2 * k, z * 2 * k);
  };
  const line = (color, ...points) => {
    c.strokeStyle = color;
    c.beginPath();
    for (const [x, z] of points) c.lineTo(...at(x, z));
    c.stroke();
  };
  box("#f2f0ea", 7.5, 12);
  line("#f2f0ea", [-7.5, 0], [7.5, 0]);
  c.beginPath();
  c.arc(...at(0, 0), 1.8 * k, 0, 6.3);
  c.stroke();
  box("#3fae5c", 4.5, 9);
  for (const z of [-3, 0, 3]) line("#3fae5c", [-4.5, z], [4.5, z]);
  box("#d8483c", 3.05, 6.7);
  line("#d8483c", [0, -6.7], [0, 6.7]);
});

/** Vorderseite des DJ-Pults. */
const front = () => paint(1024, 380, (c, w, h) => {
  const sky = c.createLinearGradient(0, 0, 0, h);
  sky.addColorStop(0, "#2a1244");
  sky.addColorStop(1, "#7a2a1c");
  c.fillStyle = sky;
  c.fillRect(0, 0, w, h);
  c.fillStyle = "#ffcf5a";
  c.beginPath();
  c.arc(w / 2, h * 0.42, 118, 0, 6.3);
  c.fill();
  c.fillStyle = "#1a1026";
  for (const [x, y, s] of [[180, 80, 1], [840, 70, 1.2], [300, 150, 0.6], [715, 165, 0.7]]) { // Fledermäuse
    c.beginPath();
    for (const [u, v] of [[0, 14], [-16, -4], [-60, -22], [-44, 6], [-24, 6], [-12, 26], [0, 18], [12, 26], [24, 6], [44, 6], [60, -22], [16, -4]]) c.lineTo(x + u * s, y + v * s);
    c.fill();
  }
  c.textAlign = "center";
  c.font = "700 92px 'Trebuchet MS', system-ui, sans-serif";
  c.lineWidth = 14;
  c.strokeStyle = "#1a1026";
  c.fillStyle = "#ff8a2a";
  c.strokeText("DJ RIPPCHEN", w / 2, h * 0.47);
  c.fillText("DJ RIPPCHEN", w / 2, h * 0.47);
});

/** Wände und Giebel als ein Netz, die Texturlage folgt den Metern. */
function shell() {
  const gable = new THREE.Shape([[-WIDE, 0], [WIDE, 0], [WIDE, EAVE], [0, RIDGE], [-WIDE, EAVE]].map(([x, y]) => new THREE.Vector2(x, y)));
  const side = new THREE.Shape([[-LONG, 0], [LONG, 0], [LONG, EAVE], [-LONG, EAVE]].map(([x, y]) => new THREE.Vector2(x, y)));
  return mergeGeometries([[gable, 0, 0, -LONG], [gable, Math.PI, 0, LONG], [side, Math.PI / 2, -WIDE, 0], [side, -Math.PI / 2, WIDE, 0]].map(([shape, turn, x, z]) => new THREE.ShapeGeometry(shape).rotateY(turn).translate(x, 0, z)));
}
const SLOPE = Math.atan2(RIDGE - EAVE, WIDE), RAFTER = Math.hypot(RIDGE - EAVE, WIDE);
const ceiling = () => mergeGeometries([-1, 1].map((s) => new THREE.PlaneGeometry(RAFTER, LONG * 2).rotateX(Math.PI / 2).rotateZ(-s * SLOPE).translate((s * WIDE) / 2, (EAVE + RIDGE) / 2, 0)));

/** Alles Feste: m wird beleuchtet, g leuchtet selbst. */
function furniture() {
  const m = new Model(), g = new Model(), random = randomizer(17);
  for (const s of [-1, 1]) {
    for (let i = 0; i < 5; i++) { // Fensterband: drei mal drei Scheiben, oben der aufgerollte Behang
      const z = -LONG + BAY * (i + 0.5), x = s * (WIDE - 0.02);
      m.box([0.05, 2.5, 2.9], [x, 3.55, z], 0x20264a);
      for (const k of [-1.45, -0.48, 0.48, 1.45]) m.box([0.1, 2.5, 0.07], [x, 3.55, z + k], BLUE);
      for (const y of [2.32, 3.1, 3.9, 4.78]) m.box([0.1, 0.07, 2.96], [x, y, z], BLUE);
      m.box([0.12, 0.16, 2.8], [x, 4.68, z], 0xe6e8f0);
    }
    for (let k = 1; k < 6; k++) { // Leimbinder, darunter Stützen, dazwischen Leuchten
      const z = -LONG + BAY * k;
      m.box([RAFTER, 0.6, 0.17], [(s * WIDE) / 2, (EAVE + RIDGE) / 2 - 0.3, z], BEAM, { turn: [0, 0, -s * SLOPE] });
      m.box([0.12, EAVE - 0.1, 0.3], [s * (WIDE - 0.05), EAVE / 2, z], 0xb4bbc8);
      m.box([0.3, 0.07, 1.5], [s * 3.6, RIDGE - 3.6 * Math.tan(SLOPE) - 0.09, z - BAY / 2], 0xf0f0f4, { turn: [0, 0, -s * SLOPE] });
      if (k % 2) m.box([0.2, 0.5, 0.26], [s * (WIDE - 0.2), 4.0, z], BLACK); // Lautsprecher
    }
    for (const k of [2, 4]) { // kleine Körbe an den Längswänden
      const z = -LONG + BAY * k, x = s * (WIDE - 0.45);
      m.box([0.04, 0.8, 1.1], [x, 3.4, z], WHITE).box([0.045, 0.3, 0.4], [x - s * 0.004, 3.3, z], BLACK).box([0.05, 0.24, 0.34], [x - s * 0.006, 3.3, z], WHITE).box([0.4, 0.05, 0.05], [x + s * 0.2, 3.4, z], STEEL);
      m.add(new THREE.TorusGeometry(0.22, 0.018, 5, 14).rotateX(Math.PI / 2), 0xe8582c, { at: [x - s * 0.26, 3.1, z] });
    }
  }
  // Großer Korb am Giebel, Ringe, Uhr und Fluchtweg
  const back = -LONG + 0.9;
  m.box([1.8, 1.05, 0.05], [0, 3.75, back], WHITE).box([0.62, 0.48, 0.055], [0, 3.62, back + 0.004], BLACK).box([0.52, 0.38, 0.06], [0, 3.62, back + 0.006], WHITE);
  m.add(new THREE.TorusGeometry(0.23, 0.02, 5, 16).rotateX(Math.PI / 2), 0xe8582c, { at: [0, 3.34, back + 0.28] });
  for (const s of [-1, 1]) m.box([0.05, 0.05, 0.95], [s * 0.55, 4.1, back - 0.45], STEEL).box([0.05, 0.05, 1.05], [s * 0.55, 3.75, back - 0.45], STEEL, { turn: [0.6, 0, 0] });
  for (const [x, z] of [[-4.3, -LONG + BAY * 3], [4.3, -LONG + BAY * 2]]) for (const s of [-0.28, 0.28]) {
    m.add(new THREE.TorusGeometry(0.11, 0.016, 5, 14), 0xe2c48c, { at: [x + s, 4.35, z + 0.25] }).rod(0.008, 1.05, [x + s, 4.98, z + 0.25], WHITE, { sides: 4 });
  }
  m.box([0.05, 0.42, 0.42], [WIDE - 0.13, 4.3, -LONG + BAY * 3], WHITE).box([0.06, 0.15, 0.025], [WIDE - 0.14, 4.36, -LONG + BAY * 3], BLACK).box([0.06, 0.025, 0.12], [WIDE - 0.14, 4.3, -LONG + BAY * 3 + 0.05], BLACK);
  g.box([0.62, 0.24, 0.04], [6.2, 2.62, -LONG + 0.04], 0x35c46a).box([0.16, 0.12, 0.05], [6.1, 2.62, -LONG + 0.045], WHITE).box([0.18, 0.03, 0.05], [6.32, 2.62, -LONG + 0.045], WHITE);

  // Bühne mit grauer Verkleidung, roten Streifen, Geländer und Treppe
  const { x: half, z: edge, high } = STAGE, deep = LONG + edge;
  m.box([half * 2, 0.1, deep], [0, high - 0.05, edge - deep / 2], 0xa87c50).box([half * 2 - 0.06, high - 0.1, deep], [0, (high - 0.1) / 2, edge - deep / 2 - 0.04], 0x7d8290);
  for (let i = 0; i < 9; i++) m.box([0.16, high - 0.1, 0.02], [-half + 0.55 + i * 0.91, (high - 0.1) / 2, edge - 0.02], 0xb8343a);
  for (const s of [-1, 1]) {
    for (let i = 0; i < 4; i++) m.rod(0.02, 1.05, [s * (half - 0.05), high + 0.52, edge - 0.6 - i * 1.15], BLACK, { sides: 5 });
    for (const y of [0.55, 1.05]) m.box([0.04, 0.04, 3.5], [s * (half - 0.05), high + y, edge - 2.3], BLACK);
    for (let i = 0; i < 4; i++) m.box([0.28, 0.05, 0.9], [s * (half + 0.18 + i * 0.28), high - 0.2 - i * 0.2, edge - 0.6], 0x6a6e7a);
    // Boxentürme und Scheinwerfer
    for (const y of [0.55, 1.6]) {
      m.box([0.86, 1.02, 0.7], [s * 3.45, high + y, edge - 0.6], BLACK);
      m.rod(0.32, 0.03, [s * 3.45, high + y - 0.08, edge - 0.24], 0x4a4654, { sides: 16, turn: [Math.PI / 2, 0, 0] }).rod(0.12, 0.05, [s * 3.45, high + y - 0.08, edge - 0.23], 0x6a6478, { sides: 12, turn: [Math.PI / 2, 0, 0] });
    }
    pumpkin(m, g, [s * 3.45, high + 2.11, edge - 0.55], 0.26, s * -0.15);
    pumpkin(m, g, [s * 1.95, high, edge - 0.3], 0.2, s * -0.1);
    pumpkin(m, g, [s * 2.45, high, edge - 0.34], 0.15, s * 0.2);
    m.box([0.34, 0.16, 0.34], [s * 2.4, high + 0.08, edge - 1.9], BLACK).box([0.22, 0.3, 0.2], [s * 2.4, high + 0.32, edge - 1.9], BLACK);
    m.rod(0.03, 2.6, [s * 7.5, 1.3, -7.6], BLACK, { sides: 6 }).box([0.3, 0.34, 0.24], [s * 7.5, 2.7, -7.6], BLACK);
  }
  // Pult: Plattenteller, Mischpult, Rechner
  const desk = DECKS.high;
  m.box([2.5, 1.0, 0.7], [0, high + 0.5, DECKS.z], 0x35303f).box([2.6, 0.05, 0.76], [0, desk - 0.02, DECKS.z], BLACK);
  for (const s of [-1, 1]) m.box([0.56, 0.06, 0.5], [s * 0.72, desk + 0.03, DECKS.z], 0x5a5668).rod(0.2, 0.02, [s * 0.72, desk + 0.07, DECKS.z], BLACK, { sides: 18 }).rod(0.07, 0.022, [s * 0.72, desk + 0.075, DECKS.z], ORANGE, { sides: 12 });
  m.box([0.4, 0.07, 0.48], [0, desk + 0.035, DECKS.z], 0x46425a);

  // Theke aus Klapptischen: helle Platte, Holzkante, vorn ein dunkles Tuch
  const { x: wide, z0, z1, high: top } = COUNTER, cz = (z0 + z1) / 2;
  m.box([wide * 2, 0.04, z1 - z0], [0, top - 0.02, cz], 0xd4d2d0).box([wide * 2 + 0.05, 0.075, 0.045], [0, top - 0.035, z1], 0xd98a45).box([wide * 2 + 0.05, 0.075, 0.045], [0, top - 0.035, z0], 0xd98a45);
  m.box([wide * 2, top - 0.08, 0.05], [0, (top - 0.08) / 2, z0 + 0.1], 0x4a2f66);
  for (const x of [-0.87, 0.87]) m.box([0.012, 0.002, z1 - z0], [x, top + 0.001, cz], 0x8a868c);
  // Lichterkette über der Theke
  for (const s of [-1, 1]) m.rod(0.035, 2.95, [s * (wide + 0.05), 1.47, z0 + 0.1], 0x6b4a34, { sides: 6 });
  const sag = (i) => 2.9 - 0.22 * (1 - ((i % 7) / 3.5 - 1) ** 2), gap = wide / 7;
  for (let i = 0; i <= 14; i++) {
    const x = -wide + i * gap, drop = i === 14 ? 0 : sag(i) - (i % 7 === 6 ? 2.9 : sag(i + 1));
    g.ball(0.042, [x, sag(i) - 0.04, z0 + 0.1], i % 3 === 1 ? 0xb06aff : i % 3 ? 0x7dff6a : 0xffa03c, { detail: 1 });
    if (i < 14) m.box([Math.hypot(gap, drop), 0.01, 0.01], [x + gap / 2, sag(i) - drop / 2, z0 + 0.1], BLACK, { turn: [0, 0, -Math.atan2(drop, gap)] });
  }
  taps(m, g);
  // Papierfledermäuse unter der Decke
  for (let i = 0; i < 16; i++) {
    const x = -6.6 + random() * 13.2, z = -7.5 + random() * 9.5, y = 4.2 + random() * 0.8, size = 0.8 + random() * 0.6, turn = random() * 0.8 - 0.4;
    for (const s of [-1, 1]) m.box([0.3 * size, 0.012, 0.17 * size], [x + s * 0.15 * size * Math.cos(turn), y + 0.045 * size, z], BLACK, { turn: [0.9, turn, s * 0.45] });
    m.ball(0.06 * size, [x, y, z], BLACK).rod(0.004, 0.9, [x, y + 0.45, z], 0x6a6478, { sides: 3 });
  }
  return [m.build(), g.build()];
}

/** Die vier Ausschankstellen: Zapfsäule, Hexenkessel, Blutkonserve und Kürbis. */
function taps(m, g) {
  const y = COUNTER.high, z = TAP_Z - 0.2, spout = (x, color = STEEL) => m.rod(0.02, 0.2, [x, y + 0.36, TAP_Z - 0.09], color, { sides: 7, turn: [Math.PI / 2 - 0.12, 0, 0] }).rod(0.018, 0.06, [x, y + 0.325, TAP_Z], color, { sides: 7 });
  for (const x of TAPS) m.box([0.3, 0.02, 0.24], [x, y + 0.01, TAP_Z], 0x6a6e7a).box([0.26, 0.004, 0.2], [x, y + 0.022, TAP_Z], 0x4a4654);
  const [beer, brew, blood, bowl] = TAPS;
  m.rod(0.05, 0.46, [beer, y + 0.23, z], 0xe0ac40, { sides: 12 }).rod(0.085, 0.03, [beer, y + 0.015, z], 0xc08a2c, { sides: 14 }).add(new THREE.IcosahedronGeometry(0.062, 2), 0xe0ac40, { at: [beer, y + 0.48, z] }).rod(0.017, 0.16, [beer, y + 0.47, z + 0.13], WHITE, { sides: 8, turn: [0.5, 0, 0] });
  spout(beer, 0xe0ac40);
  // Kessel auf drei Beinen
  m.add(new THREE.SphereGeometry(0.16, 14, 9, 0, 6.3, 0.9, 2.25), 0x453f52, { at: [brew, y + 0.38, z - 0.03] }).add(new THREE.TorusGeometry(0.128, 0.018, 6, 18).rotateX(Math.PI / 2), 0x5a5368, { at: [brew, y + 0.482, z - 0.03] });
  for (const a of [0.5, 2.6, 4.7]) m.rod(0.016, 0.24, [brew + Math.cos(a) * 0.1, y + 0.12, z - 0.03 + Math.sin(a) * 0.1], 0x453f52, { sides: 5 });
  g.rod(0.122, 0.01, [brew, y + 0.482, z - 0.03], 0x6be83c, { sides: 18 });
  for (const [u, v, r] of [[-0.05, 0.03, 0.03], [0.04, -0.03, 0.036], [0.05, 0.05, 0.02]]) g.ball(r, [brew + u, y + 0.49, z - 0.03 + v], 0xa4ff6a, { detail: 1 });
  spout(brew, 0x5a5368);
  // Blutkonserve am Ständer
  const bag = blood - 0.19, hang = z - 0.04; // neben dem Hahn, sonst verdeckt sie den Gast
  m.rod(0.014, 0.86, [blood - 0.05, y + 0.43, hang], STEEL, { sides: 7 }).box([0.18, 0.014, 0.014], [blood - 0.13, y + 0.85, hang], STEEL).rod(0.08, 0.02, [blood - 0.05, y + 0.01, hang], STEEL, { sides: 12 });
  m.box([0.19, 0.25, 0.055], [bag, y + 0.67, hang], 0xc81e34).box([0.19, 0.05, 0.058], [bag, y + 0.785, hang], 0xf0d8dc).box([0.12, 0.09, 0.06], [bag, y + 0.65, hang + 0.002], WHITE).box([0.022, 0.06, 0.064], [bag, y + 0.65, hang + 0.003], 0xc81e34).box([0.06, 0.022, 0.064], [bag, y + 0.65, hang + 0.003], 0xc81e34);
  m.rod(0.01, 0.16, [bag, y + 0.48, hang], 0xc81e34, { sides: 6 }).rod(0.01, 0.2, [bag + 0.09, y + 0.39, hang + 0.01], 0xc81e34, { sides: 6, turn: [0, 0, 1.2] });
  spout(blood);
  pumpkin(m, g, [bowl, y + 0.13, z - 0.04], 0.21);
  m.rod(0.13, 0.14, [bowl, y + 0.07, z - 0.04], 0x7a5236, { sides: 10 });
  spout(bowl, 0x7a5236);
}

/** Lichtkegel: an den Rändern weich, nach vorn schwächer. Einheitskegel vom Ursprung nach oben. */
function beamMesh(count) {
  const mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 0.12, 1, 20, 1, true).translate(0, 0.5, 0), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { power: { value: 1 } },
    vertexShader: /* glsl */ `
      varying vec3 vNormal, vView, vTint;
      varying float vAlong;
      void main() {
        vec4 at = modelViewMatrix * instanceMatrix * vec4(position, 1.0);
        mat3 turn = mat3(instanceMatrix);
        vNormal = normalMatrix * turn * (normal / vec3(dot(turn[0], turn[0]), dot(turn[1], turn[1]), dot(turn[2], turn[2])));
        vView = -at.xyz;
        vAlong = position.y;
        vTint = instanceColor;
        gl_Position = projectionMatrix * at;
      }`,
    fragmentShader: /* glsl */ `
      uniform float power;
      varying vec3 vNormal, vView, vTint;
      varying float vAlong;
      void main() {
        float edge = abs(dot(normalize(vNormal), normalize(vView)));
        gl_FragColor = vec4(vTint * power * edge * edge * pow(1.0 - vAlong, 1.4) * 0.5, 1.0);
        #include <colorspace_fragment>
      }`,
  }), count);
  mesh.setColorAt(0, new THREE.Color(1, 1, 1)); // legt die Instanzfarben an
  mesh.frustumCulled = false;
  mesh.renderOrder = 20;
  return mesh;
}
const LAMPS = [ // Scheinwerfer: Ort, Richtung, Schwenk quer und längs
  { at: [-2.4, 1.5, -10.5], aim: [-0.5, 1.5, 0.5], swing: [0.35, 0.5] }, { at: [2.4, 1.5, -10.5], aim: [0.5, 1.5, 0.5], swing: [-0.35, 0.5] },
  { at: [-7.5, 2.8, -7.6], aim: [1.1, 0.35, 1.1], swing: [0.5, 0.3] }, { at: [7.5, 2.8, -7.6], aim: [-1.1, 0.35, 1.1], swing: [-0.5, 0.3] },
  { at: [-7.5, 2.6, -7.6], aim: [1.0, -0.42, 1.2], swing: [-0.5, 0.4] }, { at: [7.5, 2.6, -7.6], aim: [-1.0, -0.42, 1.2], swing: [0.5, 0.4] },
];
/** Wo ein Strahl auf Decke, Wand oder Boden trifft: {t, normal}. */
function strike(o, d) {
  const k = (RIDGE - EAVE) / WIDE, planes = [[0, 1, 0, 0], [1, 0, 0, WIDE], [-1, 0, 0, WIDE], [0, 0, 1, LONG], [0, 0, -1, LONG], [-k, -1, 0, RIDGE], [k, -1, 0, RIDGE]];
  let t = 60, normal = null;
  for (const [a, b, c, e] of planes) {
    const toward = a * d.x + b * d.y + c * d.z;
    if (toward > -1e-4) continue;
    const s = -(a * o.x + b * o.y + c * o.z + e) / toward;
    if (s > 0 && s < t) [t, normal] = [s, new THREE.Vector3(a, b, c).normalize()];
  }
  return { t, normal };
}

/**
 * Baut den Saal an der Stelle x, y, z mit Drehung yaw auf. person() stellt Figuren auf, world() rechnet Saal- in Spielkoordinaten um,
 * update() bewegt Licht, Tanzende und DJ.
 */
export function buildHall(scene, { x, y, z, yaw }) {
  const hall = new THREE.Group(), plain = new THREE.MeshLambertMaterial({ vertexColors: true });
  hall.position.set(x, y, z);
  hall.rotation.y = yaw;
  scene.add(hall);
  const put = (geometry, material = plain, parent = hall) => {
    const mesh = new THREE.Mesh(geometry, material);
    parent.add(mesh);
    return mesh;
  };
  const many = (geometry, count, material = plain) => {
    const mesh = new THREE.InstancedMesh(geometry, material, count);
    mesh.frustumCulled = false;
    hall.add(mesh);
    return mesh;
  };
  const [solid, glow] = furniture();
  put(solid);
  put(glow, new THREE.MeshBasicMaterial({ vertexColors: true }));
  put(shell(), new THREE.MeshLambertMaterial({ map: slats() }));
  put(ceiling(), new THREE.MeshLambertMaterial({ map: panels() }));
  put(new THREE.PlaneGeometry(WIDE * 2, LONG * 2).rotateX(-Math.PI / 2), new THREE.MeshLambertMaterial({ map: floorMap() }));
  put(new THREE.PlaneGeometry(2.5, 0.94), new THREE.MeshBasicMaterial({ map: front() })).position.set(0, STAGE.high + 0.5, DECKS.z + 0.36);
  const bars = many(new THREE.BoxGeometry(0.15, 1, 0.02).translate(0, 0.5, 0), 12, new THREE.MeshBasicMaterial());

  // Licht: blaues Grundlicht, Farbe von der Bühne, warme Lampen über der Theke
  const wash = new THREE.HemisphereLight(0x7478ff, 0x3a2c78, 1.5), show = new THREE.DirectionalLight(0xffffff, 1.1), lamp = new THREE.PointLight(0xffc48c, 9, 7, 1.5);
  show.position.set(-3, 5, -9);
  lamp.position.set(0, 2.7, 6.5);
  hall.add(wash, show, show.target, lamp);
  const beams = beamMesh(LAMPS.length), spots = many(new THREE.CircleGeometry(1, 24), LAMPS.length, new THREE.MeshBasicMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, map: paint(64, 64, (c) => {
      const light = c.createRadialGradient(32, 32, 0, 32, 32, 32);
      for (const [k, color] of [[0, "#fff"], [0.72, "#ccc"], [1, "#000"]]) light.addColorStop(k, color);
      c.fillStyle = light;
      c.fillRect(0, 0, 64, 64);
    }),
  }));
  spots.renderOrder = 19;
  hall.add(beams);

  // Tanzende: je Verkleidung und Haltung ein Netz mit vielen Instanzen
  const POSES = {
    left: { lean: 0.1, rx: -1.3, rz: -0.35, re: -1.5, lx: -0.3, lz: 0.35, le: -1.2, rt: -0.25, rk: 0.5 },
    right: { lean: -0.1, rx: -0.3, rz: -0.35, re: -1.2, lx: -1.3, lz: 0.35, le: -1.5, lt: -0.25, lk: 0.5 },
    up: { bend: -0.05, tilt: -0.15, rx: -2.75, rz: -0.3, re: -0.35, lx: -2.6, lz: 0.35, le: -0.45, rt: -0.12, rk: 0.25 },
    still: { rx: 0.05, lx: 0.05, tilt: 0.05 },
  };
  const names = Object.keys(POSES), random = randomizer(33), dancers = [];
  for (let tries = 0; dancers.length < DANCERS && tries < 3000; tries++) {
    const u = (random() * 2 - 1) * 7.3, v = -7.4 + random() * 9, near = v > 0.6;
    if (Math.abs(u) < (near ? 0.75 : 0.5) || dancers.some((d) => Math.hypot(d.x - u, d.z - v) < 0.82)) continue; // Blick zum DJ frei lassen
    dancers.push({ x: u, z: v, look: dancers.length % GUESTS.length, size: 0.92 + random() * 0.12, yaw: random() < 0.55 ? (random() - 0.5) * 1.9 : Math.PI + (random() - 0.5) * 1.6, phase: random() * 6.28, odd: random() < 0.5, wild: random() < 0.22 });
  }
  const crowd = GUESTS.map((look) => statues(look, Object.values(POSES)).map((geometry) => many(geometry, Math.ceil(DANCERS / GUESTS.length))));

  const world = (u, v) => [x + Math.sin(yaw) * v + Math.cos(yaw) * u, z + Math.cos(yaw) * v - Math.sin(yaw) * u], people = [];
  const person = (u, high, v, turn, look, size = 1) => {
    const [px, pz] = world(u, v), who = addPerson(scene, { x: px, y: y + high, z: pz, yaw: yaw + turn, size, lively: true, grounded: false }, look);
    who.pose = {};
    people.push(who);
    return who;
  };
  const dj = person(0, STAGE.high, DECKS.z - 0.72, 0, DJ, 1.08);

  const base = new THREE.Matrix4(), part = new THREE.Matrix4(), size = new THREE.Vector3(), spin = new THREE.Quaternion(), from = new THREE.Vector3(), way = new THREE.Vector3(), color = new THREE.Color(), tint = new THREE.Color(), up = new THREE.Vector3(0, 1, 0), ahead = new THREE.Vector3(0, 0, 1);

  function shine(clock, beat, mode) {
    const pulse = 1 - (beat % 1), [first, second] = LIGHTS[mode], quiet = mode === "stop";
    LAMPS.forEach(({ at, aim, swing }, i) => {
      const t = quiet ? 0 : beat * (mode === "drop" ? 0.79 : 0.39) + i;
      from.set(...at);
      way.set(aim[0] + Math.sin(t) * swing[0], aim[1], aim[2] + Math.cos(t * 0.8) * swing[1]).normalize();
      const { t: far, normal } = strike(from, way), wide = 0.35 + far * 0.055;
      tint.set((i + Math.floor(beat / 8)) % 2 ? second : first).multiplyScalar(quiet ? 0 : mode === "rise" ? 0.5 + 0.5 * pulse : 0.65 + 0.5 * pulse);
      beams.setMatrixAt(i, part.compose(from, spin.setFromUnitVectors(up, way), size.set(wide, far, wide)));
      beams.setColorAt(i, tint);
      from.addScaledVector(way, far).addScaledVector(normal, 0.05);
      spots.setMatrixAt(i, part.compose(from, spin.setFromUnitVectors(ahead, normal), size.set(wide * 1.2, wide * 1.2, 1)));
      spots.setColorAt(i, tint.multiplyScalar(0.8));
    });
    for (const mesh of [beams, spots]) mesh.instanceMatrix.needsUpdate = mesh.instanceColor.needsUpdate = true;
    show.color.lerp(color.set(quiet ? 0xfff2e0 : mode === "drop" ? 0xff3a50 : mode === "rise" ? 0xc05aff : 0x9a6aff), 0.12);
    show.intensity = quiet ? 1.2 : 1.1 + (mode === "drop" ? 1.2 : 0.5) * pulse;
    wash.color.lerp(color.set(quiet ? 0xf4ecff : mode === "drop" ? 0x9a5cff : 0x6a74ff), 0.08);
    wash.intensity = quiet ? 1.9 : 1.45;
    for (let i = 0; i < 12; i++) {
      const loud = quiet ? 0.03 : 0.07 + 0.2 * pulse * Math.abs(Math.sin(i * 2.1 + Math.floor(beat) * 1.7)) + 0.06 * Math.abs(Math.sin(clock * 9 + i * 1.3));
      bars.setMatrixAt(i, part.makeScale(1, loud, 1).setPosition(-1.1 + i * 0.2, STAGE.high + 0.06, DECKS.z + 0.38));
      bars.setColorAt(i, tint.setHSL(0.02 + 0.09 * (i / 11), 1, 0.55));
    }
    bars.instanceMatrix.needsUpdate = bars.instanceColor.needsUpdate = true;
  }
  function dance(clock, beat, mode, cup) {
    const counts = crowd.map(() => names.map(() => 0)), quiet = mode === "stop", hop = Math.abs(Math.sin(beat * Math.PI));
    for (const d of dancers) {
      const reach = cup && Math.hypot(cup.x - d.x, cup.z - d.z) < 1.5, side = (Math.floor(beat + 0.5) + d.odd) % 2; // die Haltung wechselt, wenn die Füße am Boden sind
      const pose = reach ? 2 : quiet ? 3 : mode === "groove" ? (d.wild ? 2 : side) : mode === "drop" ? 2 : d.wild ? 2 : 3;
      const high = quiet ? 0 : (mode === "drop" ? 0.2 : 0.055) * hop, sway = quiet ? 0 : Math.sin((beat / 2) * Math.PI + d.phase) * 0.05;
      base.makeRotationY(d.yaw + (quiet ? 0 : Math.sin(beat * 0.35 + d.phase) * 0.35)).scale(size.set(d.size, d.size * (mode === "rise" ? 0.9 : 1), d.size));
      const n = counts[d.look][pose]++;
      crowd[d.look][pose].setMatrixAt(n, part.makeRotationZ(sway).multiply(base).setPosition(d.x, high, d.z));
    }
    crowd.forEach((set, i) => set.forEach((mesh, k) => {
      mesh.count = counts[i][k];
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
    }));
  }
  /** mood: "thirsty" oder "drinks", sonst macht er Musik. */
  function mix(dt, beat, mode, mood, eye) {
    const nod = Math.abs(Math.sin(beat * Math.PI)), scratch = Math.sin(beat * Math.PI) * 0.18;
    dj.pace = 14;
    dj.lift = mode === "drop" ? nod * 0.16 : 0;
    dj.pose = mood === "drinks" ? { yaw: 0, tilt: -0.35, rx: -1.5, rz: 0.25, re: -1.75, lx: -0.8, lz: 0.2, le: -0.6 }
      : mode === "stop" ? { yaw: 0, tilt: 0.1, rx: -0.75, rz: 0.45, re: -1.5, lx: -0.75, lz: -0.45, le: -1.5 } // Arme verschränkt
      : mood === "thirsty" ? { yaw: 0, tilt: 0, rx: -2.6, rz: -0.3 + Math.sin(beat * Math.PI) * 0.35, re: -0.3, lx: -0.8, lz: 0.2, le: -0.6 }
      : mode === "drop" ? { yaw: 0, tilt: -0.1, rx: -2.7, rz: -0.35, re: -0.3, lx: -2.7, lz: 0.35, le: -0.3 }
      : { yaw: 0.35, tilt: 0.12 + nod * 0.16, bend: 0.12, lean: -0.05, rx: -0.85 + scratch, rz: -0.2, re: -0.6, lx: -1.9, lz: 0.55, le: -2.1 }; // eine Hand am Kopfhörer
    dj.update(dt, eye);
  }

  return {
    hall, dj, world, put, many, person,
    /** Alles auf die Ebene des Saals legen. Aufrufen, wenn die Einrichtung vollständig ist. */
    settle() {
      hall.traverse((o) => o.layers.set(LAYER));
      for (const who of people) who.joints.hips.parent.traverse((o) => o.layers.set(LAYER));
      hall.updateMatrixWorld(true);
    },
    /** beat: Schläge der Musik, mode wie in music.js, mood: siehe mix, cup: Becher, der gerade über die Köpfe wandert, eye: Kamera. */
    update(dt, { clock, beat, mode, mood, cup, eye }) {
      shine(clock, beat, mode);
      dance(clock, beat, mode, cup);
      mix(dt, beat, mode, mood, eye);
    },
  };
}
