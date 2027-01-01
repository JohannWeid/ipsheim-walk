// Leute im Ort: Man kann sie ansprechen, sie erzählen von einem Minispiel, zeigen hin und markieren es auf der Karte.
// Alle sind frei erfunden. Aus der Ferne ist jede Figur ein einziges Netz, erst in der Nähe bekommt sie Gelenke.
import * as THREE from "three";
import { GUESTS, pumpkin, strawHat } from "./costumes.js";
import { addPerson } from "./people.js";
import { Model } from "./props.js";
import { pin } from "./stage.js";

const RANGE = 110, NEAR = 10, LIVELY = 25; // Sichtweite und ab wo sie Gelenke haben, LIVELY gilt für alle, die in Bewegung sind
const TALK = 2.3, LEAVE = 4.5; // so nah spricht man sie an, so weit weg ist das Gespräch vorbei
const SIGHT = 1.2; // und so weit neben der Bildmitte dürfen sie dabei stehen, in Bogenmaß
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const lump = (m, size, at, hex, detail = 1, options = {}) => m.add(new THREE.IcosahedronGeometry(1, detail).scale(...size), hex, { at, ...options });
const both = (draw) => [-1, 1].forEach(draw);

// Was sie auf dem Kopf und am Körper tragen, Maße wie in people.js
const glasses = (m) => {
  both((s) => m.add(new THREE.TorusGeometry(0.025, 0.004, 5, 12), 0x5a3f2e, { at: [s * 0.039, 0.157, 0.112] }));
  m.box([0.03, 0.005, 0.005], [0, 0.16, 0.115], 0x5a3f2e);
};
const cap = (hex, peak = hex) => (m) => {
  lump(m, [0.143, 0.1, 0.146], [0, 0.245, -0.014], hex, 2);
  m.box([0.17, 0.016, 0.13], [0, 0.232, 0.165], peak, { turn: [0.2, 0, 0] });
};
const feltHat = (m) => m.add(new THREE.CylinderGeometry(0.17, 0.18, 0.016, 14).scale(0.92, 1, 1.05), 0x4f6b3c, { at: [0, 0.248, -0.005], turn: [-0.06, 0, 0] })
  .rod(0.112, 0.11, [0, 0.305, -0.012], 0x587845, { top: 0.085, sides: 12 }).rod(0.115, 0.026, [0, 0.266, -0.01], 0x6b4a34, { sides: 12 })
  .add(new THREE.ConeGeometry(0.016, 0.15, 4).scale(1, 1, 0.4), 0xfffaf0, { at: [0.112, 0.34, -0.03], turn: [-0.35, 0, -0.25] });
const beard = (hex) => (m) => {
  lump(m, [0.083, 0.05, 0.062], [0, 0.03, 0.045], hex);
  both((s) => lump(m, [0.03, 0.012, 0.014], [s * 0.026, 0.103, 0.112], hex, 1, { turn: [0, 0, s * -0.25] }));
};
/** flare kippt die Schürze unten nach vorn, damit sie über einem Rock liegt. */
const apron = (hex, flare = 0.06) => (m) => {
  m.box([0.3, 0.36, 0.014], [0, 0.22, 0.155], hex).box([0.36, 0.42, 0.014], [0, -0.16, 0.16 + flare * 0.21], hex, { turn: [-flare, 0, 0] });
  m.box([0.45, 0.035, 0.32], [0, 0.05, 0], hex);
  both((s) => m.box([0.03, 0.2, 0.012], [s * 0.1, 0.48, 0.13], hex, { turn: [-0.35, 0, s * 0.15] }));
};
const skirt = (hex) => (m) => m.add(new THREE.CylinderGeometry(0.2, 0.31, 0.66, 12).scale(1, 1, 0.76), hex, { at: [0, -0.3, 0], shade: 0.2 });
const satchel = (m) => m.box([0.045, 0.62, 0.012], [0, 0.29, 0.158], 0x3d4a6c, { turn: [0, 0, 0.62] }).box([0.12, 0.24, 0.27], [0.27, 0.0, 0.02], 0x3d4a6c).box([0.13, 0.1, 0.28], [0.27, 0.08, 0.02], 0x4d5d86)
  .box([0.02, 0.14, 0.2], [0.27, 0.16, 0.02], 0xfffaf0);
