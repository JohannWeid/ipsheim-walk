import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Swarm, grow, painted, randomizer } from "./style.js";

const FIELDS = 10; // x, y, z (Mitte), Drehung, Breite, Höhe, Art, Rot, Grün, Blau
const CHUNK = 120; // Meter

export function paint(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

/** Scheibe in zwei flachen Tönen mit schrägem Lichtstreif, wie gemalt. */
function glass(c, x, y, w, h, warm) {
  c.save();
  c.beginPath();
  c.rect(x, y, w, h);
  c.clip();
  c.fillStyle = warm ? "#f2b45c" : "#4f7f96";
  c.fillRect(x, y, w, h);
  c.fillStyle = warm ? "#ffd88a" : "#7fb2c0";
  c.beginPath();
  c.moveTo(x, y);
  c.lineTo(x + w * 0.95, y);
  c.lineTo(x, y + h * 0.62);
  c.fill();
  c.fillStyle = warm ? "#ffe9b8" : "#b7dcdc";
  c.beginPath();
  c.moveTo(x + w * 0.5, y);
  c.lineTo(x + w * 0.72, y);
  c.lineTo(x, y + h * 0.47);
  c.lineTo(x, y + h * 0.33);
  c.fill();
  c.restore();
}

const windows = (curtain, warm) => (c, w, h) => {
  c.fillStyle = "#fff8ea"; // Fasche
  c.fillRect(0, 0, w, h);
  c.fillStyle = "#b39a86"; // Schattenfuge oben und links
  c.fillRect(26, 26, w - 52, h - 52);
  c.fillStyle = "#fffdf6";
  c.fillRect(33, 36, w - 62, h - 62);
  for (const x of [46, w / 2 + 6]) {
    const pw = w / 2 - 52;
    glass(c, x, 50, pw, h * 0.26, warm);
    glass(c, x, 62 + h * 0.26, pw, h * 0.74 - 112, warm);
    if (!curtain) continue;
    c.fillStyle = warm ? "#fff0d2" : "#f6ead8";
    c.beginPath(); // geraffter Vorhang
    const left = x < w / 2, edge = left ? x : x + pw, dir = left ? 1 : -1;
    c.moveTo(edge, 62 + h * 0.26);
    c.lineTo(edge + dir * pw * 0.75, 62 + h * 0.26);
    c.quadraticCurveTo(edge + dir * pw * 0.35, h * 0.6, edge + dir * pw * 0.22, h - 50);
    c.lineTo(edge, h - 50);
    c.fill();
  }
};

/** Schlichtes neueres Fenster mit farbigem Rahmen, wings Flügel nebeneinander. */
const framed = (frame, wings) => (c, w, h) => {
  c.fillStyle = "#6e625c";
  c.fillRect(0, 0, w, h);
  c.fillStyle = frame;
  c.fillRect(8, 10, w - 16, h - 18);
  const pw = (w - 40) / wings;
  for (let i = 0; i < wings; i++) glass(c, 20 + i * pw + (i ? 10 : 6), 32, pw - 16, h - 62);
};

const planks = (c, w, h, count) => {
  for (let i = 0; i < count; i++) {
    const tone = 205 + ((i * 37) % 5) * 11;
    c.fillStyle = `rgb(${tone},${tone},${tone})`;
    c.fillRect((i * w) / count, 0, w / count, h);
    c.fillStyle = "#7d7884";
    c.fillRect((i * w) / count, 0, 4, h);
  }
};

function arch(c, w, h) {
  c.beginPath();
  c.moveTo(0, h);
  c.lineTo(0, w / 2);
  c.arc(w / 2, w / 2, w / 2, Math.PI, 0);
  c.lineTo(w, h);
  c.closePath();
}
const arched = (inner) => (c, w, h) => {
  arch(c, w, h);
  c.fillStyle = "#f3e2c4";
  c.fill();
  c.save();
  c.translate(24, 24);
  arch(c, w - 48, h - 48);
  c.clip();
  inner(c, w, h);
  c.restore();
};

/** Kirchenfenster mit Rautenverglasung in Blei. top: wo der Bogen ansetzt, bow zeichnet ihn, step: Höhe einer Raute, bars: Felder zwischen den Windeisen. */
const leaded = (top, bow, step, bars) => (c, w, h) => {
  const shape = (inset) => {
    c.beginPath();
    c.save();
    c.translate(inset, inset * 0.5);
    c.scale((w - 2 * inset) / w, (h - inset * 0.5) / h);
    c.moveTo(0, h);
    c.lineTo(0, top);
    bow(c, w);
    c.lineTo(w, h);
    c.closePath();
    c.restore();
  };
  shape(0);
  c.fillStyle = "#8d8a82"; // Laibung im Schatten
  c.fill();
  c.save();
  shape(20);
  c.clip();
  c.fillStyle = "#3d5664";
  c.fillRect(0, 0, w, h);
  for (const [color, a, b] of [["#557887", 0.2, 0.62], ["#86aab2", 0.34, 0.44]]) { // Himmel im Glas
    c.fillStyle = color;
    c.beginPath();
    c.moveTo(w * 1.1, h * (a - 0.2));
    c.lineTo(w * 1.1, h * (b - 0.2));
    c.lineTo(0, h * (b + 0.1));
    c.lineTo(0, h * (a + 0.1));
    c.fill();
  }
  c.strokeStyle = "#26333c";
  c.lineWidth = 3;
  const wide = w / 6;
  c.beginPath();
  for (let x = -Math.ceil(h / step) * wide; x < w; x += wide) {
    c.moveTo(x, h);
    c.lineTo(x + (h / step) * wide, 0);
    c.moveTo(w - x, h);
    c.lineTo(w - x - (h / step) * wide, 0);
  }
  c.stroke();
  c.fillStyle = "#26333c";
  c.fillRect(w / 2 - 5, 0, 10, h);
  for (let i = 1; i < bars; i++) c.fillRect(0, (h * i) / bars - 2, w, 5);
  c.restore();
};

const PICTURES = {
  window: windows(false, false),
  curtain: windows(true, false),
  lit: windows(true, true),
  shutter: (c, w, h) => {
    c.fillStyle = "#f2f2f2";
    c.fillRect(0, 0, w, h);
    for (const y of [24, h / 2 + 10]) {
      c.fillStyle = "#c4c0c8";
      c.fillRect(36, y, w - 72, h / 2 - 34);
      for (let k = y + 8; k < y + h / 2 - 44; k += 22) {
        c.fillStyle = "#e2e0e4";
        c.fillRect(36, k, w - 72, 11);
        c.fillStyle = "#8f8a96";
        c.fillRect(36, k + 11, w - 72, 5);
      }
    }
  },
  small: (c, w, h) => {
    c.fillStyle = "#d8c4a4";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#96806c";
    c.fillRect(18, 24, w - 36, h - 48);
    for (const x of [28, w / 2 + 6]) glass(c, x, 38, w / 2 - 34, h - 76);
  },
  door: (c, w, h) => {
    c.fillStyle = "#ffffff";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#6c6672";
    c.fillRect(20, 14, w - 40, h - 14);
    c.fillStyle = "#e4e2e6";
    c.fillRect(28, 20, w - 56, h - 20);
    glass(c, 66, 44, w - 132, 92);
    for (const y of [160, 236]) {
      c.fillStyle = "#a8a4ae";
      c.fillRect(58, y, w - 116, 60);
      c.fillStyle = "#cfccd4";
      c.fillRect(66, y + 8, w - 124, 52);
    }
    c.fillStyle = "#ffe6a0";
    c.beginPath();
    c.arc(w - 46, 176, 9, 0, 7);
    c.fill();
  },
  garage: (c, w, h) => {
    c.fillStyle = "#908a96";
    c.fillRect(0, 0, w, h);
    for (let i = 0; i < 5; i++) {
      c.fillStyle = i % 2 ? "#f4f2f2" : "#e9e6e8";
      c.fillRect(8, 8 + (i * (h - 8)) / 5, w - 16, (h - 8) / 5 - 7);
    }
  },
  gate: (c, w, h) => {
    planks(c, w, h, 10);
    c.fillStyle = "#a29ca8";
    for (const y of [34, h - 74]) c.fillRect(0, y, w, 30);
    c.strokeStyle = "#a29ca8";
    c.lineWidth = 24;
    for (const x of [0, w / 2]) {
      c.beginPath();
      c.moveTo(x + 10, h - 60);
      c.lineTo(x + w / 2 - 10, 50);
      c.stroke();
    }
    c.fillStyle = "#4e4654";
    c.fillRect(w / 2 - 3, 0, 7, h);
    c.fillRect(0, 0, w, 8);
  },
  arched: arched((c, w, h) => {
    glass(c, 0, 0, w, h);
    const tints = ["#e2a34c", "#c8604c", "#6fa58c", "#5f86b0"];
    for (let y = 0, i = 0; y < h; y += 44) for (let x = 0; x < w; x += 42, i++) if ((i * 7) % 5 < 2) {
      c.fillStyle = tints[(i * 3) % 4];
      c.globalAlpha = 0.65;
      c.fillRect(x, y, 42, 44);
    }
    c.globalAlpha = 1;
    c.fillStyle = "#4a4452";
    for (let x = 40; x < w; x += 42) c.fillRect(x, 0, 6, h);
    for (let y = 40; y < h; y += 44) c.fillRect(0, y, w, 6);
  }),
  louver: arched((c, w, h) => {
    c.fillStyle = "#4a3a3a";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#9c7c62";
    for (let y = 8; y < h; y += 30) c.fillRect(0, y, w, 16);
  }),
  plain: (c, w, h) => {
    c.fillStyle = "#ffffff";
    c.fillRect(0, 0, w, h);
  },
  brown: framed("#5d4238", 2),
  blue: framed("#35588f", 2),
  muntin: (c, w, h) => { // Sprossenfenster mit heller Fasche
    c.fillStyle = "#fffaf0";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#b9a898";
    c.fillRect(18, 18, w - 36, h - 36);
    c.fillStyle = "#fffdf6";
    c.fillRect(22, 24, w - 42, h - 44);
    for (const x of [36, w / 2 + 6]) for (let i = 0; i < 2; i++) for (let j = 0; j < 3; j++) {
      const pw = (w / 2 - 42) / 2, ph = (h - 72) / 3;
      glass(c, x + i * pw, 36 + j * ph, pw - 8, ph - 9);
    }
  },
  roller: (c, w, h) => { // breites Fenster, Rollladen halb unten
    c.fillStyle = "#cfc4b4";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#fffdf6";
    c.fillRect(8, 8, w - 16, h - 16);
    for (const x of [20, w / 2 + 6]) glass(c, x, 24, w / 2 - 26, h - 48);
    const down = h * 0.5;
    c.fillStyle = "#e6d3b0";
    c.fillRect(8, 8, w - 16, down);
    c.fillStyle = "#c2aa84";
    for (let y = 22; y < down; y += 15) c.fillRect(8, y, w - 16, 4);
    c.fillStyle = "#9a8668";
    c.fillRect(8, down + 4, w - 16, 7);
  },
  band: (c, w, h) => { // breites Bandfenster mit grauer Fasche
    c.fillStyle = "#b4b2ac";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#454b54";
    c.fillRect(12, 34, w - 24, h - 68);
    for (let i = 0; i < 3; i++) glass(c, 19 + (i * (w - 30)) / 3, 54, (w - 30) / 3 - 9, h - 108);
  },
  glass: (c, w, h) => { // Glastür mit Oberlicht
    c.fillStyle = "#6f7f8c";
    c.fillRect(0, 0, w, h);
    glass(c, 12, 12, w - 24, h * 0.2);
    for (const x of [12, w / 2 + 5]) glass(c, x, h * 0.2 + 24, w / 2 - 17, h * 0.8 - 40);
    c.fillStyle = "#e4e8ea";
    for (const x of [w / 2 - 16, w / 2 + 10]) c.fillRect(x, h * 0.42, 6, h * 0.28);
  },
  planks: (c, w, h) => {
    planks(c, w, h, 7);
    c.fillStyle = "#5c5660";
    c.fillRect(0, 0, w, 6);
    for (const x of [0, w - 6]) c.fillRect(x, 0, 6, h);
    c.fillStyle = "#8f8994";
    for (const y of [48, h - 78]) c.fillRect(6, y, w - 12, 16);
  },
  narrow: framed("#5d4238", 1),
  casement: framed("#fffdf6", 2),
  single: framed("#fffdf6", 1),
  segment: (c, w, h) => { // Stichbogenfenster mit rotbraunem Rahmen
    const shape = (inset) => {
      c.beginPath();
      c.moveTo(inset, h);
      c.lineTo(inset, h * 0.17 + inset * 0.6);
      c.quadraticCurveTo(w / 2, -h * 0.13 + inset * 1.5, w - inset, h * 0.17 + inset * 0.6);
      c.lineTo(w - inset, h);
      c.closePath();
    };
    shape(0);
    c.fillStyle = "#7d4a3c";
    c.fill();
    c.save();
    shape(20);
    c.clip();
    glass(c, 20, 0, w / 2 - 28, h - 20);
    glass(c, w / 2 + 8, 0, w / 2 - 28, h - 20);
    c.restore();
    c.fillStyle = "#7d4a3c";
    c.fillRect(0, h * 0.34, w, 12);
  },
  shop: (c, w, h) => { // Schaufenster mit Lamellen
    c.fillStyle = "#fffdf6";
    c.fillRect(0, 0, w, h);
    glass(c, 12, 16, w - 24, h - 30);
    c.fillStyle = "#dfe4e2";
    for (let y = h * 0.34; y < h * 0.86; y += 17) c.fillRect(12, y, w - 24, 9);
  },
  lead: leaded(61, (c, w) => c.ellipse(w / 2, 61, w / 2, 61, 0, Math.PI, 0), 21, 5), // hohes Rundbogenfenster, im Bild gestaucht
  low: leaded(44, (c, w) => c.quadraticCurveTo(w / 2, -44, w, 44), 42, 4), // kleines Stichbogenfenster darunter
};
const SILL = new Set(["window", "brown", "blue", "muntin", "roller", "narrow", "casement", "single", "segment"]); // Arten mit Fensterbank
const NAMES = Object.keys(PICTURES), CELL_W = 256, CELL_H = 320, ACROSS = 4;

/** Alle Fenster, Türen und Tore in einem Bild. */
function makeAtlas() {
  const down = Math.ceil(NAMES.length / ACROSS);
  return paint(CELL_W * ACROSS, CELL_H * down, (c) => NAMES.forEach((name, i) => {
    c.save();
    c.translate((i % ACROSS) * CELL_W, Math.floor(i / ACROSS) * CELL_H);
    c.beginPath();
    c.rect(0, 0, CELL_W, CELL_H);
    c.clip();
    PICTURES[name](c, CELL_W, CELL_H);
    c.restore();
  }));
}
function cellOf(name) {
  const i = NAMES.indexOf(name), down = Math.ceil(NAMES.length / ACROSS), inset = 5;
  const u = (i % ACROSS) * CELL_W, v = Math.floor(i / ACROSS) * CELL_H;
  return [(u + inset) / (ACROSS * CELL_W), 1 - (v + CELL_H - inset) / (down * CELL_H), (u + CELL_W - inset) / (ACROSS * CELL_W), 1 - (v + inset) / (down * CELL_H)];
}

/** Sammelt Vierecke und Kästen, die an einer Wand hängen, zu einem Netz. */
class WallMesh {
  constructor() { Object.assign(this, { position: [], normal: [], uv: [], color: [], index: [] }); }
  /** frame: {x, y, z, right, front}; Ecken a, b, c, d als [rechts, hoch, vor] gegen den Uhrzeigersinn. */
  quad({ x, y, z, right, front }, corners, [nr, nu, nf], [u0, v0, u1, v1], color) {
    const at = this.position.length / 3, uv = [u0, v0, u1, v0, u1, v1, u0, v1];
    corners.forEach(([r, u, f], i) => {
      this.position.push(x + right[0] * r + front[0] * f, y + u, z + right[1] * r + front[1] * f);
      this.normal.push(right[0] * nr + front[0] * nf, nu, right[1] * nr + front[1] * nf);
      this.uv.push(uv[i * 2], uv[i * 2 + 1]);
      this.color.push(...color);
    });
    this.index.push(at, at + 1, at + 2, at, at + 2, at + 3);
  }
  /** Kasten ohne Rückseite. */
  box(frame, [r0, u0, f0], [r1, u1, f1], cell, color) {
    this.quad(frame, [[r0, u0, f1], [r1, u0, f1], [r1, u1, f1], [r0, u1, f1]], [0, 0, 1], cell, color);
    this.quad(frame, [[r0, u1, f1], [r1, u1, f1], [r1, u1, f0], [r0, u1, f0]], [0, 1, 0], cell, color);
    this.quad(frame, [[r0, u0, f0], [r1, u0, f0], [r1, u0, f1], [r0, u0, f1]], [0, -1, 0], cell, color);
    this.quad(frame, [[r0, u0, f0], [r0, u0, f1], [r0, u1, f1], [r0, u1, f0]], [-1, 0, 0], cell, color);
    this.quad(frame, [[r1, u0, f1], [r1, u0, f0], [r1, u1, f0], [r1, u1, f1]], [1, 0, 0], cell, color);
  }
  build(material) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(this.position, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute(this.normal, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute("color", new THREE.Float32BufferAttribute(this.color, 3));
    g.setIndex(this.index);
    return new THREE.Mesh(g, material);
  }
}

/** Blumenkasten mit Geranien, Breite 1. */
function flowerBox(petals) {
  const random = randomizer(petals), parts = [];
  const part = (g, hex) => {
    g = g.index ? g.toNonIndexed() : g;
    g.deleteAttribute("uv");
    const color = new THREE.Color(hex), n = g.attributes.position.count;
    g.setAttribute("color", new THREE.Float32BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => color.toArray()[i % 3]), 3));
    g.computeVertexNormals();
    parts.push(g);
  };
  part(new THREE.BoxGeometry(1, 0.17, 0.2).translate(0, 0, 0.13), 0x9a6244);
  for (let i = 0; i < 6; i++) {
    const x = -0.42 + i * 0.168, r = 0.09 + random() * 0.03;
    part(new THREE.IcosahedronGeometry(r, 0).translate(x, 0.12, 0.14), 0x5f9a48);
    for (let k = 0; k < 2; k++) part(new THREE.OctahedronGeometry(0.055 + random() * 0.02).translate(x + (random() - 0.5) * 0.12, 0.17 + random() * 0.07, 0.15 + random() * 0.09), petals);
  }
  return mergeGeometries(parts);
}

