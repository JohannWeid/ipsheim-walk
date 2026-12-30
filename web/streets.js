import * as THREE from "three";
import { paint } from "./facades.js";

const SIGN_HEIGHT = 0.3; // Meter, wie in tools/streets.py

/** Hängt die Straßenschilder an die Hauswände: alle Namen in einem Bild, alle Schilder in einem Netz. */
export function addSigns(scene, streets) {
  const PX = 64, WIDE = 2048, named = streets.filter(({ signs }) => signs.length);
  let left = 0, top = 0;
  const spots = named.map(({ name, signs }) => {
    const w = Math.min(WIDE, Math.round((signs[0][4] / SIGN_HEIGHT) * PX));
    if (left + w > WIDE) [left, top] = [0, top + PX];
    const spot = { name, signs, w, x: left, y: top };
    left += w;
    return spot;
  });
  if (!spots.length) return;
  const high = 2 ** Math.ceil(Math.log2(top + PX));
  const map = paint(WIDE, high, (c) => {
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.font = "700 34px 'Trebuchet MS', system-ui, sans-serif";
    for (const { name, w, x, y } of spots) {
      c.fillStyle = "#fff8ea";
      c.fillRect(x, y, w, PX);
      c.fillStyle = "#2f5f93";
      c.fillRect(x + 4, y + 4, w - 8, PX - 8);
      c.fillStyle = "#fff8ea";
      c.fillText(name, x + w / 2, y + PX / 2 + 2, w - 20);
    }
  });
  const position = [], normal = [], uv = [], index = [];
  for (const { signs, w, x: px, y: py } of spots) for (const [x, y, z, angle, width] of signs) {
    const cos = Math.cos(angle), sin = Math.sin(angle), at = position.length / 3;
    for (const [r, u] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      position.push(x + (cos * r * width) / 2 + sin * 0.06, y + (u * SIGN_HEIGHT) / 2, z - (sin * r * width) / 2 + cos * 0.06);
      normal.push(sin, 0, cos);
      uv.push((px + (r > 0 ? w - 1 : 1)) / WIDE, 1 - (py + (u > 0 ? 1 : PX - 1)) / high);
    }
    index.push(at, at + 1, at + 2, at, at + 2, at + 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  scene.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 })));
}

/** Liefert eine Funktion (x, z) -> Name der Straße, zu der die nächsten Häuser gehören ("" weit draußen). */
export function streetFinder(streets) {
  const houses = streets.flatMap(({ name, houses }) => houses.map(([x, z]) => ({ name, x, z })));
  let current = "";
  return (x, z) => {
    const near = houses.map((h) => ({ name: h.name, d: Math.hypot(h.x - x, h.z - z) }))
      .filter((h) => h.d < 60).sort((a, b) => a.d - b.d).slice(0, 5);
    const score = {};
    for (const { name, d } of near) score[name] = (score[name] ?? 0) + (name === current ? 1.3 : 1) / (d + 5);
    current = Object.keys(score).sort((a, b) => score[b] - score[a])[0] ?? "";
    return current;
  };
}
