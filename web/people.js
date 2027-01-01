// Figuren im Stil des Spiels aus einfachen Teilen mit Gelenken. Sie schauen den Spieler an, winken und nehmen Posen ein.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { bearParts } from "./bear.js";
import { Model } from "./props.js";
import { SUN, randomizer } from "./style.js";

const RANGE = 90; // Sichtweite
const THIGH = 0.42, SHIN = 0.5, HIP = THIGH + SHIN; // Beinlängen, der Schuh gehört zum Unterschenkel
const LIP = 0x8c3a38;
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

/**
 * Aussehen. hair: drei Töne und die Farbe der kurzen Seiten, style: curls, spikes, mop, tails (Zöpfe) oder bun (Dutt). Mit shorts
 * gibt es Trikot und Stutzen, sonst kariertes Hemd und lange Hose, sleeve: Ärmel in anderer Farbe. style none: keine Haare. gear und
 * wear sind Funktionen, die Kopf und Oberkörper Teile anziehen (siehe costumes.js). Wer Fell (fur) hat, bekommt die Körperteile aus bear.js.
 */
export const LOOKS = {
  buddy: { skin: 0xf2bd9a, hair: [0x6e4a30, 0x85593a, 0x9c6e46], sides: 0x5f412c, style: "curls", legs: 0x46597c, shoe: 0xf4eee2 },
  bear: { fur: 0x8f5d38, dark: 0x6c4429, pale: 0xdfb98c, jersey: 0xf2c53d, trim: 0x3d4a5c, shorts: 0x3f6fb0 },
  blond: { skin: 0xf4c6a4, hair: [0xe0bb62, 0xecca74, 0xd2a950], sides: 0xc39c4c, style: "spikes", jersey: 0xd8473c, trim: 0xfff3e2, shorts: 0xfbf1e4, socks: 0xd8473c, shoe: 0x3a6ea8 },
  cellar: { skin: 0xeab694, hair: [0x9a6a3e, 0xab7848, 0x87592f], sides: 0x7a5230, style: "mop", jersey: 0xf4e6cc, trim: 0xc9b083, legs: 0x5d6a80, shoe: 0x6b4a34 },
  runner: { skin: 0xf0bd98, hair: [0x5a3f2e, 0x6b4c36, 0x7a5840], sides: 0x4f3728, style: "mop", jersey: 0xe2553f, trim: 0xfff3e2, legs: 0x46597c, shoe: 0xfbf1e4 },
  kid: { skin: 0xf6cba8, hair: [0xb5622e, 0xc4703a, 0xa45526], sides: 0x9a4e22, style: "tails", jersey: 0xf2b63f, trim: 0xfff3e2, legs: 0x3f6fb0, shoe: 0xd8473c },
  dark: { skin: 0xc68a62, hair: [0x2e2320, 0x3b2d28, 0x251c1a], sides: 0x2a201d, style: "curls", jersey: 0x3f8f86, trim: 0xfff3e2, shorts: 0x35354a, socks: 0xfbf1e4, shoe: 0xe2673c },
};

/** Farbe dunkler und rötlicher, für Ohren, Nase und Wangen. */
const flush = (hex, k = 1) => [16, 8, 0].reduce((sum, bit, i) => sum | (Math.round(((hex >> bit) & 255) * (1 - [0.035, 0.11, 0.12][i] * k)) << bit), 0);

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