const helmet = (m) => lump(m, [0.14, 0.105, 0.15], [0, 0.24, -0.01], 0xf2c53d, 2).box([0.2, 0.014, 0.08], [0, 0.222, 0.145], 0xf2c53d, { turn: [0.12, 0, 0] }).box([0.03, 0.03, 0.24], [0, 0.335, -0.01], 0xe0ae2c);
const headband = (hex) => (m) => m.rod(0.139, 0.034, [0, 0.222, -0.008], hex, { sides: 16, turn: [-0.12, 0, 0] });
/** Warnweste mit hellen Streifen. */
const vest = (m) => {
  for (const y of [0.1, 0.26]) m.add(new THREE.CylinderGeometry(0.223, 0.221, 0.045, 8).rotateY(Math.PI / 8).scale(1, 1, 0.7), 0xf4f0d8, { at: [0, y, 0] });
  both((s) => m.box([0.045, 0.22, 0.014], [s * 0.11, 0.4, 0.145], 0xf4f0d8, { turn: [-0.05, 0, 0] }));
};
const backpack = (m) => {
  m.box([0.32, 0.46, 0.2], [0, 0.3, -0.25], 0xd8643c, { shade: 0.15 }).box([0.34, 0.12, 0.22], [0, 0.55, -0.25], 0xb84c2c).box([0.22, 0.2, 0.07], [0, 0.2, -0.37], 0xb84c2c).rod(0.07, 0.4, [0, 0.68, -0.25], 0x4f8f86, { sides: 9, turn: [0, 0, Math.PI / 2] });
  both((s) => m.box([0.045, 0.4, 0.014], [s * 0.13, 0.34, 0.152], 0xb84c2c));
};
const dress = (...parts) => (m) => parts.forEach((part) => part(m));

// Was neben ihnen steht, Ursprung am Boden
const basket = () => {
  const m = new Model().rod(0.17, 0.2, [0, 0.1, 0], 0xb98a4e, { top: 0.22, sides: 12, shade: 0.3 }).add(new THREE.TorusGeometry(0.2, 0.014, 5, 12, Math.PI), 0x9a6f3a, { at: [0, 0.2, 0] });
  for (const [x, z, hex] of [[-0.09, 0.05, 0xd8473c], [0.08, 0.08, 0xe0683a], [0.02, -0.09, 0xd8473c], [-0.1, -0.08, 0x9bb75c], [0.11, -0.05, 0x9bb75c], [0, 0.02, 0xd8473c]]) m.ball(0.058, [x, 0.215, z], hex, { detail: 1 });
  return m;
};
const bottles = (box, glass, top) => () => {
  const m = new Model().box([0.4, 0.03, 0.3], [0, 0.015, 0], box);
  for (const s of [-1, 1]) m.box([0.02, 0.24, 0.3], [s * 0.19, 0.13, 0], box).box([0.4, 0.24, 0.02], [0, 0.13, s * 0.14], box);
  for (let i = 0; i < 12; i++) {
    const x = ((i % 4) - 1.5) * 0.09, z = (Math.floor(i / 4) - 1) * 0.085;
    m.rod(0.034, 0.2, [x, 0.13, z], glass, { sides: 7 }).rod(0.03, 0.07, [x, 0.265, z], glass, { top: 0.013, sides: 7 }).rod(0.015, 0.03, [x, 0.31, z], top, { sides: 6 });
  }
  return m;
};
const mailCart = () => {
  const m = new Model().box([0.46, 0.5, 0.62], [0, 0.5, 0], 0xf2c53d).box([0.49, 0.05, 0.65], [0, 0.76, 0], 0x3d4a6c).box([0.24, 0.13, 0.012], [0, 0.55, 0.315], 0xfffaf0).box([0.03, 0.5, 0.03], [0.2, 0.85, -0.36], 0x3d3a44, { turn: [-0.3, 0, 0] });
  m.box([0.03, 0.5, 0.03], [-0.2, 0.85, -0.36], 0x3d3a44, { turn: [-0.3, 0, 0] }).box([0.44, 0.035, 0.035], [0, 1.08, -0.43], 0x3d3a44).box([0.3, 0.16, 0.24], [0.02, 0.86, 0.1], 0xc99a62).box([0.05, 0.164, 0.244], [0.02, 0.86, 0.1], 0xe8d3a8);
  for (const s of [-1, 1]) m.rod(0.15, 0.05, [s * 0.25, 0.15, -0.2], 0x3d3a44, { sides: 12, turn: [0, 0, Math.PI / 2] }).rod(0.07, 0.06, [s * 0.25, 0.15, -0.2], 0xd8d4d0, { sides: 8, turn: [0, 0, Math.PI / 2] });
  return m.rod(0.1, 0.05, [0, 0.1, 0.24], 0x3d3a44, { sides: 12, turn: [0, 0, Math.PI / 2] });
};
const football = () => {
  const m = new Model().ball(0.11, [0, 0.11, 0], 0xfffaf0, { detail: 2 });
  for (const [x, y, z] of [[0, 1, 0], [0, 0.3, 0.95], [0.9, 0.3, 0.3], [-0.9, 0.3, 0.3], [0.55, 0.3, -0.78], [-0.55, 0.3, -0.78]]) lump(m, [0.034, 0.034, 0.034], [x * 0.083, 0.11 + y * 0.083, z * 0.083], 0x35303c);
  return m;
};
/** Laufrad. */
const bike = () => {
  const m = new Model();
  for (const z of [-0.27, 0.27]) m.add(new THREE.TorusGeometry(0.13, 0.022, 6, 14).rotateY(Math.PI / 2), 0x3d3a44, { at: [0, 0.152, z] }).rod(0.03, 0.05, [0, 0.152, z], 0xd8d4d0, { turn: [0, 0, Math.PI / 2] });
  return m.box([0.035, 0.035, 0.5], [0, 0.27, 0], 0x3fa0d8, { turn: [0.25, 0, 0] }).rod(0.016, 0.3, [0, 0.29, 0.25], 0x3fa0d8, { turn: [-0.18, 0, 0] }).box([0.34, 0.025, 0.025], [0, 0.44, 0.225], 0x3d3a44)
    .rod(0.016, 0.24, [0, 0.27, -0.2], 0x3fa0d8, { turn: [-0.5, 0, 0] }).box([0.1, 0.04, 0.17], [0, 0.38, -0.14], 0xd8473c);
};
const handbag = () => new Model().box([0.3, 0.2, 0.13], [0, 0.1, 0], 0x8a3a3a, { shade: 0.2 }).box([0.31, 0.05, 0.14], [0, 0.19, 0], 0x6f2c2c).box([0.04, 0.03, 0.15], [0, 0.165, 0], 0xf2c53d)
  .add(new THREE.TorusGeometry(0.085, 0.012, 5, 10, Math.PI), 0x6f2c2c, { at: [0, 0.21, 0] });
