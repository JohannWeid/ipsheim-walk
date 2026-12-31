// Modelle für das Gabelstapler-Spiel (stapler.js): Stapler, Palette, Weinkiste, Scherben, Anhänger, Absperrkegel, Pfeil.
import * as THREE from "three";
import { Model } from "./props.js";
import { randomizer } from "./style.js";

const YELLOW = 0xf2b63f, DARK = 0x4a4752, STEEL = 0x7b808a, RUBBER = 0x3a3742, WOOD = 0xd9b27c, PLANK = 0xc2965f;
const GLASS = [0x3f6b3c, 0x5a2434, 0x3f6b3c, 0x8a7a3a], FOIL = [0xd8b04a, 0xb03a48, 0xe9e2d0, 0xb03a48];

/** Räder: vorn groß und fest, hinten klein und gelenkt. Der Ursprung des Staplers liegt am Boden unter der Vorderachse, +z ist vorn. */
export const WHEELS = [[0.41, 0, 0.24], [-0.41, 0, 0.24], [0.33, -1.15, 0.2], [-0.33, -1.15, 0.2]];
export const FLOOR = 0.38; // Höhe des Bodenblechs, darauf stehen die Füße des Fahrers

export const forkliftWheel = () => new Model()
  .rod(1, 0.17, [0, 0, 0], RUBBER, { sides: 12, turn: [0, 0, Math.PI / 2] }).rod(0.55, 0.19, [0, 0, 0], 0xe8dfd0, { sides: 8, turn: [0, 0, Math.PI / 2] })
  .box([0.2, 0.9, 0.16], [0, 0, 0], STEEL).build();

/** Fahrgestell mit Sitz, Schutzdach und dem festen Teil des Hubgerüsts. */
export function forkliftBody() {
  const m = new Model().box([0.66, 0.22, 1.5], [0, 0.3, -0.55], DARK).box([0.98, 0.3, 0.56], [0, 0.55, -0.72], YELLOW, { shade: 0.14 });
  m.box([0.98, 0.56, 0.36], [0, 0.6, -1.17], YELLOW, { shade: 0.16 }).box([0.84, 0.44, 0.16], [0, 0.58, -1.4], YELLOW, { shade: 0.16 }); // Gegengewicht
  m.box([0.5, 0.1, 0.02], [0, 0.66, -1.485], DARK).box([0.99, 0.07, 0.57], [0, 0.44, -0.72], DARK);
  for (const s of [-1, 1]) m.box([0.12, 0.08, 0.02], [s * 0.33, 0.73, -1.485], 0xd9463e);
  m.box([0.86, 0.04, 0.62], [0, FLOOR - 0.02, -0.12], DARK).box([0.62, 0.1, 0.5], [0, 0.72, -0.64], DARK); // Bodenblech, Haube
  m.box([0.46, 0.08, 0.42], [0, 0.79, -0.56], 0x5d5866).box([0.46, 0.44, 0.09], [0, 1.02, -0.8], 0x5d5866, { turn: [-0.14, 0, 0] });
  m.box([0.86, 0.42, 0.1], [0, 0.58, 0.22], YELLOW, { shade: 0.12 }).rod(0.022, 0.42, [0, 0.96, 0.08], DARK, { turn: [-0.5, 0, 0] }); // Spritzwand, Lenkrad
  m.add(new THREE.TorusGeometry(0.145, 0.02, 5, 14), RUBBER, { at: [0, 1.13, -0.02], turn: [Math.PI / 2 - 0.5, 0, 0] });
  for (const s of [-1, 1]) {
    m.box([0.055, 1.5, 0.055], [s * 0.42, 1.27, 0.2], DARK, { turn: [-0.05, 0, 0] }).box([0.055, 1.26, 0.055], [s * 0.42, 1.42, -1.06], DARK, { turn: [0.06, 0, 0] });
    m.box([0.06, 0.05, 1.34], [s * 0.42, 2.03, -0.42], DARK);
    m.rod(0.065, 0.07, [s * 0.42, 1.72, 0.27], 0xfff2c4, { sides: 8, turn: [Math.PI / 2, 0, 0] });
    m.box([0.075, 1.86, 0.1], [s * 0.34, 1.05, 0.38], STEEL); // Hubgerüst
  }
  for (let i = 0; i < 4; i++) m.box([0.84, 0.03, 0.04], [0, 2.03, -1.06 + i * 0.425], DARK); // wenige Streben, damit man durchschauen kann
  m.box([0.74, 0.07, 0.09], [0, 1.97, 0.38], STEEL).box([0.74, 0.07, 0.09], [0, 0.2, 0.38], STEEL);
  return m.rod(0.055, 0.1, [0.3, 2.1, -0.98], 0xff8a2e, { sides: 8 }).build();
}

