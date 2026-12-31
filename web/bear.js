// Bärle: ein Braunbär mit der Figur eines Menschen. Er benutzt die Gelenke aus people.js, nur die Körperteile sind andere.
// Jedes Teil hat seinen Ursprung im Gelenk, an dem es hängt: Hals, Hüfte, Schulter, Ellbogen, Knie.
import * as THREE from "three";
import { Model } from "./props.js";

const INK = 0x33272a, CLAW = 0x4a3a36, WHITE = 0xfffaf0;

/** Verformte Kugel. */
const lump = (m, size, at, hex, detail = 1, options = {}) => m.add(new THREE.IcosahedronGeometry(1, detail).scale(...size), hex, { at, ...options });

function head({ fur, dark, pale }) {
  const m = new Model();
  lump(m, [0.115, 0.09, 0.1], [0, 0, -0.01], fur); // dicker Hals
  lump(m, [0.15, 0.138, 0.135], [0, 0.17, -0.005], fur, 2);
  for (const s of [-1, 1]) {
    lump(m, [0.075, 0.07, 0.07], [s * 0.088, 0.1, 0.03], fur, 1); // Backen
    lump(m, [0.056, 0.058, 0.03], [s * 0.112, 0.292, -0.02], fur, 1, { turn: [0, s * 0.25, s * -0.35] }); // runde Ohren
    lump(m, [0.034, 0.036, 0.018], [s * 0.114, 0.29, 0.003], pale, 1, { turn: [0, s * 0.25, s * -0.35] });
    lump(m, [0.03, 0.036, 0.016], [s * 0.055, 0.2, 0.118], WHITE, 2, { turn: [-0.2, s * 0.3, 0] });
    lump(m, [0.017, 0.022, 0.01], [s * 0.05, 0.197, 0.134], INK, 1);
    lump(m, [0.006, 0.007, 0.004], [s * 0.05 + 0.006, 0.206, 0.144], WHITE, 0);
    m.box([0.056, 0.016, 0.02], [s * 0.06, 0.253, 0.11], dark, { turn: [-0.3, s * 0.35, s * 0.14] });
  }
  // Schnauze mit großer Nase, darunter das lachende Maul
  lump(m, [0.056, 0.036, 0.056], [0, 0.036, 0.11], pale, 1);
  lump(m, [0.06, 0.04, 0.056], [0, 0.07, 0.127], 0x8c3a38, 2);
  lump(m, [0.034, 0.016, 0.034], [0, 0.052, 0.152], 0xe88a86, 1);
  lump(m, [0.08, 0.052, 0.085], [0, 0.116, 0.125], pale, 2);
  lump(m, [0.036, 0.026, 0.024], [0, 0.143, 0.198], INK, 1);
  lump(m, [0.01, 0.006, 0.006], [-0.01, 0.159, 0.214], 0x8d8288, 0);
  // Fellbüschel auf dem Kopf
  for (const [x, z, tilt] of [[-0.03, 0.02, 0.35], [0.005, 0.035, -0.05], [0.036, 0.015, -0.4], [0.004, -0.02, 0.1]]) m.add(new THREE.ConeGeometry(0.024, 0.075, 4), dark, { at: [x, 0.318, z], turn: [0.35, 0, tilt] });
  return m.build();
}

function chest({ fur, jersey, trim }) {
  const m = new Model(), tube = (top, bottom, height) => new THREE.CylinderGeometry(top, bottom, height, 10).rotateY(Math.PI / 10).scale(1, 1, 0.8);
  m.add(tube(0.22, 0.25, 0.44), jersey, { at: [0, 0.29, 0], shade: 0.08 }).add(tube(0.12, 0.22, 0.08), jersey, { at: [0, 0.55, 0] });
  m.add(tube(0.253, 0.25, 0.045), trim, { at: [0, 0.08, 0] }).add(tube(0.118, 0.126, 0.028), trim, { at: [0, 0.59, 0] });
  lump(m, [0.215, 0.15, 0.185], [0, 0.235, 0.05], jersey, 2); // Bauch, darunter schaut das Fell heraus
  lump(m, [0.226, 0.13, 0.18], [0, 0.03, 0.005], fur, 2);
  return m.box([0.05, 0.24, 0.02], [0, 0.35, -0.182], trim).box([0.055, 0.042, 0.02], [0.04, 0.445, -0.18], trim, { turn: [0, 0, -0.7] }).build(); // Rückennummer 1
}

