import * as THREE from "three";
import { PointerLockControls } from "three/addons/controls/PointerLockControls.js";
import { addBuildings, addSmoke } from "./buildings.js";
import { addFacades } from "./facades.js";
import { addGrass } from "./grass.js";
import { addBackdrop, addGround, loadImage, readChannels } from "./ground.js";
import { createMap } from "./map.js";
import { addProps, addRails } from "./props.js";
import { addSigns } from "./streets.js";
import { Culling, addAtmosphere, time } from "./style.js";
import { addTrees } from "./trees.js";

const EYE = 1.7, RADIUS = 0.35, WALK = 1.6 * 2, RUN = 9, CURB = 0.11;
const overlay = document.getElementById("overlay");

async function load(name) {
  const res = await fetch(`data/${name}`);
  if (!res.ok) throw new Error(`data/${name} fehlt. Erst "python tools/build.py" ausführen.`);
  return name.endsWith(".json") ? res.json() : res.arrayBuffer();
}
const floats = async (name) => new Float32Array(await load(name));
const bytes = async (name) => new Uint8Array(await load(name));

async function main() {
  const meta = await load("meta.json");
  const [heights, walls, wallColors, roofs, roofColors, bridges, walks, curbs, dashes, trees, facades, farHeights, farTrees, props, rails] = await Promise.all([
    floats("terrain.bin"), floats("walls.bin"), bytes("wall_colors.bin"), floats("roofs.bin"), bytes("roof_colors.bin"), floats("bridges.bin"),
    floats("walks.bin"), floats("curbs.bin"), floats("dashes.bin"), floats("trees.bin"), floats("facades.bin"),
    floats("backdrop.bin"), floats("backdrop_trees.bin"), floats("props.bin"), floats("rails.bin"),
  ]);
  const [footprints, decks, streets, base, a, b, c, farTexture, mapImage, plants] = await Promise.all([
    load("footprints.json"), load("decks.json"), load("streets.json"),
    loadImage("data/ground.jpg", true), loadImage("data/layers_a.png"), loadImage("data/layers_b.png"), loadImage("data/layers_c.png"),
    loadImage("data/backdrop.jpg", true), loadImage("data/map.jpg", true), loadImage("data/plants.png"),
  ]);
  const { columns, rows, x0, z0, extent } = meta, [minX, minZ, maxX, maxZ] = extent;

  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  let ratio = Math.min(devicePixelRatio, 1.25);
  renderer.setPixelRatio(ratio);
  renderer.setSize(innerWidth, innerHeight);
  document.body.appendChild(renderer.domElement);
  for (const texture of [base, a, b, c]) texture.anisotropy = 2;

  const scene = new THREE.Scene(), culling = new Culling();
  const moveSky = addAtmosphere(scene, renderer);
  addGround(scene, culling, { meta, heights, textures: { base, a, b, c }, walks, curbs, dashes, bridges });
  addBackdrop(scene, meta.backdrop, farHeights, farTexture, extent, farTrees);
  addBuildings(scene, { walls, wallColors, roofs, roofColors, layer: c, extent });
  addSmoke(scene, meta.smoke);
  const flowers = addFacades(scene, culling, facades);
  addSigns(scene, streets);
  const { trunks: posts, swarms } = addTrees(scene, trees);
  const things = addProps(scene, props);
  swarms.push(...flowers, ...things.swarms);
  posts.push(...things.solids);
  addRails(scene, rails);
  addGrass(scene, { meta, heights, plants, base });

  // Kollision: Grundrisse und runde Hindernisse in einem groben Gitter
  const CELL = 20, houses = new Map(), rounds = new Map();
  const put = (map, i, j, item) => {
    const key = `${i},${j}`;
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(item);
  };
  for (const poly of footprints) {
    const xs = poly.map((p) => p[0]), zs = poly.map((p) => p[1]);
    for (let i = Math.floor((Math.min(...xs) - 1) / CELL); i <= Math.floor((Math.max(...xs) + 1) / CELL); i++)
      for (let j = Math.floor((Math.min(...zs) - 1) / CELL); j <= Math.floor((Math.max(...zs) + 1) / CELL); j++) put(houses, i, j, poly);
  }
  for (const post of posts) put(rounds, Math.floor(post[0] / CELL), Math.floor(post[1] / CELL), post);
  function blocked(x, z) {
    if (x < minX + 1 || x > maxX - 1 || z < minZ + 1 || z > maxZ - 1) return true;
    for (const poly of houses.get(`${Math.floor(x / CELL)},${Math.floor(z / CELL)}`) ?? []) {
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
    for (let i = Math.floor((x - 2) / CELL); i <= Math.floor((x + 2) / CELL); i++)
      for (let j = Math.floor((z - 2) / CELL); j <= Math.floor((z + 2) / CELL); j++)
        for (const [px, pz, r] of rounds.get(`${i},${j}`) ?? []) if (Math.hypot(x - px, z - pz) < r + RADIUS) return true;
    return false;
  }

  // Lauffläche: dieselben Dreiecke wie das gezeichnete Gelände, dazu Gehsteige und Brücken
  const [walkField] = readChannels(a.image, [1]), deck = new Map(decks), wide = maxX - minX;
  function heightAt(x, z) {
    const gx = Math.max(0, Math.min(columns - 1.001, (x - x0) / 2)), gz = Math.max(0, Math.min(rows - 1.001, (z - z0) / 2));
    const i = Math.floor(gx), j = Math.floor(gz), fx = gx - i, fz = gz - j, at = (r, q) => heights[r * columns + q];
    const p = at(j, i), r = at(j, i + 1), s = at(j + 1, i), t = at(j + 1, i + 1);
    let h = fx + fz <= 1 ? p + fx * (r - p) + fz * (s - p) : t + (1 - fx) * (s - t) + (1 - fz) * (r - t);
    const u = Math.floor(((x - minX) / wide) * a.image.width), v = Math.floor(((z - minZ) / (maxZ - minZ)) * a.image.height);
    if (walkField[v * a.image.width + u] < 128) h += CURB;
    return Math.max(h, deck.get(Math.floor(z - minZ) * wide + Math.floor(x - minX)) ?? -Infinity);
  }

  const camera = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, 0.1, 3600);
  // freien Startpunkt in der Nähe suchen
  let start = [0, 0];
  for (let r = 0; r < 200 && blocked(...start); r++) start = [Math.cos(r) * r * 0.5, Math.sin(r) * r * 0.5];
  camera.position.set(start[0], heightAt(...start) + EYE, start[1]);
  camera.rotation.set(0, Math.PI / 2, 0, "YXZ");

  const updateMap = createMap({ image: mapImage.image, extent, streets });

  const controls = new PointerLockControls(camera, renderer.domElement);
  overlay.innerHTML = `<div class="card"><h1>Ipsheim zu Fuß</h1><p>Klicken zum Loslaufen</p>
    <p class="keys"><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> laufen <kbd>Shift</kbd> rennen<br><kbd>Maus</kbd> umsehen <kbd>M</kbd> Karte <kbd>Esc</kbd> Pause</p></div>`;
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

  // Auf langsamen Grafikkarten die Auflösung schrittweise senken
  let slow = 0, frames = 0;
  function adapt(dt) {
    slow += dt;
    if (++frames < 90) return;
    const mean = slow / frames;
    slow = frames = 0;
    if (mean > 1 / 45 && ratio > 0.8 && document.hasFocus()) renderer.setPixelRatio((ratio = Math.max(0.8, ratio - 0.15)));
  }

  scene.updateMatrixWorld(true);
  scene.matrixWorldAutoUpdate = false; // außer Himmel und Sonne bewegt sich nichts, das spart je Bild Tausende Rechnungen
  const clock = new THREE.Clock(), dir = new THREE.Vector3();
  renderer.setAnimationLoop(() => {
    const raw = clock.getDelta(), dt = Math.min(raw, 0.05), p = camera.position;
    time.value += dt;
    if (raw < 0.25) adapt(raw);
    const f = keys.has("KeyW") - keys.has("KeyS"), s = keys.has("KeyD") - keys.has("KeyA");
    if (controls.isLocked && (f || s)) {
      camera.getWorldDirection(dir).setY(0).normalize();
      const speed = (keys.has("ShiftLeft") ? RUN : WALK) * dt / Math.hypot(f, s);
      const dx = (dir.x * f - dir.z * s) * speed, dz = (dir.z * f + dir.x * s) * speed;
      if (!blocked(p.x + dx, p.z)) p.x += dx;
      if (!blocked(p.x, p.z + dz)) p.z += dz;
      p.y += (heightAt(p.x, p.z) + EYE - p.y) * (1 - Math.exp(-dt * 16)); // Bordsteine weich nehmen
    }
    culling.update(p.x, p.z);
    for (const swarm of swarms) swarm.update(p.x, p.z);
    moveSky(p);
    updateMap(p.x, p.z, camera.rotation.y);
    renderer.render(scene, camera);
  });
}

main().catch((err) => { overlay.textContent = err.message; console.error(err); });