/** Der bewegliche Teil: Gabel mit Träger. Ursprung in Höhe der Zinken. */
export function forkliftFork() {
  const m = new Model();
  for (const s of [-1, 1]) {
    m.box([0.05, 1.3, 0.06], [s * 0.27, 0.72, 0.4], 0x9aa0aa).box([0.11, 0.55, 0.045], [s * 0.25, 0.26, 0.565], RUBBER);
    m.box([0.11, 0.04, 0.98], [s * 0.25, 0, 1.06], RUBBER).box([0.09, 0.022, 0.06], [s * 0.25, -0.006, 1.57], RUBBER);
  }
  for (const y of [0.12, 0.45]) m.box([0.78, 0.09, 0.05], [0, y, 0.51], DARK);
  for (const x of [-0.36, -0.12, 0.12, 0.36]) m.box([0.022, 0.34, 0.022], [x, 0.66, 0.52], DARK);
  return m.box([0.76, 0.03, 0.03], [0, 0.84, 0.52], DARK).build();
}

/** Palette, 1 x 1 m, von allen vier Seiten zu greifen. */
export function pallet() {
  const m = new Model();
  for (const x of [-0.42, 0, 0.42]) {
    for (const z of [-0.42, 0, 0.42]) m.box([0.13, 0.085, 0.13], [x, 0.064, z], PLANK);
    m.box([0.13, 0.02, 0.98], [x, 0.012, 0], PLANK);
  }
  for (let i = 0; i < 6; i++) m.box([1, 0.024, 0.145], [0, 0.122, -0.4275 + i * 0.171], i % 2 ? WOOD : 0xe2bf8c);
  return m.build();
}
export const DECK = 0.135; // Oberkante der Palette
export const CRATE = 0.35; // Höhe einer Kiste

/** Holzkiste mit neun Flaschen, Ursprung unten in der Mitte. */
export function crate() {
  const m = new Model().box([0.44, 0.2, 0.44], [0, 0.11, 0], 0x9c6f42);
  for (const y of [0.05, 0.135, 0.22]) for (const s of [-1, 1]) m.box([0.47, 0.066, 0.02], [0, y, s * 0.225], y > 0.2 ? 0xe2b878 : WOOD).box([0.02, 0.066, 0.47], [s * 0.225, y, 0], y > 0.2 ? 0xe2b878 : WOOD);
  for (let i = 0; i < 9; i++) {
    const x = ((i % 3) - 1) * 0.135, z = (Math.floor(i / 3) - 1) * 0.135, kind = (i * 7) % 4;
    m.rod(0.048, 0.06, [x, 0.23, z], GLASS[kind], { top: 0.018, sides: 6 }).rod(0.02, 0.08, [x, 0.295, z], FOIL[kind], { sides: 5 });
  }
  return m.build();
}

/** Was von einer Kiste übrig bleibt: Bretter, Scherben und eine Flasche, die überlebt hat. */
export function wreck() {
  const m = new Model(), random = randomizer(77);
  for (let i = 0; i < 7; i++) m.box([0.44, 0.02, 0.066], [(random() - 0.5) * 0.5, 0.02 + i * 0.006, (random() - 0.5) * 0.5], i % 2 ? WOOD : 0xe2b878, { turn: [0.05, random() * 3, 0.06] });
  for (let i = 0; i < 16; i++) {
    const a = random() * 6.28, r = 0.15 + random() * 0.4;
    m.add(new THREE.TetrahedronGeometry(0.03 + random() * 0.025), GLASS[i % 4], { at: [Math.cos(a) * r, 0.025, Math.sin(a) * r], turn: [random() * 3, random() * 3, 0] });
  }
  return m.rod(0.045, 0.2, [0.1, 0.09, 0.05], GLASS[0], { sides: 7, turn: [0, 0.6, Math.PI / 2] }).rod(0.02, 0.1, [0.225, 0.09, -0.035], FOIL[0], { sides: 6, turn: [0, 0.6, Math.PI / 2] }).build();
}

