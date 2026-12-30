import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Swarm, painted, randomizer, sway } from "./style.js";

const FIELDS = 8; // x, y, z, Höhe, Kronenradius, Rot, Grün, Blau
const CHUNK = 250; // Meter; je Feld eigene Instanzen, damit Unsichtbares nicht gezeichnet wird
const NEAR = 120; // bis hierher die detaillierte Krone

// fester Pseudozufall, damit jeder Baum bei jedem Laden gleich aussieht
const hash = (n) => {
  const s = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return s - Math.floor(s);
};

/** Kantiger Laubball mit Farbverlauf: unten kühl und dunkel, oben warm und hell. */
export function leafBall(seed, detail, [cx, cy, cz] = [0, 0, 0], [rx, ry, rz] = [1, 1, 1]) {
  const random = randomizer(seed * 97 + 5), g = new THREE.IcosahedronGeometry(1, detail), pos = g.attributes.position, seen = new Map();
  for (let i = 0; i < pos.count; i++) { // gleiche Ecken gleich verschieben, damit nichts aufreißt
    const key = `${pos.getX(i).toFixed(3)},${pos.getY(i).toFixed(3)},${pos.getZ(i).toFixed(3)}`;
    if (!seen.has(key)) seen.set(key, 0.86 + random() * 0.24);
    const k = seen.get(key);
    pos.setXYZ(i, cx + pos.getX(i) * k * rx, cy + pos.getY(i) * k * ry, cz + pos.getZ(i) * k * rz);
  }
  g.deleteAttribute("uv");
  return g;
}

function shaded(geometry) {
  const g = geometry.index ? geometry.toNonIndexed() : geometry, pos = g.attributes.position, color = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i += 3) {
    const y = (pos.getY(i) + pos.getY(i + 1) + pos.getY(i + 2)) / 3, up = Math.max(0, Math.min(1, y * 0.5 + 0.5)), tone = hash(i + 0.3) * 0.08;
    for (let k = 0; k < 3; k++) color.set([0.5 + 0.56 * up + tone, 0.56 + 0.47 * up + tone, 0.72 + 0.12 * up + tone], (i + k) * 3);
  }
  g.setAttribute("color", new THREE.BufferAttribute(color, 3));
  g.computeVertexNormals();
  return g;
}

/** Einheitskronen (Radius rund 1): Wolke, Kugel, Ei und Schirm. */
function crowns() {
  const cluster = (balls) => shaded(mergeGeometries(balls.map(([c, r], i) => leafBall(i + balls.length * 7, 1, c, r))));
  return [
    cluster([[[0, 0.1, 0], [0.78, 0.88, 0.78]], [[0.45, -0.3, 0.2], [0.56, 0.52, 0.56]], [[-0.42, -0.2, 0.32], [0.55, 0.55, 0.55]], [[-0.05, -0.28, -0.5], [0.52, 0.5, 0.52]]]),
    cluster([[[0, 0, 0], [0.96, 0.98, 0.96]], [[0.4, 0.42, 0.3], [0.48, 0.42, 0.48]]]),
    cluster([[[0, -0.3, 0], [0.92, 0.68, 0.92]], [[0.05, 0.36, 0], [0.64, 0.64, 0.64]]]),
    cluster([[[0, 0.3, 0], [0.72, 0.68, 0.72]], [[0.5, -0.1, -0.15], [0.52, 0.5, 0.52]], [[-0.36, -0.15, -0.4], [0.58, 0.55, 0.58]], [[-0.12, -0.3, 0.5], [0.54, 0.5, 0.54]]]),
  ];
}

/** Zeichnet alle Bäume. Liefert die Stämme als [x, z, Radius] für die Kollision und die Schwärme, die dem Spieler folgen. */
export function addTrees(scene, data) {
  // beide Fassungen eines Baums liegen im Speicher, der Shader lässt je nach Entfernung eine davon verschwinden
  const leaves = (near) => painted({ vertexColors: true }, {
    vertexHead: "uniform float uTime;",
    vertex: `if ((distance(instanceMatrix[3].xz, cameraPosition.xz) < ${NEAR}.0) != ${near}) transformed *= 0.0;${near ? sway(0.03) : ""}`,
    color: `diffuseColor.rgb *= mix(0.92, 1.06, smoothstep(0.45, 0.55, texture2D(uNoise, vWorld.xz / 23.0 + vWorld.y / 31.0).b));`,
  });
  const close = leaves(true), distant = leaves(false), simple = shaded(leafBall(3, 1));
  const swarms = crowns().map((shape) => new Swarm(scene, shape, close, NEAR + 1, { shadow: true, tinted: true }));
  const trunk = new THREE.CylinderGeometry(0.6, 1, 1, 6, 1, true).translate(0, 0.5, 0);
  const bark = new THREE.MeshLambertMaterial({ color: 0x8a6650, flatShading: true });
  const trunkSwarm = new Swarm(scene, trunk, bark, 260, { shadow: true });
  swarms.push(trunkSwarm);

  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  const at = new THREE.Vector3(), scale = new THREE.Vector3(), hsl = {}, chunks = new Map(), trunks = [];
  for (let i = 0; i < data.length / FIELDS; i++) {
    const [x, y, z, height, radius, r, g, b] = data.subarray(i * FIELDS, (i + 1) * FIELDS);
    // Bäume haben einen freien Stamm, Büsche und breite Hecken sind bis fast zum Boden belaubt
    const free = height < 4.5 ? height * 0.14 : Math.min(height * 0.3, 4.5);
    const base = Math.max(height * 0.08, Math.min(free, height - 1.5 * radius)), half = (height - base) / 2;
    const thick = Math.min(0.42, Math.max(0.08, height * 0.024));
    trunkSwarm.add(m.compose(at.set(x, y - 0.3, z), q.identity(), scale.set(thick, 0.3 + base + half * 0.8, thick)));
    trunks.push([x, z, thick]);

    // Farbton aus dem Luftbild, Sättigung und Helligkeit aus der Palette des Spiels
    const color = new THREE.Color().setRGB(r / 255, g / 255, b / 255, THREE.SRGBColorSpace);
    color.getHSL(hsl, THREE.SRGBColorSpace);
    const hue = Math.max(0.17, Math.min(0.33, hsl.h * 0.75 + 0.035)) + (hash(i + 0.1) - 0.5) * 0.035;
    color.setHSL(hue, 0.4 + hash(i + 0.2) * 0.12, Math.max(0.42, Math.min(0.56, 0.36 + hsl.l * 0.4)) + (hash(i + 0.7) - 0.5) * 0.05, THREE.SRGBColorSpace);
    m.compose(at.set(x, y + base + half, z), q.setFromAxisAngle(up, hash(i + 0.5) * Math.PI * 2), scale.set(radius * 1.12, half, radius * 1.12));
    swarms[Math.floor(hash(i) * (swarms.length - 1))].add(m, color);
    const key = `${Math.floor(x / CHUNK)},${Math.floor(z / CHUNK)}`;
    if (!chunks.has(key)) chunks.set(key, []);
    chunks.get(key).push([m.clone(), color]);
  }
  for (const list of chunks.values()) {
    const mesh = new THREE.InstancedMesh(simple, distant, list.length);
    list.forEach(([matrix, color], n) => {
      mesh.setMatrixAt(n, matrix);
      mesh.setColorAt(n, color);
    });
    mesh.computeBoundingSphere();
    scene.add(mesh);
  }
  return { trunks, swarms };
}
