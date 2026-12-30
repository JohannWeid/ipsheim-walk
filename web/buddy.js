// Mitspieler im Stil des Spiels: Locken, kariertes Hemd, gute Laune. Er schaut den Spieler an, winkt und wirft.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Model } from "./props.js";
import { randomizer } from "./style.js";

const SKIN = 0xf2bd9a, HAIR = [0x6e4a30, 0x85593a, 0x9c6e46], SHORT = 0x5f412c, JEANS = 0x46597c, SHOE = 0xf4eee2, LIP = 0x8c3a38;
const RANGE = 90; // Sichtweite
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

/** Rot-weißes Vichykaro, eine Kachel ist ein Karo. */
function checks() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 64;
  const c = canvas.getContext("2d");
  c.fillStyle = "#fbf1e4";
  c.fillRect(0, 0, 64, 64);
  c.fillStyle = "rgba(190,34,50,0.78)";
  c.fillRect(0, 0, 32, 64);
  c.fillStyle = "rgba(190,34,50,0.34)";
  c.fillRect(0, 0, 64, 32);
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 4;
  return new THREE.MeshLambertMaterial({ map });
}

/** Stoffröhre mit ganzen Karos rundherum. flat drückt sie von vorn nach hinten zusammen. */
function cloth(top, bottom, height, y, { sides = 8, flat = 1 } = {}) {
  const g = new THREE.CylinderGeometry(top, bottom, height, sides, 1).toNonIndexed(), uv = g.attributes.uv;
  const around = Math.round((Math.max(top, bottom) * 5.6) / 0.06), up = height / 0.06;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * around, uv.getY(i) * up);
  g.rotateY(Math.PI / sides).scale(1, 1, flat).translate(0, y, 0);
  g.computeVertexNormals();
  return g;
}

/** Verformte Kugel. */
const lump = (m, size, at, hex, detail = 1, options = {}) => m.add(new THREE.IcosahedronGeometry(1, detail).scale(...size), hex, { at, ...options });

function headModel() {
  const m = new Model(), random = randomizer(12);
  m.rod(0.056, 0.14, [0, -0.01, -0.012], SKIN, { sides: 8 });
  lump(m, [0.1, 0.13, 0.108], [0, 0.145, 0], SKIN, 2);
  lump(m, [0.079, 0.07, 0.082], [0, 0.066, 0.02], SKIN, 2);
  for (const s of [-1, 1]) {
    lump(m, [0.016, 0.03, 0.022], [s * 0.102, 0.135, -0.006], 0xe9a988);
    lump(m, [0.012, 0.0085, 0.008], [s * 0.038, 0.158, 0.1], 0x3a2c2c);
    m.box([0.042, 0.01, 0.014], [s * 0.04, 0.184, 0.101], SHORT, { turn: [0, s * 0.3, s * -0.1] });
    lump(m, [0.018, 0.011, 0.006], [s * 0.056, 0.11, 0.087], 0xf0ab8c);
  }
  m.add(new THREE.ConeGeometry(0.019, 0.052, 4).rotateY(Math.PI / 4), 0xeaa686, { at: [0, 0.128, 0.112], turn: [-0.25, 0, 0] });
  // Lachen: dunkler Halbmond, darin die Zähne
  const grin = (w, h) => new THREE.ExtrudeGeometry(new THREE.Shape([[-w, 0], [w, 0], [w * 0.72, -h * 0.7], [w * 0.3, -h], [-w * 0.3, -h], [-w * 0.72, -h * 0.7]].map(([x, y]) => new THREE.Vector2(x, y))), { depth: 0.012, bevelEnabled: false });
  m.add(grin(0.04, 0.028), LIP, { at: [0, 0.088, 0.09] }).add(grin(0.034, 0.014), 0xfffaf0, { at: [0, 0.087, 0.092] });
  // Haare: kurze Seiten, oben ein Berg aus Locken, der in die Stirn fällt
  lump(m, [0.107, 0.105, 0.108], [0, 0.17, -0.022], SHORT, 1);
  for (let i = 0; i < 46; i++) {
    const a = i * 2.4, r = Math.sqrt((i + 0.5) / 46), x = Math.cos(a) * r * 0.1, z = Math.sin(a) * r * 0.112 + 0.006, size = 0.027 + random() * 0.014;
    m.add(new THREE.IcosahedronGeometry(size, 0), HAIR[Math.floor(random() * 3)], { at: [x, 0.272 - r * r * 0.052 + random() * 0.02, z], turn: [random() * 3, random() * 3, 0] });
  }
  for (const [x, y, z] of [[-0.05, 0.222, 0.096], [-0.015, 0.212, 0.106], [0.022, 0.22, 0.104], [0.056, 0.23, 0.092]]) m.ball(0.024, [x, y, z], HAIR[1], { turn: [x * 40, y * 9, 0] });
  return m.build();
}