function headModel({ skin, hair, sides, style, gear }) {
  const m = new Model(), random = randomizer(12), warm = flush(skin);
  m.rod(0.056, 0.14, [0, -0.01, -0.012], skin, { sides: 8 });
  lump(m, [0.1, 0.13, 0.108], [0, 0.145, 0], skin, 2);
  lump(m, [0.079, 0.07, 0.082], [0, 0.066, 0.02], skin, 2);
  for (const s of [-1, 1]) {
    lump(m, [0.016, 0.03, 0.022], [s * 0.102, 0.135, -0.006], warm);
    lump(m, [0.012, 0.0085, 0.008], [s * 0.038, 0.158, 0.1], 0x3a2c2c);
    m.box([0.042, 0.01, 0.014], [s * 0.04, 0.184, 0.101], sides, { turn: [0, s * 0.3, s * -0.1] });
    lump(m, [0.018, 0.011, 0.006], [s * 0.056, 0.11, 0.087], flush(skin, 0.8));
  }
  m.add(new THREE.ConeGeometry(0.019, 0.052, 4).rotateY(Math.PI / 4), warm, { at: [0, 0.128, 0.112], turn: [-0.25, 0, 0] });
  // Lachen: dunkler Halbmond, darin die Zähne
  const grin = (w, h) => new THREE.ExtrudeGeometry(new THREE.Shape([[-w, 0], [w, 0], [w * 0.72, -h * 0.7], [w * 0.3, -h], [-w * 0.3, -h], [-w * 0.72, -h * 0.7]].map(([x, y]) => new THREE.Vector2(x, y))), { depth: 0.012, bevelEnabled: false });
  m.add(grin(0.04, 0.028), LIP, { at: [0, 0.088, 0.09] }).add(grin(0.034, 0.014), 0xfffaf0, { at: [0, 0.087, 0.092] });
  // Haare: kurze Seiten, oben Locken, Stacheln oder ein langer Schopf
  const any = () => hair[Math.floor(random() * 3)];
  if (style !== "none") lump(m, [0.107, 0.105, 0.108], [0, 0.17, -0.022], sides, 1);
  if (style === "curls") {
    for (let i = 0; i < 46; i++) {
      const a = i * 2.4, r = Math.sqrt((i + 0.5) / 46), x = Math.cos(a) * r * 0.1, z = Math.sin(a) * r * 0.112 + 0.006, size = 0.027 + random() * 0.014;
      m.add(new THREE.IcosahedronGeometry(size, 0), any(), { at: [x, 0.272 - r * r * 0.052 + random() * 0.02, z], turn: [random() * 3, random() * 3, 0] });
    }
    for (const [x, y, z] of [[-0.05, 0.222, 0.096], [-0.015, 0.212, 0.106], [0.022, 0.22, 0.104], [0.056, 0.23, 0.092]]) m.ball(0.024, [x, y, z], hair[1], { turn: [x * 40, y * 9, 0] });
  } else if (style === "spikes") {
    lump(m, [0.1, 0.06, 0.106], [0, 0.236, 0], hair[0]);
    for (let i = 0; i < 26; i++) {
      const a = i * 2.4, r = Math.sqrt((i + 0.5) / 26), x = Math.cos(a) * r * 0.088, z = Math.sin(a) * r * 0.098;
      m.add(new THREE.ConeGeometry(0.026, 0.08, 4), any(), { at: [x, 0.29 - r * r * 0.05, z + 0.01], turn: [0.35 + z * 5, 0, -x * 6] });
    }
  } else if (style !== "none") {
    lump(m, [0.117, 0.088, 0.12], [0, 0.222, -0.012], hair[0]);
    for (let i = 0; i < 15; i++) {
      const a = (i / 15) * 6.28, front = Math.sin(a) > 0.5; // vorn kurz, damit das Gesicht frei bleibt
      lump(m, [0.034, front ? 0.032 : 0.056, 0.034], [Math.cos(a) * 0.1, front ? 0.226 : 0.175, Math.sin(a) * 0.104 - 0.012], any(), 0, { turn: [0, a, 0] });
    }
    if (style === "tails") for (const s of [-1, 1]) {
      m.ball(0.026, [s * 0.122, 0.222, -0.05], 0xd8473c);
      lump(m, [0.036, 0.05, 0.036], [s * 0.152, 0.196, -0.056], hair[1], 1, { turn: [0, 0, s * 0.5] });
      lump(m, [0.028, 0.062, 0.028], [s * 0.17, 0.118, -0.056], hair[2], 1);
    }
    if (style === "bun") {
      lump(m, [0.062, 0.055, 0.062], [0, 0.31, -0.05], hair[1]);
      lump(m, [0.098, 0.085, 0.05], [0, 0.13, -0.072], hair[2]);
    }
  }
  gear?.(m);
  return m.build();
}

