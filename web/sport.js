// Sportgelände: Beläge und Linien als Flächen knapp über dem Boden, dazu die Banden mit Werbung. Lage und Maße kommen aus tools/sport.py.
import * as THREE from "three";
import { paint } from "./facades.js";
import { PAVERS } from "./ground.js";
import { painted, splitTriangles } from "./style.js";

const TONES = [0xc0604c, 0xded4c2, 0xecd6a4, 0xccc4b8, 0xffffff, 0xf6f2e8, 0xf2d070, 0x9c948c]; // Tartan, Platten, Sand, Parkbucht, graues Pflaster, weiße und gelbe Linien, Trennreihe, wie in tools/sport.py
const PAVER = 4, LINES = 5; // das Pflaster zeichnet der Shader, ab LINES sind es Linien
const HIGH = 0.9, LOW = 0.06, THICK = 0.07; // Ober- und Unterkante der Banden, Stärke

// Alles erfunden: keine echten Firmen
const SLOGANS = [
  ["Bratwurst Fritz", "#c65a3e", "#fff6e4"], ["Low-Poly-Bau", "#2f5f93", "#ffffff"], ["Auf geht's, Ipsheim!", "#fff6e4", "#c65a3e"], ["Dreieck & Söhne", "#f2c14f", "#4a3a34"],
  ["Brezn & Bits", "#7a4a2c", "#ffe7b0"], ["Bierpong heute 19 Uhr", "#db4438", "#ffffff"], ["Polygon-Reifen", "#3d3a44", "#ffd23e"], ["Radio Dreieck", "#5b8fb8", "#ffffff"],
  ["Zum müden Elfer", "#fffaf0", "#4f8f4a"], ["Heute Kerwa!", "#4f8f4a", "#fff6e4"], ["Voxel-Solar", "#ffd15c", "#2f5f93"], ["Mei Haxn!", "#fffaf0", "#7a3f22"],
];

/** Tafeln aneinander, alle in einem Netz und einem Bild. Hinten sieht man Rahmen und Pfosten. */
function addBoards(scene, culling, boards) {
  const W = 512, H = 144, ROWS = SLOGANS.length + 1, map = paint(W, ROWS * H, (c) => {
    c.textAlign = "center";
    c.textBaseline = "middle";
    SLOGANS.forEach(([text, back, front], i) => {
      c.fillStyle = back;
      c.fillRect(0, i * H, W, H);
      c.strokeStyle = front;
      c.lineWidth = 5;
      c.strokeRect(10, i * H + 10, W - 20, H - 20);
      c.fillStyle = front;
      let size = 68;
      do c.font = `700 ${(size -= 2)}px 'Trebuchet MS', system-ui, sans-serif`; while (c.measureText(text).width > W - 60);
      c.fillText(text, W / 2, (i + 0.5) * H + 3);
    });
    const back = SLOGANS.length * H;
    c.fillStyle = "#fff3e0";
    c.fillRect(0, back, W, H);
    c.fillStyle = "#b8aca4";
    for (const y of [0, H - 12]) c.fillRect(0, back + y, W, 12);
    for (const x of [0, W / 2 - 9, W - 14]) c.fillRect(x, back, x === 0 || x > W / 2 ? 14 : 18, H);
  });
  const position = [], uv = [], plain = 1 - (SLOGANS.length + 0.04) / ROWS;
  boards.forEach(([x, y, z, angle, length, rise], n) => {
    const cos = Math.cos(angle), sin = Math.sin(angle), row = (n * 5) % SLOGANS.length, half = length / 2 - 0.02;
    const at = (side, up, front) => [x + cos * side * half + sin * front, y + (side * rise) / 2 + up, z - sin * side * half + cos * front];
    const face = (corners, line) => { // line: Zeile im Bild, ohne Angabe einfarbig wie der Rahmen
      const low = 1 - (line + 0.97) / ROWS, high = 1 - (line + 0.03) / ROWS;
      const spots = line === undefined ? Array(4).fill([0.5, plain]) : [[0.004, low], [0.996, low], [0.996, high], [0.004, high]];
      for (const i of [0, 1, 2, 0, 2, 3]) {
        position.push(...corners[i]);
        uv.push(...spots[i]);
      }
    };
    const t = THICK / 2;
    face([at(-1, LOW, t), at(1, LOW, t), at(1, HIGH, t), at(-1, HIGH, t)], row);
    face([at(1, LOW, -t), at(-1, LOW, -t), at(-1, HIGH, -t), at(1, HIGH, -t)], SLOGANS.length);
    face([at(-1, HIGH, t), at(1, HIGH, t), at(1, HIGH, -t), at(-1, HIGH, -t)]);
    face([at(1, LOW, t), at(1, LOW, -t), at(1, HIGH, -t), at(1, HIGH, t)]);
    face([at(-1, LOW, -t), at(-1, LOW, t), at(-1, HIGH, t), at(-1, HIGH, -t)]);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.computeVertexNormals();
  g.computeBoundingSphere();
  const { center } = g.boundingSphere, mesh = culling.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map })), center.x, center.z, 420);
  mesh.castShadow = mesh.receiveShadow = true;
  scene.add(mesh);
}