const bodyModel = () => {
  const m = new Model();
  for (const s of [-1, 1]) m.rod(0.068, 0.84, [s * 0.1, 0.5, 0], JEANS, { top: 0.098, sides: 7, shade: 0.12 }).box([0.105, 0.09, 0.27], [s * 0.105, 0.05, 0.045], SHOE).box([0.11, 0.03, 0.28], [s * 0.105, 0.015, 0.045], 0xc9b9a4);
  // Knopfleiste und offener Kragen
  m.box([0.034, 0.52, 0.012], [0, 1.12, 0.151], 0xf6e4d8);
  for (let i = 0; i < 5; i++) m.box([0.013, 0.013, 0.008], [0, 0.93 + i * 0.095, 0.16], 0x6b4a34);
  m.add(new THREE.ConeGeometry(0.05, 0.12, 3).rotateX(Math.PI), SKIN, { at: [0, 1.425, 0.09], turn: [-0.35, 0, 0] });
  for (const s of [-1, 1]) m.box([0.075, 0.016, 0.075], [s * 0.066, 1.492, 0.062], 0xe9a6a2, { turn: [0.55, s * 0.5, s * -0.5] });
  return m.build();
};
const forearm = () => lump(new Model().rod(0.032, 0.25, [0, -0.125, 0], SKIN, { top: 0.042, sides: 7 }), [0.04, 0.052, 0.036], [0, -0.285, 0], SKIN).build();

/** Stellt ihn bei x, y, z auf, yaw ist seine Blickrichtung. Bewegt wird er über update und die Posen throwing und cheer. */
export function addBuddy(scene, { x, y, z, yaw }) {
  const plain = new THREE.MeshLambertMaterial({ vertexColors: true }), shirt = checks(), root = new THREE.Group();
  const mesh = (geometry, material, parent) => {
    const part = new THREE.Mesh(geometry, material);
    part.castShadow = part.receiveShadow = true;
    parent.add(part);
    return part;
  };
  const joint = (parent, ...at) => {
    const group = new THREE.Group();
    group.position.set(...at);
    parent.add(group);
    return group;
  };
  root.position.set(x, y, z);
  root.rotation.y = yaw;
  mesh(bodyModel(), plain, root);
  mesh(mergeGeometries([cloth(0.225, 0.2, 0.58, 1.13, { flat: 0.68 }), cloth(0.09, 0.225, 0.085, 1.4625, { flat: 0.68 })]), shirt, root);
  const head = joint(root, 0, 1.53, 0), sleeve = cloth(0.075, 0.066, 0.3, -0.12, { sides: 7 }), lower = forearm();
  head.scale.setScalar(1.12); // etwas größer als echt, wie in Zeichentrick
  mesh(headModel(), plain, head);
  // s = -1 ist sein rechter Arm
  const [right, left] = [-1, 1].map((s) => {
    const shoulder = joint(root, s * 0.232, 1.42, 0), elbow = joint(shoulder, 0, -0.25, 0);
    mesh(sleeve, shirt, shoulder);
    mesh(lower, plain, elbow);
    return { shoulder, elbow, hand: joint(elbow, 0, -0.355, 0.01) };
  });
  scene.add(root);

  let clock = 0, greeting = 0, greeted = false;
  const goal = { yaw: 0, tilt: 0, rx: 0, rz: 0, re: 0, lx: 0, lz: 0, le: 0 }, now = { ...goal };
  return {
    throwing: 0, // 0 = entspannt, bis 1 = ausgeholt, darüber = geworfen
    cheer: false,
    /** Wurfhand in Weltkoordinaten. */
    hand: (out) => right.hand.getWorldPosition(out),
    /** eye ist der Punkt, den er anschaut. */
    update(dt, eye) {
      const away = Math.hypot(eye.x - x, eye.z - z);
      root.visible = away < RANGE;
      if (!root.visible) return;
      clock += dt;
      if (away > 14) greeted = false;
      if (away < 9 && !greeted) [greeted, greeting] = [true, 2.6];
      greeting -= dt;
      const breath = Math.sin(clock * 1.7) * 0.02;
      Object.assign(goal, { rx: 0, rz: -0.13, re: -0.22, lx: 0, lz: 0.13, le: -0.22, yaw: 0, tilt: 0 });
      if (away < 12) {
        goal.yaw = Math.max(-1.1, Math.min(1.1, wrap(Math.atan2(eye.x - x, eye.z - z) - yaw)));
        goal.tilt = Math.max(-0.4, Math.min(0.4, -Math.atan2(eye.y - y - 1.68, away)));
      }
      if (this.throwing) {
        const swing = Math.max(0, this.throwing - 1);
        Object.assign(goal, { rx: -1.15 * Math.min(1, this.throwing) - swing * 0.35, re: -1.9 * Math.min(1, this.throwing) + swing * 1.6, rz: -0.08 });
      } else if (this.cheer) {
        const hop = Math.sin(clock * 9) * 0.16;
        Object.assign(goal, { rz: -2.65 + hop, lz: 2.65 - hop, re: -0.2, le: -0.2 });
      } else if (greeting > 0) Object.assign(goal, { rz: -2.3, re: 0 });
      const k = 1 - Math.exp(-dt * (this.throwing ? 22 : 9));
      for (const key in goal) now[key] += (goal[key] - now[key]) * k;
      head.rotation.set(now.tilt, now.yaw, 0, "YXZ");
      right.shoulder.rotation.set(now.rx, 0, now.rz - breath);
      left.shoulder.rotation.set(now.lx, 0, now.lz + breath);
      right.elbow.rotation.set(now.re, 0, greeting > 0 && !this.throwing && !this.cheer ? Math.sin(clock * 11) * 0.4 : 0);
      left.elbow.rotation.set(now.le, 0, 0);
      root.updateMatrixWorld();
    },
  };
}