const cane = () => new Model().rod(0.014, 0.74, [0, 0.37, 0], 0x6b4a34).add(new THREE.TorusGeometry(0.05, 0.015, 6, 10, Math.PI), 0x6b4a34, { at: [0, 0.74, -0.05], turn: [0, Math.PI / 2, 0] });
const toolbox = () => {
  const m = new Model().box([0.5, 0.2, 0.24], [0, 0.1, 0], 0xd8473c, { shade: 0.15 }).box([0.5, 0.03, 0.24], [0, 0.215, 0], 0xb0362c).rod(0.014, 0.34, [0, 0.33, 0], 0x3d3a44, { turn: [0, 0, Math.PI / 2] });
  both((s) => m.rod(0.012, 0.11, [s * 0.16, 0.28, 0], 0x3d3a44).box([0.05, 0.05, 0.012], [s * 0.14, 0.17, 0.124], 0xd8d4d0));
  return m.box([0.05, 0.02, 0.36], [0.42, 0.01, 0.05], 0xb8b4b0, { turn: [0, 0.5, 0] }).rod(0.045, 0.02, [0.5, 0.01, 0.2], 0xb8b4b0, { sides: 6 });
};
/** Becherpyramide, einer liegt daneben. */
const cups = () => {
  const m = new Model(), cup = (x, y, z, turn = [0, 0, 0]) => m.rod(0.046, 0.12, [x, y, z], 0xdb4438, { top: 0.034, sides: 10, turn });
  for (let r = 0; r < 3; r++) for (let i = 0; i < 3 - r; i++) cup((i - (2 - r) / 2) * 0.1, 0.06 + r * 0.12, 0);
  return cup(0.24, 0.045, 0.12, [Math.PI / 2, 0.6, 0]);
};
const wateringCan = () => new Model().rod(0.13, 0.24, [0, 0.12, 0], 0x4f9a68, { top: 0.12, sides: 12, shade: 0.15 }).rod(0.022, 0.36, [0, 0.2, 0.22], 0x4f9a68, { top: 0.016, turn: [0.85, 0, 0] }).rod(0.03, 0.03, [0, 0.325, 0.36], 0x3f7f54, { top: 0.05, sides: 9, turn: [0.85, 0, 0] })
  .add(new THREE.TorusGeometry(0.1, 0.014, 5, 12, Math.PI), 0x3f7f54, { at: [0, 0.24, 0], turn: [0, Math.PI / 2, 0] });