/** Oberkörper ohne Kopf und Arme, Ursprung an der Hüfte. */
function chestModel({ skin, jersey, trim, wear }) {
  const m = new Model();
  if (jersey === undefined) {
    // Knopfleiste und offener Kragen auf dem karierten Hemd
    m.box([0.034, 0.52, 0.012], [0, 0.2, 0.151], 0xf6e4d8);
    for (let i = 0; i < 5; i++) m.box([0.013, 0.013, 0.008], [0, 0.01 + i * 0.095, 0.16], 0x6b4a34);
    m.add(new THREE.ConeGeometry(0.05, 0.12, 3).rotateX(Math.PI), skin, { at: [0, 0.505, 0.09], turn: [-0.35, 0, 0] });
    for (const s of [-1, 1]) m.box([0.075, 0.016, 0.075], [s * 0.066, 0.572, 0.062], 0xe9a6a2, { turn: [0.55, s * 0.5, s * -0.5] });
    return m.build();
  }
  const tube = (top, bottom, height) => new THREE.CylinderGeometry(top, bottom, height, 8).rotateY(Math.PI / 8).scale(1, 1, 0.68);
  m.add(tube(0.22, 0.212, 0.5), jersey, { at: [0, 0.25, 0], shade: 0.08 }).add(tube(0.09, 0.22, 0.085), jersey, { at: [0, 0.5425, 0] });
  m.add(tube(0.215, 0.217, 0.045), trim, { at: [0, 0.012, 0] }).add(tube(0.094, 0.1, 0.026), trim, { at: [0, 0.582, 0] });
  wear?.(m);
  return m.build();
}
const hipModel = ({ legs, shorts }) => (shorts === undefined
  ? lump(new Model(), [0.17, 0.1, 0.12], [0, -0.03, 0], legs)
  : lump(new Model(), [0.2, 0.15, 0.158], [0, -0.05, -0.02], shorts, 2)).build();
const thighModel = ({ skin, legs, shorts }) => (shorts === undefined
  ? new Model().rod(0.082, THIGH + 0.02, [0, -THIGH / 2, 0], legs, { top: 0.098, sides: 7 })
  : new Model().rod(0.112, 0.27, [0, -0.135, 0], shorts, { top: 0.1, sides: 7, shade: 0.1 }).rod(0.058, 0.22, [0, -0.32, 0], skin, { top: 0.072, sides: 7 })).build();
function shinModel({ skin, legs, socks, shoe }) {
  const m = new Model();
  if (legs !== undefined) m.rod(0.068, 0.42, [0, -0.21, 0], legs, { top: 0.082, sides: 7, shade: 0.12 });
  else lump(m, [0.058, 0.058, 0.058], [0, 0, 0], skin).rod(0.056, 0.14, [0, -0.07, 0], skin, { top: 0.058, sides: 7 }).rod(0.046, 0.32, [0, -0.27, 0], socks, { top: 0.064, sides: 7 });
  return m.box([0.105, 0.09, 0.27], [0, -0.45, 0.045], shoe).box([0.11, 0.03, 0.28], [0, -0.485, 0.045], 0xc9b9a4).build();
}
const sleeveModel = ({ jersey, trim, sleeve = jersey }) => new Model().rod(0.07, 0.25, [0, -0.1, 0], sleeve, { top: 0.072, sides: 7 }).rod(0.072, 0.03, [0, -0.235, 0], trim, { sides: 7 }).build();
const forearmModel = ({ skin }) => lump(new Model().rod(0.032, 0.28, [0, -0.115, 0], skin, { top: 0.042, sides: 7 }), [0.04, 0.052, 0.036], [0, -0.285, 0], skin).build();

const humanParts = (look) => ({
  head: headModel(look), chest: chestModel(look), hips: hipModel(look), sleeve: look.jersey !== undefined && sleeveModel(look),
  forearm: forearmModel(look), thigh: thighModel(look), shin: shinModel(look),
});

/** Schatten als weiche Silhouette am Boden, 1 x 1 m: Füße bei z = 0, Kopf bei z = 1. */
function silhouette() {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 128;
  const c = canvas.getContext("2d");
  c.fillRect(0, 0, 64, 128);
  c.fillStyle = c.shadowColor = "#fff";
  c.shadowBlur = 6;
  for (const [x, y, w, h] of [[21, 4, 9, 60], [34, 4, 9, 60], [18, 52, 28, 46], [13, 58, 38, 38], [27, 94, 10, 8]]) c.fillRect(x, y, w, h);
  c.beginPath();
  c.arc(32, 109, 9, 0, 6.3);
  c.fill();
  return new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2).translate(0, 0, 0.5), new THREE.MeshBasicMaterial({
    color: 0x2c2646, alphaMap: new THREE.CanvasTexture(canvas), transparent: true, opacity: 0.42, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
  }));
}

