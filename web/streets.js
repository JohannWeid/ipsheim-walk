import * as THREE from "three";
import { paint } from "./facades.js";

const SIGN_HEIGHT = 0.3; // Meter, wie in tools/streets.py

/** Hängt die Straßenschilder an die Hauswände. */
export function addSigns(scene, streets) {
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  const at = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  for (const { name, signs } of streets) {
    if (!signs.length) continue;
    const width = signs[0][4], px = 96;
    const texture = paint(Math.round((width / SIGN_HEIGHT) * px), px, (c, w, h) => {
      c.fillStyle = "#f2f2ee";
      c.fillRect(0, 0, w, h);
      c.fillStyle = "#1f3f7d";
      c.fillRect(4, 4, w - 8, h - 8);
      c.fillStyle = "#f2f2ee";
      c.font = "600 50px system-ui, sans-serif";
      c.textAlign = "center";
      c.textBaseline = "middle";
      c.fillText(name, w / 2, h / 2 + 2, w - 28);
    });
    const mesh = new THREE.InstancedMesh(
      new THREE.PlaneGeometry(width, SIGN_HEIGHT).translate(0, 0, 0.05),
      new THREE.MeshLambertMaterial({ map: texture, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }),
      signs.length,
    );
    signs.forEach(([x, y, z, angle], n) => mesh.setMatrixAt(n, m.compose(at.set(x, y, z), q.setFromAxisAngle(up, angle), one)));
    mesh.computeBoundingSphere();
    scene.add(mesh);
  }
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