/** Zeichnet Fenster, Türen, Tore und Läden aus facades.bin. Liefert die Schwärme der Blumenkästen. */
export function addFacades(scene, culling, data) {
  // Reihenfolge wie in tools/facades.py
  const kinds = ["window", "shutter", "small", "door", "garage", "gate", "arched", "louver", "brown", "blue", "muntin", "roller", "band", "glass", "planks", "narrow", "casement", "single", "segment", "shop", "lead", "low"];
  const cells = Object.fromEntries(NAMES.map((name) => [name, cellOf(name)])), chunks = new Map();
  const RANGE = 75, flowers = [0xe2503f, 0xf08aa0, 0xfff0d8].map((petals) => new Swarm(scene, flowerBox(petals),
    painted({ vertexColors: true, flatShading: true }, { vertex: grow(RANGE), color: "" }), RANGE));
  const m = new THREE.Matrix4(), at = new THREE.Vector3(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), scale = new THREE.Vector3();
  const tint = new THREE.Color(), hash = (n) => Math.abs(Math.sin(n * 127.1 + 11.7) * 43758.5453) % 1;

  for (let i = 0; i < data.length / FIELDS; i++) {
    const [x, y, z, angle, width, height, kind, r, g, b] = data.subarray(i * FIELDS, (i + 1) * FIELDS);
    const cx = Math.floor(x / CHUNK), cz = Math.floor(z / CHUNK), key = `${cx},${cz}`;
    if (!chunks.has(key)) chunks.set(key, { mesh: new WallMesh(), x: (cx + 0.5) * CHUNK, z: (cz + 0.5) * CHUNK });
    const { mesh } = chunks.get(key), w = width / 2, h = height / 2;
    const frame = { x, y, z, right: [Math.cos(angle), -Math.sin(angle)], front: [Math.sin(angle), Math.cos(angle)] };
    const color = tint.setRGB(r / 255, g / 255, b / 255, THREE.SRGBColorSpace).toArray();
    let name = kinds[kind];
    if (name === "window") name = hash(i) < 0.035 ? "lit" : hash(i) < 0.6 ? "curtain" : "window";
    const depth = name === "shutter" ? 0.07 : name === "door" || name === "gate" ? 0.05 : 0.04;
    if (name === "shutter") mesh.box(frame, [-w, -h, 0], [w, h, depth], cells.shutter, color);
    else mesh.quad(frame, [[-w, -h, depth], [w, -h, depth], [w, h, depth], [-w, h, depth]], [0, 0, 1], cells[name], color);
    if (SILL.has(kinds[kind])) mesh.box(frame, [-w - 0.07, -h - 0.07, 0], [w + 0.07, -h, 0.15], cells.plain, [0.9, 0.82, 0.7]);
    if (kinds[kind] === "window") {
      // Blumenkästen gleich an der ganzen Wand
      const wall = hash(Math.round(angle * 40) + Math.round((x * frame.front[0] + z * frame.front[1]) * 2) * 0.13);
      if (wall < 0.2 && width > 0.75) {
        flowers[Math.floor(wall * 15) % 3].add(m.compose(at.set(x, y - h + 0.05, z), q.setFromAxisAngle(up, angle), scale.set(width * 0.96, 1.15, 1.1)));
      }
    }
    if (name === "door") mesh.box(frame, [-w - 0.18, -h - 0.4, 0], [w + 0.18, -h + 0.03, 0.42], cells.plain, [0.62, 0.55, 0.48]);
  }

  const material = new THREE.MeshLambertMaterial({
    map: makeAtlas(), vertexColors: true, alphaTest: 0.5,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, // gegen Flimmern in der Ferne
  });
  for (const { mesh, x, z } of chunks.values()) {
    const built = culling.add(mesh.build(material), x, z, 900);
    built.receiveShadow = true;
    scene.add(built);
  }
  return flowers;
}
