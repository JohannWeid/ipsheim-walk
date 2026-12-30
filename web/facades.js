import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const FIELDS = 10; // x, y, z (Mitte), Drehung, Breite, Höhe, Art, Rot, Grün, Blau
const CHUNK = 250; // Meter

export function paint(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

function glass(c, x, y, w, h) {
  const g = c.createLinearGradient(x, y, x + w * 0.4, y + h);
  g.addColorStop(0, "#8fa5b5");
  g.addColorStop(0.45, "#4d5e6b");
  g.addColorStop(1, "#2c363e");
  c.fillStyle = g;
  c.fillRect(x, y, w, h);
}

const house = (curtain) => (c, w, h) => {
  c.fillStyle = "#e9e6de"; // Fasche und Rahmen
  c.fillRect(0, 0, w, h);
  c.fillStyle = "#8d8a83"; // Schattenfuge
  c.fillRect(11, 11, w - 22, h - 22);
  c.fillStyle = "#f7f6f2";
  c.fillRect(14, 14, w - 28, h - 28);
  for (const x of [22, w / 2 + 4]) {
    glass(c, x, 22, w / 2 - 26, h - 44);
    if (curtain) {
      c.fillStyle = "rgba(240,238,230,.62)";
      c.fillRect(x, 22, w / 2 - 26, h * 0.34);
      c.fillRect(x < w / 2 ? x : x + w / 2 - 40, 22, 14, h - 44);
    }
  }
};

const planks = (c, w, h, count) => {
  for (let i = 0; i < count; i++) {
    const tone = 215 + ((i * 37) % 5) * 8;
    c.fillStyle = `rgb(${tone},${tone},${tone})`;
    c.fillRect((i * w) / count, 0, w / count, h);
    c.fillStyle = "#8a8a8a";
    c.fillRect((i * w) / count, 0, 2, h);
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

const TEXTURES = {
  window: () => paint(128, 160, house(false)),
  curtain: () => paint(128, 160, house(true)),
  shutter: () => paint(64, 160, (c, w, h) => {
    c.fillStyle = "#e6e6e6";
    c.fillRect(0, 0, w, h);
    for (let y = 12; y < h - 12; y += 8) {
      if (Math.abs(y - h / 2) < 6) continue;
      c.fillStyle = "#8f8f8f";
      c.fillRect(9, y, w - 18, 3);
    }
  }),
  small: () => paint(128, 96, (c, w, h) => {
    c.fillStyle = "#a39d92";
    c.fillRect(0, 0, w, h);
    for (const x of [10, w / 2 + 4]) glass(c, x, 10, w / 2 - 14, h - 20);
  }),
  door: () => paint(128, 256, (c, w, h) => {
    c.fillStyle = "#ffffff";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#6f6f6f";
    c.fillRect(9, 9, w - 18, h - 9);
    c.fillStyle = "#dedede";
    c.fillRect(13, 13, w - 26, h - 13);
    glass(c, 34, 32, w - 68, 74);
    c.fillStyle = "#b3b3b3";
    c.fillRect(30, 128, w - 60, 46);
    c.fillRect(30, 188, w - 60, 46);
    c.fillStyle = "#f4f4f4";
    c.fillRect(w - 28, 132, 7, 18);
  }),
  garage: () => paint(256, 192, (c, w, h) => {
    c.fillStyle = "#9c9c9c";
    c.fillRect(0, 0, w, h);
    for (let i = 0; i < 5; i++) {
      c.fillStyle = "#f0f0f0";
      c.fillRect(6, 6 + (i * (h - 6)) / 5, w - 12, (h - 6) / 5 - 3);
    }
  }),
  gate: () => paint(256, 256, (c, w, h) => {
    planks(c, w, h, 14);
    c.fillStyle = "#b4b4b4";
    for (const y of [30, h - 56]) c.fillRect(0, y, w, 20);
    c.fillStyle = "#4c4c4c";
    c.fillRect(w / 2 - 2, 0, 5, h);
    c.fillRect(0, 0, w, 5);
  }),
  arched: () => paint(128, 320, (c, w, h) => {
    arch(c, w, h);
    c.fillStyle = "#d8d0c0";
    c.fill();
    c.save();
    c.translate(12, 12);
    arch(c, w - 24, h - 24);
    c.clip();
    glass(c, 0, 0, w, h);
    c.fillStyle = "#3a4046";
    for (let x = 22; x < w; x += 26) c.fillRect(x, 0, 3, h);
    for (let y = 20; y < h; y += 30) c.fillRect(0, y, w, 3);
    c.restore();
  }),
  louver: () => paint(128, 224, (c, w, h) => {
    arch(c, w, h);
    c.fillStyle = "#cfc6b4";
    c.fill();
    c.save();
    c.translate(12, 12);
    arch(c, w - 24, h - 24);
    c.clip();
    c.fillStyle = "#2f2a26";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#6b6054";
    for (let y = 8; y < h; y += 18) c.fillRect(0, y, w, 9);
    c.restore();
  }),
};

const pane = (depth) => new THREE.PlaneGeometry(1, 1).translate(0, 0, depth);
/** Fensterbank: Kasten unter dem Fenster, gefärbt mit dem Eckpixel der Textur. */
function withSill(geometry) {
  const sill = new THREE.BoxGeometry(1.12, 0.04, 0.14).translate(0, -0.52, 0.07);
  sill.attributes.uv.array.fill(0.03);
  return mergeGeometries([geometry, sill]);
}
const board = () => new THREE.BoxGeometry(1, 1, 0.05).translate(0, 0, 0.03);

/** Zeichnet Fenster, Türen, Tore und Läden aus facades.bin. */
export function addFacades(scene, data) {
  // Reihenfolge wie in tools/facades.py; Fenster gibt es mit und ohne Vorhang
  const kinds = [["window", "curtain"], ["shutter"], ["small"], ["door"], ["garage"], ["gate"], ["arched"], ["louver"]];
  const geometry = {
    window: withSill(pane(0.03)), shutter: board(), small: pane(0.03), door: pane(0.04),
    garage: pane(0.03), gate: pane(0.04), arched: pane(0.04), louver: pane(0.04),
  };
  geometry.curtain = geometry.window;

  const groups = new Map();
  for (let i = 0; i < data.length / FIELDS; i++) {
    const o = i * FIELDS, variants = kinds[data[o + 6]];
    const name = variants[(i * 7919) % 11 < 5 ? variants.length - 1 : 0];
    const key = `${name},${Math.floor(data[o] / CHUNK)},${Math.floor(data[o + 2] / CHUNK)}`;
    if (!groups.has(key)) groups.set(key, { name, ids: [] });
    groups.get(key).ids.push(o);
  }

  const materials = {};
  const material = (name) => (materials[name] ??= new THREE.MeshLambertMaterial({
    map: TEXTURES[name](), alphaTest: name === "arched" || name === "louver" ? 0.5 : 0,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, // gegen Flimmern in der Ferne
  }));

  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  const at = new THREE.Vector3(), scale = new THREE.Vector3(), color = new THREE.Color();
  for (const { name, ids } of groups.values()) {
    const mesh = new THREE.InstancedMesh(geometry[name], material(name), ids.length);
    ids.forEach((o, n) => {
      const [x, y, z, angle, width, height, , r, g, b] = data.subarray(o, o + FIELDS);
      mesh.setMatrixAt(n, m.compose(at.set(x, y, z), q.setFromAxisAngle(up, angle), scale.set(width, height, 1)));
      mesh.setColorAt(n, color.setRGB(r / 255, g / 255, b / 255, THREE.SRGBColorSpace));
    });
    mesh.computeBoundingSphere();
    scene.add(mesh);
  }
}
