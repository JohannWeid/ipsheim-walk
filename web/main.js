import * as THREE from "three";
import { PointerLockControls } from "three/addons/controls/PointerLockControls.js";
import { addFacades } from "./facades.js";
import { createMap } from "./map.js";
import { addSigns } from "./streets.js";
import { addTrees } from "./trees.js";

const EYE = 1.7, RADIUS = 0.35, WALK = 1.6 * 2, RUN = 9;
const overlay = document.getElementById("overlay");

async function load(name, type) {
  const res = await fetch(`data/${name}`);
  if (!res.ok) throw new Error(`data/${name} fehlt. Erst "python tools/build.py" ausführen.`);
  return type === "json" ? res.json() : res.arrayBuffer();
}

async function main() {
  const meta = await load("meta.json", "json");
  const [terrainBuf, wallBuf, colorBuf, roofBuf, footprints, decks, streets, treeBuf, facadeBuf, groundTex] = await Promise.all([
    load("terrain.bin"), load("walls.bin"), load("wall_colors.bin"), load("roofs.bin"),
    load("footprints.json", "json"), load("decks.json", "json"), load("streets.json", "json"),
    load("trees.bin"), load("facades.bin"),
    new THREE.TextureLoader().loadAsync("data/ground.jpg"),
  ]);
  const heights = new Float32Array(terrainBuf);
  const { width: W, height: H, x0, z0, extent: [minX, minZ, maxX, maxZ] } = meta;

  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  document.body.appendChild(renderer.domElement);
  groundTex.colorSpace = THREE.SRGBColorSpace;
  groundTex.anisotropy = renderer.capabilities.getMaxAnisotropy();

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xbfd8ee);
  scene.fog = new THREE.Fog(0xbfd8ee, 300, 1400);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x887766, 1.6));
  const sun = new THREE.DirectionalLight(0xfff2dd, 1.4);
  sun.position.set(-1, 2, 1);
  scene.add(sun);

  // Luftbild-Koordinaten aus der Position (Draufsicht)
  const planarUV = (pos) => {
    const uv = new Float32Array((pos.length / 3) * 2);
    for (let i = 0, j = 0; i < pos.length; i += 3, j += 2) {
      uv[j] = (pos[i] - minX) / (maxX - minX);
      uv[j + 1] = 1 - (pos[i + 2] - minZ) / (maxZ - minZ);
    }
    return new THREE.BufferAttribute(uv, 2);
  };

  // Gelände: in der Darstellung jeder 2. Meter, zum Laufen das volle Raster
  const STEP = 2;
  const cols = Math.ceil((W - 1) / STEP) + 1, rows = Math.ceil((H - 1) / STEP) + 1;
  const tpos = new Float32Array(cols * rows * 3);
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const x = Math.min(c * STEP, W - 1), z = Math.min(r * STEP, H - 1);
    tpos.set([x0 + x, heights[z * W + x], z0 + z], (r * cols + c) * 3);
  }
  const index = [];
  for (let r = 0; r < rows - 1; r++) for (let c = 0; c < cols - 1; c++) {
    const a = r * cols + c, b = a + 1, d = a + cols, e = d + 1;
    index.push(a, d, b, b, d, e);
  }
  const terrain = new THREE.BufferGeometry();
  terrain.setAttribute("position", new THREE.BufferAttribute(tpos, 3));
  terrain.setAttribute("uv", planarUV(tpos));
  terrain.setIndex(index);
  terrain.computeVertexNormals();
  scene.add(new THREE.Mesh(terrain, new THREE.MeshLambertMaterial({ map: groundTex })));

  const mesh = (buffer, material, extra) => {
    const pos = new Float32Array(buffer);
    if (!pos.length) return;
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    extra(g, pos);
    g.computeVertexNormals();
    scene.add(new THREE.Mesh(g, material));
  };
  mesh(wallBuf, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }), (g) => {
    const c = new Uint8Array(colorBuf), linear = new Float32Array(c.length), col = new THREE.Color();
    for (let i = 0; i < c.length; i += 3) {
      col.setRGB(c[i] / 255, c[i + 1] / 255, c[i + 2] / 255, THREE.SRGBColorSpace).toArray(linear, i);
    }
    g.setAttribute("color", new THREE.BufferAttribute(linear, 3));
  });
  mesh(roofBuf, new THREE.MeshLambertMaterial({ map: groundTex, side: THREE.DoubleSide }),
    (g, pos) => g.setAttribute("uv", planarUV(pos)));
  addFacades(scene, new Float32Array(facadeBuf));
  addSigns(scene, streets);
  const trunks = addTrees(scene, new Float32Array(treeBuf));

  // Kollision: Gebäudegrundrisse in einem groben Gitter
  const CELL = 20, grid = new Map();
  for (const poly of footprints) {
    const xs = poly.map((p) => p[0]), zs = poly.map((p) => p[1]);
    for (let i = Math.floor((Math.min(...xs) - 1) / CELL); i <= Math.floor((Math.max(...xs) + 1) / CELL); i++)
      for (let j = Math.floor((Math.min(...zs) - 1) / CELL); j <= Math.floor((Math.max(...zs) + 1) / CELL); j++) {
        const key = `${i},${j}`;
        if (!grid.has(key)) grid.set(key, []);
        grid.get(key).push(poly);
      }
  }
  const trunkGrid = new Map(); // Stämme, je Zelle
  for (const t of trunks) {
    const key = `${Math.floor(t[0] / CELL)},${Math.floor(t[1] / CELL)}`;
    if (!trunkGrid.has(key)) trunkGrid.set(key, []);
    trunkGrid.get(key).push(t);
  }
  function blocked(x, z) {
    if (x < minX + 1 || x > maxX - 1 || z < minZ + 1 || z > maxZ - 1) return true;
    for (const poly of grid.get(`${Math.floor(x / CELL)},${Math.floor(z / CELL)}`) ?? []) {
      let inside = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const [ax, az] = poly[i], [bx, bz] = poly[j];
        if ((az > z) !== (bz > z) && x < ((bx - ax) * (z - az)) / (bz - az) + ax) inside = !inside;
        const dx = bx - ax, dz = bz - az;
        const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
        if (Math.hypot(x - ax - t * dx, z - az - t * dz) < RADIUS) return true;
      }
      if (inside) return true;
    }
    for (let i = Math.floor((x - 1) / CELL); i <= Math.floor((x + 1) / CELL); i++)
      for (let j = Math.floor((z - 1) / CELL); j <= Math.floor((z + 1) / CELL); j++)
        for (const [tx, tz, r] of trunkGrid.get(`${i},${j}`) ?? []) if (Math.hypot(x - tx, z - tz) < r + RADIUS) return true;
    return false;
  }
  // Lauffläche = Gelände, auf Brücken deren Fahrbahn
  const ground = heights.slice();
  for (const [cell, h] of decks) ground[cell] = Math.max(ground[cell], h);
  function heightAt(x, z) {
    const gx = Math.max(0, Math.min(W - 1.001, x - x0)), gz = Math.max(0, Math.min(H - 1.001, z - z0));
    const i = Math.floor(gx), j = Math.floor(gz), fx = gx - i, fz = gz - j;
    const at = (a, b) => ground[b * W + a];
    return (at(i, j) * (1 - fx) + at(i + 1, j) * fx) * (1 - fz) + (at(i, j + 1) * (1 - fx) + at(i + 1, j + 1) * fx) * fz;
  }

  const camera = new THREE.PerspectiveCamera(70, innerWidth / innerHeight, 0.1, 3000);
  // freien Startpunkt in der Nähe suchen
  let start = [0, 0];
  for (let r = 0; r < 200 && blocked(...start); r++) start = [Math.cos(r) * r * 0.5, Math.sin(r) * r * 0.5];
  camera.position.set(start[0], heightAt(...start) + EYE, start[1]);
  camera.rotation.set(0, Math.PI / 2, 0, "YXZ");

  const updateMap = createMap({ image: groundTex.image, extent: meta.extent, footprints, streets });

  const controls = new PointerLockControls(camera, renderer.domElement);
  overlay.innerHTML = "<div><h1>Ipsheim zu Fuß</h1>Klicken zum Starten<br>WASD = laufen, Shift = rennen, Maus = umsehen, M = Karte, Esc = Pause</div>";
  overlay.onclick = () => controls.lock();
  controls.addEventListener("lock", () => (overlay.style.display = "none"));
  controls.addEventListener("unlock", () => (overlay.style.display = "grid"));
  const keys = new Set();
  addEventListener("keydown", (e) => keys.add(e.code));
  addEventListener("keyup", (e) => keys.delete(e.code));
  addEventListener("blur", () => keys.clear());
  addEventListener("resize", () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });

  const clock = new THREE.Clock(), dir = new THREE.Vector3();
  renderer.setAnimationLoop(() => {
    const dt = Math.min(clock.getDelta(), 0.05);
    const f = keys.has("KeyW") - keys.has("KeyS"), s = keys.has("KeyD") - keys.has("KeyA");
    if (controls.isLocked && (f || s)) {
      camera.getWorldDirection(dir).setY(0).normalize();
      const speed = (keys.has("ShiftLeft") ? RUN : WALK) * dt / Math.hypot(f, s);
      const dx = (dir.x * f - dir.z * s) * speed, dz = (dir.z * f + dir.x * s) * speed;
      const p = camera.position;
      if (!blocked(p.x + dx, p.z)) p.x += dx;
      if (!blocked(p.x, p.z + dz)) p.z += dz;
      p.y = heightAt(p.x, p.z) + EYE;
    }
    updateMap(camera.position.x, camera.position.z, camera.rotation.y);
    renderer.render(scene, camera);
  });
}

main().catch((err) => { overlay.textContent = err.message; console.error(err); });