/**
 * Ruhehaltung in Bogenmaß. Eine Pose überschreibt einzelne Werte:
 * turn = ganze Figur drehen, bend/lean = Oberkörper nach vorn/zur Seite, roll = Hüfte kippen, yaw/tilt = Kopf,
 * r und l = ihr rechter und linker Arm (x = nach hinten, z = zur Seite, e = Ellbogen, nur rechts y = vor den Körper) und Bein (t = Oberschenkel nach hinten, k = Knie).
 */
const REST = { turn: 0, bend: 0, lean: 0, roll: 0, yaw: 0, tilt: 0, rx: 0, ry: 0, rz: -0.13, re: -0.22, lx: 0, lz: 0.13, le: -0.22, rt: 0, rk: 0, lt: 0, lk: 0 };
/** Rechte Hand mit Becher am Mund, der Kopf im Nacken. */
export const SIPPING = { rx: -1.2, ry: 0.9, rz: -0.3, re: -1.7, tilt: -0.3 };

/**
 * Stellt eine Figur bei x, y, z auf, yaw ist ihre Blickrichtung. Wer sich viel bewegt (lively), bekommt eine Silhouette statt der
 * Schattenkarte: Die in jedem Bild neu zu rechnen, kostet auf Intel-Grafik 8 ms. Wer nicht auf dem Boden steht (grounded: false), hat keinen Schatten.
 */