function hips({ fur, shorts, trim }) {
  const m = lump(new Model(), [0.225, 0.15, 0.17], [0, -0.035, 0], shorts, 2);
  for (const s of [-1, 1]) lump(m, [0.128, 0.142, 0.15], [s * 0.088, -0.05, -0.062], shorts, 2);
  m.add(new THREE.CylinderGeometry(0.222, 0.228, 0.03, 12).scale(1, 1, 0.82), trim, { at: [0, 0.07, -0.012] });
  return lump(m, [0.052, 0.05, 0.055], [0, 0.03, -0.215], fur).build(); // Stummelschwanz
}

const thigh = ({ fur, shorts, trim }) => new Model().rod(0.128, 0.25, [0, -0.125, 0], shorts, { top: 0.118, sides: 8, shade: 0.1 })
  .rod(0.13, 0.028, [0, -0.24, 0], trim, { sides: 8 }).rod(0.086, 0.22, [0, -0.33, 0], fur, { top: 0.098, sides: 8 }).build();

function shin({ fur, dark, pale }) {
  const m = lump(new Model(), [0.09, 0.085, 0.09], [0, 0, 0], fur).rod(0.092, 0.42, [0, -0.22, 0], fur, { top: 0.084, sides: 8 });
  lump(m, [0.088, 0.062, 0.15], [0, -0.442, 0.062], fur, 2);
  lump(m, [0.076, 0.02, 0.132], [0, -0.486, 0.066], pale, 1); // Sohle
  for (const x of [-0.048, 0, 0.048]) {
    lump(m, [0.03, 0.028, 0.034], [x, -0.452, 0.192 - Math.abs(x) * 0.4], dark, 1);
    m.add(new THREE.ConeGeometry(0.011, 0.04, 4), CLAW, { at: [x, -0.462, 0.232 - Math.abs(x) * 0.4], turn: [1.75, 0, 0] });
  }
  return m.build();
}

const sleeve = ({ jersey, trim }) => lump(new Model(), [0.09, 0.085, 0.09], [0, -0.005, 0], jersey).rod(0.088, 0.22, [0, -0.1, 0], jersey, { top: 0.09, sides: 8 }).rod(0.091, 0.03, [0, -0.215, 0], trim, { sides: 8 }).build();

function forearm({ fur, dark, pale }) {
  const m = lump(new Model(), [0.066, 0.066, 0.066], [0, -0.005, 0], fur).rod(0.068, 0.26, [0, -0.12, 0], fur, { top: 0.064, sides: 8 });
  lump(m, [0.068, 0.076, 0.058], [0, -0.285, 0], fur, 2); // Tatze, die Ballen zeigen nach hinten
  lump(m, [0.04, 0.036, 0.016], [0, -0.285, -0.05], pale, 1);
  for (const x of [-0.04, 0, 0.04]) {
    lump(m, [0.022, 0.026, 0.024], [x, -0.35 + Math.abs(x) * 0.3, 0.006], dark, 0);
    m.add(new THREE.ConeGeometry(0.009, 0.034, 4).rotateX(Math.PI), CLAW, { at: [x, -0.382 + Math.abs(x) * 0.3, 0.012] });
  }
  return m.build();
}

export const bearParts = (look) => ({ head: head(look), chest: chest(look), hips: hips(look), sleeve: sleeve(look), forearm: forearm(look), thigh: thigh(look), shin: shin(look) });