/** Anhänger, Länge entlang x, Ladefläche in Höhe bed. slots sind die Mitten der Stellplätze. */
export function trailer(length, width, bed, slots) {
  const m = new Model().box([length, 0.09, width], [0, bed - 0.045, 0], 0xb98a5a).box([length + 0.04, 0.1, 0.05], [0, bed - 0.08, width / 2], 0x4f7f8f).box([length + 0.04, 0.1, 0.05], [0, bed - 0.08, -width / 2], 0x4f7f8f);
  for (let x = -length / 2 + 0.2; x < length / 2; x += 0.2) m.box([0.012, 0.004, width - 0.06], [x, bed + 0.001, 0], 0x94683f);
  for (const s of [-1, 1]) m.box([length * 0.9, 0.12, 0.09], [0, bed - 0.16, s * 0.35], DARK);
  for (const x of [-0.45, 0.45]) {
    m.box([0.08, 0.08, width - 0.2], [x, 0.3, 0], DARK);
    for (const s of [-1, 1]) m.rod(0.29, 0.18, [x, 0.29, s * (width / 2 - 0.14)], RUBBER, { sides: 12, turn: [Math.PI / 2, 0, 0] }).rod(0.15, 0.2, [x, 0.29, s * (width / 2 - 0.14)], 0xe8dfd0, { sides: 8, turn: [Math.PI / 2, 0, 0] });
  }
  for (let i = 0; i < 3; i++) m.box([0.04, 0.15, width], [-length / 2 + 0.02, bed + 0.12 + i * 0.19, 0], 0x4f7f8f); // Stirnwand
  for (const s of [-1, 1]) {
    m.box([0.05, 0.62, 0.05], [-length / 2 + 0.03, bed + 0.3, s * (width / 2 - 0.03)], DARK).box([0.02, 0.09, 0.16], [-length / 2 - 0.03, bed - 0.1, s * (width / 2 - 0.12)], 0xd9463e);
    m.box([1.15, 0.07, 0.07], [length / 2 + 0.42, bed - 0.22, s * 0.17], DARK, { turn: [0, s * 0.27, 0] }); // Deichsel
  }
  m.rod(0.045, bed - 0.2, [length / 2 + 0.72, (bed - 0.2) / 2, 0], STEEL).rod(0.09, 0.05, [length / 2 + 0.72, 0.03, 0], STEEL, { sides: 8 }).box([0.24, 0.08, 0.1], [length / 2 + 0.98, bed - 0.21, 0], STEEL);
  for (const x of slots) for (const a of [-1, 1]) for (const b of [-1, 1]) { // Ecken der Stellplätze
    m.box([0.2, 0.006, 0.04], [x + a * 0.44, bed + 0.003, b * 0.52], 0xfff6e4).box([0.04, 0.006, 0.2], [x + a * 0.54, bed + 0.003, b * 0.44], 0xfff6e4);
  }
  return m.build();
}

/** Leuchtender Rahmen für den Stellplatz, über dem die Palette gerade schwebt. */
export function slotFrame() {
  const m = new Model();
  for (const s of [-1, 1]) m.box([1.16, 0.02, 0.07], [0, 0, s * 0.545], 0xffffff).box([0.07, 0.02, 1.16], [s * 0.545, 0, 0], 0xffffff);
  return m.build();
}

/** Gestrichelte Hilfslinien am Boden vor den Zinken. */
export function forkLines() {
  const m = new Model();
  for (const s of [-1, 1]) for (let i = 0; i < 5; i++) m.add(new THREE.PlaneGeometry(0.07, 0.2).rotateX(-Math.PI / 2), 0xffffff, { at: [s * 0.25, 0.02, 1.78 + i * 0.32] });
  return m.build();
}

export const cone = () => new Model().box([0.36, 0.04, 0.36], [0, 0.02, 0], 0xe2673c).rod(0.13, 0.5, [0, 0.28, 0], 0xe2673c, { top: 0.03, sides: 10 })
  .rod(0.103, 0.1, [0, 0.24, 0], 0xfffaf0, { top: 0.083, sides: 10 }).rod(0.071, 0.08, [0, 0.4, 0], 0xfffaf0, { top: 0.055, sides: 10 }).build();

/** Pfeil nach unten, Ursprung an der Spitze. */
export const arrow = () => new Model().rod(0.02, 0.3, [0, 0.15, 0], 0xffd23e, { top: 0.24, sides: 4 }).rod(0.09, 0.26, [0, 0.42, 0], 0xffd23e, { sides: 4 }).build();