export function addPerson(scene, { x, y, z, yaw, size = 1, lively = false, grounded = true }, look) {
  const plain = new THREE.MeshLambertMaterial({ vertexColors: true }), root = new THREE.Group();
  const mesh = (geometry, parent, material = plain) => {
    const part = new THREE.Mesh(geometry, material);
    part.castShadow = !lively;
    part.receiveShadow = true;
    parent.add(part);
  };
  const joint = (parent, ...at) => {
    const group = new THREE.Group();
    group.position.set(...at);
    parent.add(group);
    return group;
  };
  root.scale.setScalar(size);
  root.rotation.order = "YXZ";
  const hips = joint(root, 0, HIP, 0), pelvis = joint(hips, 0, 0, 0), chest = joint(pelvis, 0, 0, 0), head = joint(chest, 0, 0.61, 0);
  const parts = look.fur === undefined ? humanParts(look) : bearParts(look), broad = look.fur === undefined ? 1 : 1.25;
  mesh(parts.hips, pelvis);
  mesh(parts.chest, chest);
  const shirt = look.jersey === undefined && checks();
  if (shirt) mesh(mergeGeometries([cloth(0.225, 0.2, 0.58, 0.21, { flat: 0.68 }), cloth(0.09, 0.225, 0.085, 0.5425, { flat: 0.68 })]), chest, shirt);
  head.scale.setScalar(1.12); // etwas größer als echt, wie in Zeichentrick
  mesh(parts.head, head);
  const sleeve = shirt ? cloth(0.075, 0.066, 0.3, -0.12, { sides: 7 }) : parts.sleeve;
  // s = -1 ist ihre rechte Seite
  const [right, left] = [-1, 1].map((s) => {
    const shoulder = joint(chest, s * 0.232, 0.5, 0), elbow = joint(shoulder, 0, -0.25, 0), leg = joint(hips, s * 0.1, 0, 0), knee = joint(leg, 0, -THIGH, 0);
    mesh(sleeve, shoulder, shirt || plain);
    mesh(parts.forearm, elbow);
    mesh(parts.thigh, leg);
    mesh(parts.shin, knee);
    return { shoulder, elbow, leg, knee, hand: joint(elbow, 0, -0.355, 0.01), foot: joint(knee, 0, -0.42, 0) };
  });
  root.visible = false; // bis zum ersten update, sonst steht sie so lange im Ursprung, also am Startpunkt
  scene.add(root);
  const shade = lively && grounded && silhouette(), slant = Math.hypot(SUN.x, SUN.z) / SUN.y, top = new THREE.Vector3();
  if (shade) {
    shade.visible = false;
    shade.rotation.y = Math.atan2(-SUN.x, -SUN.z);
    scene.add(shade);
  }

  let clock = 0, greeting = 0, greeted = false;
  const goal = { ...REST }, now = { ...REST };
  return {
    joints: { hips, pelvis, chest, head, right, left },
    pose: null, // Abweichungen von der Ruhehaltung, mit waves: true winkt sie trotzdem zur Begrüßung
    pace: 9, // wie schnell sie in die Pose geht
    slide: 0, // seitlich versetzt, in Metern
    lift: 0, // Sprunghöhe
    shown: true,
    hang: null, // {x, y, z, tip}: Die Hüfte hängt an diesem Punkt statt über dem Boden, tip kippt die ganze Figur um sie nach vorn
    /** Die jetzige Haltung als ein einziges Netz in Weltkoordinaten, ohne Gelenke. */
    bake() {
      const pieces = [];
      root.traverse((part) => part.isMesh && pieces.push(part.geometry.clone().applyMatrix4(part.matrixWorld)));
      return mergeGeometries(pieces);
    },
    /** Setzt sie um, y ist die Bodenhöhe. */
    move(...to) { [x, y, z, yaw] = to; },
    /** eye ist der Punkt, den sie anschaut. */
    update(dt, eye) {
      const away = Math.hypot(eye.x - x, eye.z - z), { pose } = this;
      root.visible = this.shown && away < RANGE;
      if (shade) shade.visible = root.visible;
      if (!root.visible) {
        greeted = false;
        return;
      }
      clock += dt;
      if (away > 14) greeted = false;
      if (away < 9 && !greeted) [greeted, greeting] = [true, 2.6];
      greeting -= dt;
      Object.assign(goal, REST);
      if (away < 12) {
        goal.yaw = Math.max(-1.1, Math.min(1.1, wrap(Math.atan2(eye.x - x, eye.z - z) - yaw)));
        goal.tilt = Math.max(-0.4, Math.min(0.4, -Math.atan2(eye.y - y - 1.68 * size, away)));
      }
      const waving = greeting > 0 && (!pose || pose.waves);
      Object.assign(goal, pose);
      if (waving) Object.assign(goal, { rx: 0, ry: 0, rz: -2.3, re: 0 });
      const k = 1 - Math.exp(-dt * this.pace), breath = Math.sin(clock * 1.7) * 0.02;
      for (const key in REST) now[key] += (goal[key] - now[key]) * k;
      root.position.set(x + Math.cos(yaw) * this.slide, y + this.lift, z - Math.sin(yaw) * this.slide);
      root.rotation.y = yaw + now.turn;
      pelvis.rotation.z = now.roll;
      chest.rotation.set(now.bend, 0, now.lean);
      head.rotation.set(now.tilt, now.yaw, 0, "YXZ");
      right.shoulder.rotation.set(now.rx, now.ry, now.rz - breath);
      left.shoulder.rotation.set(now.lx, 0, now.lz + breath);
      right.elbow.rotation.set(now.re, 0, waving ? Math.sin(clock * 11) * 0.4 : 0);
      left.elbow.rotation.set(now.le, 0, 0);
      // Das gestrecktere Bein trägt: Sein Fuß bleibt am Boden, die Hüfte richtet sich danach
      let reach = 0;
      for (const [side, t, bent] of [[right, now.rt, now.rk], [left, now.lt, now.lk]]) {
        side.leg.rotation.x = t;
        side.knee.rotation.x = bent;
        const down = Math.cos(t) * THIGH + Math.cos(t + bent) * SHIN;
        if (down > reach) {
          reach = down;
          hips.position.set(0, down, Math.sin(t) * THIGH + Math.sin(t + bent) * SHIN);
        }
      }
      root.rotation.x = this.hang ? this.hang.tip : 0;
      if (this.hang) root.position.copy(hips.position).multiplyScalar(-size).applyEuler(root.rotation).add(this.hang);
      root.updateMatrixWorld();
      if (!shade) return;
      const tall = head.getWorldPosition(top).y - y - this.lift + 0.3 * size, off = this.lift * slant; // im Sprung löst sich der Schatten von den Füßen
      shade.position.set(root.position.x + Math.sin(shade.rotation.y) * off, y + 0.03, root.position.z + Math.cos(shade.rotation.y) * off);
      shade.scale.set(0.85 * size * broad, 1, tall * slant);
      shade.updateMatrixWorld();
    },
  };
}

/** Figur in festen Haltungen, je Haltung ein einziges Netz ohne Gelenke, Ursprung am Boden, Blick nach +z. Für viele Zuschauer auf einmal. */
export function statues(look, poses, size = 1) {
  const holder = new THREE.Group(), person = addPerson(holder, { x: 0, y: 0, z: 0, yaw: 0, size, lively: true, grounded: false }, look);
  person.pace = 1e3;
  return poses.map((pose) => {
    person.pose = { yaw: 0, tilt: 0, ...pose };
    person.update(1, { x: 0, y: 1.6, z: 5 });
    return person.bake();
  });
}