/** Liefert die Banden als Hindernisse [x, z, Radius]. */
export function addSport(scene, culling, courts, { boards }) {
  const color = TONES.map((hex) => new THREE.Color(hex).toArray()), floor = [[], [], []], tint = [[], [], []];
  for (let i = 0; i < courts.length; i += 4) {
    const tone = courts[i + 3], kind = tone === PAVER ? 2 : tone < LINES ? 0 : 1;
    floor[kind].push(courts[i], courts[i + 1], courts[i + 2]);
    tint[kind].push(...color[tone]);
  }
  floor.forEach((position, kind) => {
    if (!position.length) return;
    // Linien liegen auf dem Belag, der Belag auf dem Gelände: der Versatz hält sie auch in der Ferne auseinander
    const lift = kind === 1 ? -5 : -2, material = painted({ vertexColors: true, polygonOffset: true, polygonOffsetFactor: lift, polygonOffsetUnits: lift }, {
      head: kind === 2 ? PAVERS : "",
      color: kind === 2 ? "diffuseColor.rgb = pavers(vWorld.xz, vec2(0.3, 0.2), PAVER_TONE, clamp(max(length(dFdx(vWorld.xz)), length(dFdy(vWorld.xz))) * 0.75, 0.015, 3.0));"
        : kind ? "diffuseColor.rgb *= mix(0.86, 1.0, smoothstep(0.35, 0.45, texture2D(uNoise, vWorld.xz / 6.0).a));"
        : `diffuseColor.rgb *= (0.9 + 0.2 * smoothstep(0.35, 0.65, texture2D(uNoise, vWorld.xz / 23.0).g)) * (0.9 + 0.16 * texture2D(uPattern, vWorld.xz / 4.0).b);`,
    });
    for (const { geometry, x, z } of splitTriangles({ position: [new Float32Array(position), 3], color: [new Float32Array(tint[kind]), 3] }, 80)) {
      geometry.attributes.normal.array.forEach((_, i, normals) => (normals[i] = i % 3 === 1 ? 1 : 0)); // glatt beleuchtet, ohne Dreiecke zu zeigen
      const mesh = culling.add(new THREE.Mesh(geometry, material), x, z, 340);
      mesh.receiveShadow = true;
      scene.add(mesh);
    }
  });
  if (boards.length) addBoards(scene, culling, boards);
  return boards.flatMap(([x, , z, angle, length]) => {
    const count = Math.ceil(length / 0.35);
    return Array.from({ length: count + 1 }, (_, k) => [x + Math.cos(angle) * (k / count - 0.5) * length, z - Math.sin(angle) * (k / count - 0.5) * length, 0.12]);
  });
}