/** Gekippte Weinkiste mit Scherben. */
const wreck = () => {
  const m = new Model(), wood = 0xb98a4e, glass = 0x3f6b3c;
  m.box([0.44, 0.03, 0.32], [0, 0.17, -0.12], wood, { turn: [1.35, 0, 0.05] });
  for (const s of [-1, 1]) m.box([0.02, 0.3, 0.24], [s * 0.21, 0.16, 0], wood, { turn: [0, 0, s * -0.1] });
  m.box([0.44, 0.02, 0.24], [0, 0.012, 0], wood).box([0.4, 0.02, 0.1], [0.05, 0.012, 0.3], wood, { turn: [0, 0.4, 0] });
  for (const [x, z, turn] of [[-0.1, 0.06, 0.3], [0.08, 0.02, -0.2], [0.26, 0.26, 1.1]]) m.rod(0.034, 0.2, [x, 0.055, z], glass, { sides: 7, turn: [Math.PI / 2, 0, turn] }).rod(0.014, 0.1, [x + Math.sin(-turn) * 0.14, 0.055, z + Math.cos(turn) * 0.14], glass, { sides: 6, turn: [Math.PI / 2, 0, turn] });
  for (let i = 0; i < 9; i++) m.add(new THREE.TetrahedronGeometry(0.026), glass, { at: [Math.sin(i * 2.4) * (0.1 + i * 0.03), 0.014, 0.26 + Math.cos(i * 2.4) * (0.05 + i * 0.018)], turn: [i, i * 2, 0] });
  return m.add(new THREE.CircleGeometry(0.2, 12).rotateX(-Math.PI / 2).scale(1.3, 1, 0.8), 0x8a2f45, { at: [-0.06, 0.006, 0.28] });
};
const lantern = () => {
  const m = new Model();
  pumpkin(m);
  return m;
};

const GREY = { hair: [0xd8d2cc, 0xe6e0da, 0xc6bfb8], sides: 0xb8b0a8 }, BROWN = { hair: [0x6b4c36, 0x7a5840, 0x5a3f2e], sides: 0x4f3728 };
const FOLDED = { rx: -0.45, ry: 0.5, re: -1.15, lx: -0.45, lz: -0.05, le: -1.1 }; // Hände vor dem Bauch
const SEATED = { rt: -1.4, rk: 1.4, lt: -1.4, lk: 1.4, tilt: -0.1 }; // die Füße stehen dann 0,4 m vor der Hüfte
/** Joggen auf der Stelle, t ist die Zeit in Sekunden. */
const jog = (t) => {
  const s = Math.sin(t * 9), up = Math.max(0, s), down = Math.max(0, -s);
  return { rt: -0.75 * up, rk: 1.35 * up, lt: -0.75 * down, lk: 1.35 * down, rx: 0.55 * s, lx: -0.55 * s, re: -1.5, le: -1.5, rz: -0.1, lz: 0.1, bend: 0.06, lift: 0.05 * Math.abs(s) };
};
/** Steht nicht mehr ganz gerade. */
const tipsy = (t) => ({ lean: 0.16 * Math.sin(t * 1.1), bend: 0.07 + 0.08 * Math.sin(t * 0.73), roll: 0.05 * Math.sin(t * 1.1 + 2.6), rz: -0.3 - 0.12 * Math.sin(t * 1.3), lz: 0.34 - 0.12 * Math.sin(t * 1.1), re: -0.5, le: -0.35 });

/** Tipps für die Marktfrau, die alle Spiele kennt. Die Namen sind die der Orte auf der Karte. */
const TIPS = [
  ["Bierpong", "Vor der Kaubenheimer Straße 11 steht einer mit lauter Bechern und sucht jemand fürs Bierpong."],
  ["Gabelstapler", "Beim Weingut Hofmann müssen vier Paletten auf den Anhänger. Kannst du Gabelstapler fahren?"],
  ["Geisterstunde", "In der Festhalle ist Halloween-Party, und hinter der Bar fehlt noch jemand."],
  ["Fritz", "In der Waldstraße 30 wohnt der Fritz, ein Weimaraner. Streichel ihn ruhig. Aber dann lauf!"],
  ["Schaukelspringen", "Auf dem Spielplatz neben der Festhalle springen sie von der Schaukel um die Wette."],
  ["Bärlebolzen", "Auf dem Trainingsplatz am Kuhwasen steht Bärle im Tor. Schießen darf jeder."],
];

/**
 * x, z: Platz in Spielkoordinaten (vom Startpunkt in config.json abhängig), to: Punkt, zu dem sie schauen, hello: Begrüßung beim ersten
 * Mal, tips: [Spiel, Text], je Gespräch einer, ohne Spiel ist es ein allgemeiner Hinweis. thing steht bei [rechts, vor] ihnen, idle ist die
 * Haltung, wenn nichts los ist, oder eine Funktion der Zeit.
 */
