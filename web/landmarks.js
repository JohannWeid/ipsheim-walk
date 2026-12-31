// Nachgebaute Häuser: Fachwerk, Loggia, Balkon, Zäune, Vordächer, Pflanzen und Schilder. Maße und Farben kommen aus tools/landmarks.py.
import * as THREE from "three";
import { paint } from "./facades.js";
import { painted } from "./style.js";
import { leafBall } from "./trees.js";

const FIELDS = 10; // Form, x, y, z (Mitte), Drehung um die Hochachse, Neigung in der Ansicht, Breite, Höhe, Tiefe, Farbe als 0xrrggbb
const CELL = 70, FAR = 420; // Meter

/** Einheitskörper, Reihenfolge wie in tools/landmarks.py: Kasten, Rundstab, Laub, Ring, Spitzdach. */
const SHAPES = [
  new THREE.BoxGeometry(1, 1, 1), new THREE.CylinderGeometry(0.5, 0.5, 1, 7), leafBall(5, 0, [0, 0, 0], [0.52, 0.52, 0.52]),
  new THREE.TorusGeometry(0.46, 0.04, 6, 22), new THREE.ConeGeometry(Math.SQRT1_2, 1, 4, 1, true).rotateY(Math.PI / 4),
].map((g) => (g.index ? g.toNonIndexed() : g).attributes.position.array);
const LEAFY = 2;

const FONT = "'Trebuchet MS', system-ui, sans-serif";
/** Schreibt Zeilen so groß wie möglich in ein Feld. */
function lines(c, text, x, y, w, h, weight = 700, font = FONT) {
  const rows = text.split("|");
  let size = (h / rows.length) * 1.02;
  do c.font = `${weight} ${(size -= 2)}px ${font}`; while (Math.max(...rows.map((r) => c.measureText(r).width)) > w && size > 8);
  c.textAlign = "center";
  c.textBaseline = "middle";
  rows.forEach((row, i) => c.fillText(row, x + w / 2, y + (h * (i + 0.5)) / rows.length + size * 0.06));
}

const SIGNS = {
  letters: (c, w, h, text) => { // einzelne Metallbuchstaben ohne Tafel
    c.letterSpacing = "7px";
    c.fillStyle = "#55595f";
    lines(c, text, 4, 0, w - 8, h * 1.12);
    c.letterSpacing = "0px";
  },
  number: (c, w, h, text) => {
    c.fillStyle = "#fffaf0";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#2f5fa8";
    c.fillRect(w * 0.06, h * 0.06, w * 0.88, h * 0.88);
    c.fillStyle = "#fffaf0";
    lines(c, text, w * 0.14, h * 0.14, w * 0.72, h * 0.72);
  },
  shield: (c, w, h, text) => {
    c.fillStyle = "#3d3a44";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#fff6e4";
    c.fillRect(14, 14, w - 28, h - 28);
    grapes(c, w / 2, h * 0.24, h * 0.055);
    c.fillStyle = "#3a5a34";
    lines(c, text, 34, h * 0.42, w - 68, h * 0.46);
  },
  banner: (c, w, h, text) => {
    c.fillStyle = "#2a4f8c";
    c.fillRect(0, 0, w, h);
    for (const [shift, color] of [[0, "#f2d24a"], [h * 0.09, "#8cb84a"]]) {
      c.fillStyle = color;
      c.beginPath();
      c.moveTo(0, h * 0.8 + shift);
      c.bezierCurveTo(w * 0.35, h * 0.5 + shift, w * 0.6, h * 1.08 + shift, w, h * 0.68 + shift);
      c.lineTo(w, h * 0.78 + shift);
      c.bezierCurveTo(w * 0.6, h * 1.18 + shift, w * 0.35, h * 0.6 + shift, 0, h * 0.9 + shift);
      c.fill();
    }
    c.fillStyle = "#fffaf0";
    lines(c, text, w * 0.08, h * 0.08, w * 0.84, h * 0.56);
  },
  play: (c, w, h, text) => {
    c.fillStyle = "#fffaf0";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#4f8a4c";
    c.fillRect(10, 10, w - 20, h - 20);
    c.fillStyle = "#fffaf0";
    lines(c, text, 30, h * 0.12, w - 60, h * 0.76);
  },
  inn: (c, w, h, text) => {
    c.fillStyle = "#8a6248";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#fffaf0";
    c.fillRect(8, 8, w - 16, h - 16);
    grapes(c, w * 0.13, h * 0.36, h * 0.07);
    c.fillStyle = "#7a2f38";
    lines(c, text, w * 0.24, h * 0.08, w * 0.7, h * 0.86, "italic 700", "Georgia, 'Times New Roman', serif");
  },
};
function grapes(c, x, y, r) {
  c.fillStyle = "#6d9a48";
  c.beginPath();
  c.ellipse(x + r, y - r * 2, r * 2, r * 1.1, -0.5, 0, 7);
  c.fill();
  c.fillStyle = "#6a3f86";
  [3, 2, 1].forEach((count, row) => {
    for (let i = 0; i < count; i++) {
      c.beginPath();
      c.arc(x + (i - (count - 1) / 2) * r * 1.9, y + row * r * 1.65, r, 0, 7);
      c.fill();
    }
  });
}

