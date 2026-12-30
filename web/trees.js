import * as THREE from "three";

const FIELDS = 8; // x, y, z, Höhe, Kronenradius, Rot, Grün, Blau
const CHUNK = 150; // Meter; je Feld eigene Instanzen, damit Unsichtbares nicht gezeichnet wird
const SHAPES = 4;

// fester Pseudozufall, damit jeder Baum bei jedem Laden gleich aussieht
const hash = (n) => {
  const s = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return s - Math.floor(s);
};

/** Knubbelige Einheitskrone (Radius rund 1), unten dunkler als oben. */
function crownGeometry(seed) {
  const g = new THREE.IcosahedronGeometry(1, 4);
  const pos = g.attributes.position, p = new THREE.Vector3(), color = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i).normalize();
    const bumps = Math.sin(5.1 * p.x + seed * 2.3) * Math.sin(4.3 * p.y + seed * 1.7) * Math.sin(4.7 * p.z + seed * 3.1);
    const fine = Math.sin(13 * p.x + seed) * Math.sin(12 * p.y + seed * 4.1) + Math.sin(14 * p.z + seed * 5.3) * Math.sin(11 * p.x + 9 * p.y);
    p.multiplyScalar(0.95 + 0.14 * bumps + 0.055 * fine);
    pos.setXYZ(i, p.x, p.y, p.z);
    const face = hash(Math.floor(i / 3) + seed * 1000); // je Dreieck ein anderer Ton, wirkt wie Laub
    color.fill(0.55 + 0.35 * (p.y * 0.5 + 0.5) + 0.25 * face, i * 3, i * 3 + 3);
  }
  g.setAttribute("color", new THREE.BufferAttribute(color, 3));
  g.deleteAttribute("uv");
  g.computeVertexNormals();
  return g;
}

/** Zeichnet alle Bäume und liefert ihre Stämme als [x, z, Radius] für die Kollision. */
export function addTrees(scene, data) {
  const crowns = Array.from({ length: SHAPES }, (_, i) => crownGeometry(i + 1));
  const trunk = new THREE.CylinderGeometry(0.65, 1, 1, 6, 1, true).translate(0, 0.5, 0);
  const leafMaterial = new THREE.MeshLambertMaterial({ vertexColors: true });
  const barkMaterial = new THREE.MeshLambertMaterial({ color: 0x6b5a48 });

  const chunks = new Map(), trunks = [];
  for (let i = 0; i < data.length / FIELDS; i++) {
    const x = data[i * FIELDS], z = data[i * FIELDS + 2];
    const key = `${Math.floor(x / CHUNK)},${Math.floor(z / CHUNK)}`;
    if (!chunks.has(key)) chunks.set(key, { all: [], shapes: Array.from({ length: SHAPES }, () => []) });
    const chunk = chunks.get(key);
    chunk.all.push(i);
    chunk.shapes[Math.floor(hash(i) * SHAPES)].push(i);
  }

  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  const at = new THREE.Vector3(), scale = new THREE.Vector3(), color = new THREE.Color(), hsl = {};
  const tree = (i) => {
    const [x, y, z, height, radius, r, g, b] = data.subarray(i * FIELDS, (i + 1) * FIELDS);
    // Bäume haben einen freien Stamm, Büsche und breite Hecken sind bis fast zum Boden belaubt
    const free = height < 4.5 ? height * 0.12 : Math.min(height * 0.28, 4.5);
    const base = Math.max(height * 0.08, Math.min(free, height - 1.5 * radius));
    return { x, y, z, height, radius, r, g, b, base, thick: Math.min(0.4, Math.max(0.07, height * 0.02)) };
  };
  const instances = (geometry, material, ids, place) => {
    if (!ids.length) return;
    const mesh = new THREE.InstancedMesh(geometry, material, ids.length);
    ids.forEach((id, n) => place(mesh, n, tree(id), id));
    mesh.computeBoundingSphere();
    scene.add(mesh);
  };

  for (const { all, shapes } of chunks.values()) {
    instances(trunk, barkMaterial, all, (mesh, n, t) => {
      at.set(t.x, t.y - 0.3, t.z);
      scale.set(t.thick, 0.3 + t.base + (t.height - t.base) * 0.4, t.thick);
      mesh.setMatrixAt(n, m.compose(at, q.identity(), scale));
      trunks.push([t.x, t.z, t.thick]);
    });
    shapes.forEach((ids, shape) => instances(crowns[shape], leafMaterial, ids, (mesh, n, t, id) => {
      const half = (t.height - t.base) / 2;
      at.set(t.x, t.y + t.base + half, t.z);
      scale.set(t.radius * 1.1, half, t.radius * 1.1);
      mesh.setMatrixAt(n, m.compose(at, q.setFromAxisAngle(up, hash(id + 0.5) * Math.PI * 2), scale));
      // Farbe aus dem Luftbild, das durch Dunst und Schatten blass ist
      color.setRGB(t.r / 255, t.g / 255, t.b / 255, THREE.SRGBColorSpace).getHSL(hsl, THREE.SRGBColorSpace);
      color.setHSL(hsl.h, Math.min(1, hsl.s * 2), hsl.l * 1.2, THREE.SRGBColorSpace);
      mesh.setColorAt(n, color);
    }));
  }
  return trunks;
}