const FOUNTAIN = { x: 8.75, z: -4.7, yaw: -Math.PI / 2 }; // Bank mit Blick zum Brunnen, SEAT in tools/market.py
/** Platz auf einer Bank, side Meter neben der Mitte. x, z sind die Füße. */
const onBench = ({ x, z, yaw }, side) => ({ x: x + Math.cos(yaw) * side + Math.sin(yaw) * 0.43, z: z - Math.sin(yaw) * side + Math.cos(yaw) * 0.43, yaw, sits: true });
const LOCALS = [
  { // Marktfrau, gleich beim Start
    x: -7.5, z: 1, to: [0, 0], size: 0.94, look: { skin: 0xf2c4a2, ...GREY, style: "bun", jersey: 0x8a5a9a, trim: 0xfff3e2, legs: 0x6b5a5a, shoe: 0x4a3f3a, gear: glasses, wear: dress(skirt(0x4d5a78), apron(0xfbf1e4, 0.22)) },
    idle: FOLDED, thing: basket, at: [-0.62, 0.15], hello: "Grüß Gott! Neu in Ipsheim? Da ist mehr los, als man denkt.", tips: TIPS,
  },
  { // mit Bierkasten an der Hauptstraße
    x: 14.5, z: -92.5, to: [24, -90], look: { skin: 0xeab694, ...BROWN, style: "mop", jersey: 0x4f8f86, trim: 0xfff3e2, legs: 0x46597c, shoe: 0xf4eee2, gear: beard(0x5a3f2e) },
    idle: { rx: -0.2, re: -0.5 }, thing: bottles(0xd8473c, 0x7a4a24, 0xf2c53d), at: [0.55, 0.2], hello: "Servus! Den Kasten schlepp ich gleich zum Bierpong.",
    tips: [["Bierpong", "Vor der Kaubenheimer Straße 11 wird gespielt. Aber Obacht: Wer trinken muss, dem wird schwindelig!"]],
  },
  { // Winzer an der Oberndorfer Straße
    x: -164, z: -3, to: [-158, -12], look: { skin: 0xe8b08a, ...GREY, style: "mop", jersey: 0xc9b083, trim: 0x8f6b42, legs: 0x5a4a3c, shoe: 0x4a3f3a, gear: dress(feltHat, beard(0xd8d2cc)), wear: apron(0x3f6fb0) },
    idle: FOLDED, thing: bottles(0xb98a4e, 0x3f6b3c, 0x9a2f3c), at: [-0.6, 0.1], hello: "Grüß dich! Mir tut das Kreuz weh vom Kistenschleppen.",
    tips: [["Gabelstapler", "Beim Weingut Hofmann warten vier Paletten auf den Anhänger. Setz dich auf den Stapler, aber fahr sachte!"]],
  },
  { // Postbotin am Markgrafenplatz
    x: 69.5, z: 67, to: [74, 58], size: 0.97, look: { skin: 0xc68a62, hair: [0x2e2320, 0x3b2d28, 0x251c1a], sides: 0x2a201d, style: "bun", jersey: 0xf2c53d, trim: 0x3d4a6c, legs: 0x3d4a6c, shoe: 0x35303c, gear: cap(0x3d4a6c, 0xf2c53d), wear: satchel },
    idle: { rx: -0.3, re: -1.3 }, thing: mailCart, at: [-0.85, 0.1], hello: "Halt, ich hab noch ein Päckchen! Ach nein, doch nicht für dich.",
    tips: [["Fritz", "Nur in die Waldstraße 30 trau ich mich nimmer. Der Fritz, ein Weimaraner, rennt mir jedes Mal hinterher. Bist du schneller?"]],
  },
  { // Hexe, gerade am Bahnhof angekommen
    x: 248.5, z: 43, to: [252, 50], size: 0.95, look: { ...GUESTS[0], wear: skirt(0x3a3448) },
    idle: { rx: -1.15, rz: -0.25, re: -0.7, lx: -1.15, lz: 0.25, le: -0.7 }, thing: lantern, at: [0.55, 0.25], hello: "Hihihi! Hab ich dich erschreckt? Ich bin auf dem Weg zur Halloween-Party.",
    tips: [["Geisterstunde", "In der Festhalle legt DJ Rippchen auf, aber hinter der Bar fehlt noch jemand zum Zapfen. Nimm den Haupteingang!"]],
  },
  { // Bub mit Ball auf dem Weg zum Sportplatz
    x: 229.5, z: -207.5, to: [236, -203], size: 0.78, look: { skin: 0xf0bd98, hair: [0xc4703a, 0xd4824a, 0xb0602e], sides: 0xa05626, style: "spikes", jersey: 0x3f6fb0, trim: 0xfff3e2, shorts: 0xfbf1e4, socks: 0x3f6fb0, shoe: 0xe2673c },
    idle: { rt: -0.5, rk: 0.35 }, thing: football, at: [-0.1, 0.42], hello: "Hey, kannst du schießen? Ich üb schon den ganzen Tag.",
    tips: [["Bärlebolzen", "Auf dem Trainingsplatz steht Bärle im Tor, ein echter Bär! Du kriegst fünf Schüsse. Auf den Hintern gibt's am meisten Punkte."]],
  },
  { // Vater mit Laufrad am Weg zum Spielplatz
    x: 343.6, z: -86, to: [338, -82], look: { skin: 0xf2bd9a, ...BROWN, style: "curls", jersey: 0xe2743a, trim: 0x5a4a3c, legs: 0x4a5a6c, shoe: 0xfbf1e4, gear: dress(glasses, beard(0x6b4c36)) },
    idle: { lx: -0.35, le: -0.5 }, thing: bike, at: [0.55, 0.15], hello: "Pst, ich mach nur kurz Pause. Meine Kleine hat so viel Energie!",
    tips: [["Schaukelspringen", "Sie ist auf dem Spielplatz und springt von der Schaukel weiter als ich. Wetten, du schaffst sie auch nicht?"]],
  },
  { // älteres Paar auf der Bank am Brunnen
    ...onBench(FOUNTAIN, -0.43), look: { skin: 0xecb896, ...GREY, style: "mop", jersey: 0x6f7f5a, trim: 0x8f9c78, legs: 0x5d5348, shoe: 0x3d3430, gear: dress(cap(0x8a7560), beard(0xe6e0da)) },
    idle: { ...SEATED, rx: -0.75, ry: 0.45, re: -0.55, lx: -0.75, lz: -0.1, le: -0.55 }, thing: cane, at: [0, 0.2], hello: "Setz dich her! Ach, ihr habt's ja immer so eilig.",
    tips: [["Schaukelspringen", "Früher bin ich am weitesten von der Schaukel gesprungen. Auf dem Spielplatz am Kuhwasen kannst du's selber probieren."],
      [null, "Die Autos hier sperrt keiner ab. Stell dich an die Tür und steig ein!"]],
  },
  {
    ...onBench(FOUNTAIN, 0.43), size: 0.93, look: { skin: 0xf4cbae, ...GREY, style: "bun", jersey: 0xc4627a, trim: 0xfff3e2, legs: 0x5a5470, shoe: 0x4a3f3a, gear: glasses },
    idle: { ...SEATED, ...FOLDED }, thing: handbag, at: [0.5, -0.1], hello: "Grüß dich! Glaub nicht alles, was mein Mann erzählt.",
    tips: [["Geisterstunde", "In der Festhalle ist Halloween-Party, und mein Mann will unbedingt hin. In dem Alter! Hinter der Bar suchen sie noch jemand."],
      ["Fritz", "Hast du den Fritz in der Waldstraße 30 schon gestreichelt? So ein lieber Hund! Nur davonlaufen muss man danach."]],
  },
  { // Wanderin am Kirchplatz
    x: -135, z: -8.5, to: [-124, -5], size: 0.96, look: { skin: 0xf0bd98, hair: [0xb5622e, 0xc4703a, 0xa45526], sides: 0x9a4e22, style: "tails", jersey: 0x4f8fb0, trim: 0xfff3e2, legs: 0x7a6a50, shoe: 0x6b4a34, gear: cap(0xe8d3a8, 0xd8643c), wear: backpack },
    idle: { rx: -0.9, ry: 0.25, re: -1.2 }, hello: "Hallo! Ich such die Burg Hoheneck. Ich glaub, ich bin falsch abgebogen.",
    tips: [["Gabelstapler", "Im Hof vom Weingut Hofmann hab ich's klirren hören. Da darf jeder mal mit dem Gabelstapler fahren!"],
      [null, "Auf der großen Karte sind alle Minispiele eingezeichnet. Am Rechner drückst du M, am Handy tippst du die kleine Karte an."]],
  },
  { // Mechaniker neben einem geparkten Auto an der Hauptstraße
    x: -30.3, z: -238.8, to: [-25, -234], look: { skin: 0xd9a27c, hair: [0x3b2d28, 0x2e2320, 0x46362f], sides: 0x2a201d, style: "mop", jersey: 0x3d5f94, trim: 0x2f4a75, legs: 0x3d5f94, shoe: 0x35303c, gear: dress(cap(0xd8473c, 0x8f2f28), beard(0x2e2320)) },
    idle: { rx: -0.35, re: -0.9 }, thing: toolbox, at: [-0.6, 0.2], hello: "Servus! Der läuft wieder. Steig ruhig in jedes Auto ein, hier sperrt keiner ab.",
    tips: [["Bierpong", "Nach Feierabend spiel ich Bierpong in der Kaubenheimer Straße. Danach lass ich das Auto aber stehen!"]],
  },
  { // Studentin mit Schwips, kommt gerade vom Bierpong
    x: -61.5, z: -318.5, to: [-53, -312], size: 0.95, look: { skin: 0xf4c6a4, hair: [0xe0bb62, 0xecca74, 0xd2a950], sides: 0xc39c4c, style: "tails", jersey: 0xf2b63f, trim: 0x8a5a9a, legs: 0x46597c, shoe: 0xfbf1e4 },
    idle: tipsy, thing: cups, at: [0.5, 0.25], hello: "Hui, dreht sich bei dir auch alles?",
    tips: [["Bierpong", "Ich hab verloren und musste austrinken. Wer zuerst alle sechs Becher trifft, gewinnt. Mach du's besser!"]],
  },
  { // Gärtnerin in der Blumenstraße
    x: 312.5, z: 112, to: [305, 108], size: 0.94, look: { skin: 0xeab694, hair: [0x9a6a3e, 0xab7848, 0x87592f], sides: 0x7a5230, style: "mop", jersey: 0xe88aa0, trim: 0xfff3e2, legs: 0x5d6a80, shoe: 0x4f9a68, gear: strawHat, wear: apron(0x5f9450) },
    idle: FOLDED, thing: wateringCan, at: [0.55, 0.1], hello: "Vorsicht, frisch gegossen!",
    tips: [["Fritz", "Der Fritz ist mir schon wieder durchs Blumenbeet gerannt! Er wohnt in der Waldstraße 30. Lauf ihm davon und sammel die Bratwürste ein."]],
  },
  { // Joggerin in der Weinbergstraße
    x: 394, z: -26, to: [386, -20], size: 0.96, look: { skin: 0x9a6444, hair: [0x2e2320, 0x3b2d28, 0x251c1a], sides: 0x2a201d, style: "bun", jersey: 0xe2553f, trim: 0xfff3e2, shorts: 0x35354a, socks: 0xfbf1e4, shoe: 0xf2c53d, gear: headband(0xfbf1e4) },
    idle: jog, hello: "Kurze Pause? Nein, ich bleib in Bewegung!",
    tips: [["Bärlebolzen", "Am Trainingsplatz hab ich mich vielleicht erschreckt: Da steht ein Bär im Tor! Ein Volltreffer auf den Hintern gibt drei Punkte."],
      ["Schaukelspringen", "Zum Dehnen geh ich auf den Spielplatz. Drück kurz vor dem Boden nochmal, dann landest du sauber."]],
  },
  { // Lehrling vom Weingut, in der Oberndorfer Straße
    x: -190.5, z: 93.5, to: [-184, 84], size: 0.97, look: { skin: 0xf2bd9a, hair: [0x9a6a3e, 0xab7848, 0x87592f], sides: 0x7a5230, style: "curls", jersey: 0xf0842a, trim: 0xf4f0d8, legs: 0x46597c, shoe: 0x6b4a34, gear: helmet, wear: vest },
    idle: { rx: -0.2, lx: -0.2, tilt: 0.2 }, thing: wreck, at: [0.65, 0.25], hello: "Psst! Sag dem Chef nix von den Scherben.",
    tips: [["Gabelstapler", "Gabel beim Fahren unten lassen und sachte lenken! Jede kaputte Kiste kostet dich fünf Sekunden."]],
  },
  { // Vampir vor der Festhalle
    x: 295, z: -150.5, to: [300, -158], look: GUESTS[7], idle: { rx: -0.5, ry: 0.6, re: -1.3 }, thing: lantern, at: [-0.55, 0.2], hello: "Ich hab solchen Durst! Keine Angst, Vampirblut gibt's hier frisch vom Fass.",
    tips: [["Geisterstunde", "Drinnen steht keiner hinter der Bar! Zapf bis zum blauen Strich. Und wenn DJ Rippchen Durst hat, bedien ihn, sonst macht er die Musik aus."]],
  },
];
for (const who of LOCALS) who.yaw ??= Math.atan2(who.to[0] - who.x, who.to[1] - who.z);
const poseOf = ({ idle }, t) => (typeof idle === "function" ? idle(t) : idle);
/** Platz des Dings neben einer Figur. */
const beside = ({ x, z, yaw, at: [side, ahead] }) => [x - Math.cos(yaw) * side + Math.sin(yaw) * ahead, z + Math.sin(yaw) * side + Math.cos(yaw) * ahead];