/** Alle Schilder in einem Bild und einem Netz. */
function addPlates(scene, signs) {
  const W = 512, heights = signs.map(([, , , , , , w, h]) => Math.round((W * h) / w)), total = heights.reduce((a, b) => a + b + 4, 0);
  const map = paint(W, total, (c) => {
    let y = 0;
    signs.forEach(([kind, text], i) => {
      c.save();
      c.translate(0, y);
      c.beginPath();
      c.rect(0, 0, W, heights[i]);
      c.clip();
      SIGNS[kind](c, W, heights[i], text);
      c.restore();
      y += heights[i] + 4;
    });
  });
  const position = [], normal = [], uv = [];
  let top = 0;
  signs.forEach(([, , x, y, z, turn, w, h], i) => {
    const cos = Math.cos(turn), sin = Math.sin(turn), v1 = 1 - (top + 0.5) / total, v0 = 1 - (top + heights[i] - 0.5) / total;
    top += heights[i] + 4;
    for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) {
      position.push(x + (cos * s * w) / 2, y + (t * h) / 2, z - (sin * s * w) / 2);
      normal.push(sin, 0, cos);
      uv.push(s < 0 ? 0.002 : 0.998, t < 0 ? v0 : v1);
    }
  });
  const g = new THREE.BufferGeometry();
  for (const [name, list, size] of [["position", position, 3], ["normal", normal, 3], ["uv", uv, 2]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, size));
  const mesh = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map, alphaTest: 0.4, alphaToCoverage: true, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }));
  mesh.receiveShadow = true;
  scene.add(mesh);
}

/** Zeichnet alles aus landmarks.bin und landmarks.json. Liefert die Hindernisse [x, z, Radius]. */
export function addLandmarks(scene, culling, parts, { signs, solids }) {
  const cells = new Map(), m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, "YXZ"), at = new THREE.Vector3(), size = new THREE.Vector3();
  for (let i = 0; i < parts.length; i += FIELDS) {
    const key = `${Math.floor(parts[i + 1] / CELL)},${Math.floor(parts[i + 3] / CELL)}`;
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push(i);
  }
  const material = painted({ vertexColors: true, flatShading: true }, {
    color: /* glsl */ `
      vec3 nrm = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
      vec2 q = abs(nrm.y) > 0.7 ? vWorld.xz : vec2(dot(vWorld.xz, normalize(vec2(-nrm.z, nrm.x))), vWorld.y);
      diffuseColor.rgb *= mix(0.95, 1.04, smoothstep(0.4, 0.6, texture2D(uNoise, q / 3.1).b));`,
  });
  const color = new THREE.Color(), corner = new THREE.Vector3();
  for (const [key, list] of cells) {
    const count = list.reduce((sum, i) => sum + SHAPES[parts[i]].length, 0), position = new Float32Array(count), tint = new Float32Array(count);
    let k = 0;
    for (const i of list) {
      const [shape, x, y, z, turn, roll, w, h, d, hex] = parts.subarray(i, i + FIELDS), body = SHAPES[shape];
      m.compose(at.set(x, y, z), q.setFromEuler(e.set(0, turn, roll)), size.set(w, h, d));
      color.setHex(hex);
      for (let j = 0; j < body.length; j += 3, k += 3) {
        const light = shape === LEAFY ? 0.86 + 0.3 * body[j + 1] : 1; // Laub ist unten dunkler
        corner.set(body[j], body[j + 1], body[j + 2]).applyMatrix4(m).toArray(position, k);
        tint.set([color.r * light, color.g * light, color.b * light], k);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(position, 3));
    g.setAttribute("color", new THREE.BufferAttribute(tint, 3));
    g.computeVertexNormals();
    const [cx, cz] = key.split(",").map((v) => (Number(v) + 0.5) * CELL);
    const mesh = culling.add(new THREE.Mesh(g, material), cx, cz, FAR);
    mesh.castShadow = mesh.receiveShadow = true;
    scene.add(mesh);
  }
  if (signs.length) addPlates(scene, signs);
  return solids;
}