/** Hindernisse [x, z, Radius] für Fußgänger und Autos. */
export const localSolids = () => LOCALS.flatMap((who) => [[who.x, who.z, 0.3], ...(who.thing ? [[...beside(who), 0.2]] : [])]);

/** places sind die Orte der Karte {name, x, z}, aim(place) markiert dort einen als Ziel. */
export function addLocals(scene, { camera, heightAt, places, aim }) {
  const bubble = document.getElementById("chat"), plain = new THREE.MeshLambertMaterial({ vertexColors: true }), mouth = new THREE.Vector3();
  const put = (geometry, x = 0, y = 0, z = 0, yaw = 0) => {
    const mesh = new THREE.Mesh(geometry, plain);
    mesh.position.set(x, y, z);
    mesh.rotation.y = yaw;
    mesh.castShadow = mesh.receiveShadow = true;
    scene.add(mesh);
    mesh.updateMatrixWorld();
    return mesh;
  };
  const crowd = LOCALS.map((who) => {
    const { x, z, yaw, size, look, thing } = who, person = addPerson(scene, { x, y: heightAt(x, z), z, yaw, size, lively: true }, look), moves = typeof who.idle === "function";
    // gleich in die Haltung bringen, 13 m entfernt schaut und winkt sie noch nicht
    person.pose = poseOf(who, 0.2);
    person.pace = 1e3;
    person.update(1, { x: x + 13, y: 0, z });
    const [ax, az] = thing ? beside(who) : [];
    return { ...who, person, moves, met: 0, far: put(person.bake()), extra: thing && put(thing().build(), ax, heightAt(ax, az), az, yaw + 0.3) }; // met: Gespräche bisher
  });
  let talking = null, lines = [], clock = 0, goal = null; // lines: was noch kommt, goal: der Ort, auf den gerade gezeigt wird

  function hush() {
    talking = goal = null;
    bubble.hidden = true;
  }
  /** Nächste Zeile. Beim Tipp zeigt die Figur hin und der Ort wird auf der Karte markiert. */
  function next() {
    const line = lines.shift();
    if (!line) return hush();
    const [name, text] = line;
    goal = places.find((p) => p.name === name) ?? null;
    if (goal) aim(goal);
    const far = goal && Math.hypot(goal.x - talking.x, goal.z - talking.z);
    bubble.textContent = !goal ? text : far < 75 ? `${text} Gleich da drüben!` : `${text} Da lang, rund ${Math.round(far / 50) * 50} Meter.`;
    bubble.hidden = false;
  }

  /** Haltung im Gespräch: zum Spieler gedreht, und wenn es um einen Ort geht, zeigt der passende Arm dorthin. Wer sitzt, dreht nur den Kopf. */
  function gesture({ x, z, yaw, sits, idle }) {
    const you = Math.atan2(camera.position.x - x, camera.position.z - z), away = goal ? wrap(Math.atan2(goal.x - x, goal.z - z) - you) : 0;
    // Der Körper dreht sich halb zum Ziel, den Rest übernimmt der Arm. Liegt es hinter ihr, zeigt sie über die Schulter nach oben
    const body = sits ? yaw : you + Math.max(-0.95, Math.min(0.95, away * 0.45)), rest = wrap(you + away - body), reach = Math.min(1.5, Math.abs(rest)), high = Math.max(0, Math.abs(sits ? rest : away) - 1.9) * 0.45;
    const pose = { ...(sits && idle), turn: wrap(body - yaw), yaw: Math.max(-1.1, Math.min(1.1, wrap(you - body))) };
    if (!goal) return { ...pose, rx: -0.5, re: -1.1 };
    const out = Math.asin(Math.sin(reach) * Math.cos(high)), up = Math.atan2(-Math.cos(reach) * Math.cos(high), -Math.sin(high)); // Arm, der um reach zur Seite und um high nach oben zeigt
    return rest < 0 ? { ...pose, rx: up, ry: 0, rz: -out, re: -0.08 } : { ...pose, lx: up, lz: out, le: -0.08 };
  }

  return {
    /** Wen der Spieler an dieser Stelle ansprechen kann. Stehen mehrere da, zählt die Blickrichtung. */
    near(x, z) {
      if (talking && Math.hypot(x - talking.x, z - talking.z) < LEAVE) return talking;
      let found = null, best = SIGHT;
      for (const who of crowd) {
        const dx = who.x - x, dz = who.z - z, off = Math.abs(wrap(Math.atan2(-dx, -dz) - camera.rotation.y));
        if (Math.hypot(dx, dz) < TALK && off < best) [found, best] = [who, off];
      }
      return found;
    },
    /** Beschriftung für den Aktionsknopf. */
    get prompt() { return !talking ? "Ansprechen" : lines.length ? "Weiter" : "Danke!"; },
    talk(who) {
      if (talking === who) return next();
      talking = who;
      lines = [who.tips[who.met % who.tips.length]];
      if (!who.met++) lines.unshift([null, who.hello]);
      next();
    },
    /** walking: Der Spieler ist zu Fuß unterwegs, also weder im Auto noch in einem Minispiel. */
    update(dt, walking) {
      const { x, z } = camera.position;
      clock += dt;
      if (talking && (!walking || Math.hypot(x - talking.x, z - talking.z) > LEAVE)) hush();
      for (const who of crowd) {
        const away = Math.hypot(x - who.x, z - who.z), close = away < (who.moves ? LIVELY : NEAR);
        if (who.extra) who.extra.visible = away < RANGE;
        who.far.visible = !close && away < RANGE;
        who.person.shown = close;
        if (close) {
          const busy = who === talking, pose = busy ? gesture(who) : { ...poseOf(who, clock), waves: true };
          who.person.pace = busy || !who.moves ? 9 : 25; // wer sich bewegt, muss der Haltung folgen können
          who.person.lift = pose.lift ?? 0;
          who.person.pose = pose;
        }
        who.person.update(dt, camera.position); // blendet sie auch aus
      }
      if (talking) pin(bubble, camera, talking.person.joints.head.localToWorld(mouth.set(0, 0.12, 0)), 0.06);
    },
  };
}
