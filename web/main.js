import * as THREE from "three";
import { addBar } from "./bar.js";
import { addBolzen, bolzenSolids } from "./bolzen.js";
import { addBuildings, addSmoke } from "./buildings.js";
import { addCars } from "./cars.js";
import { createControls } from "./controls.js";
import { load, unlock } from "./data.js";
import { addFacades } from "./facades.js";
import { addFritz, fritzSolids } from "./fritz.js";
import { addGrass } from "./grass.js";
import { addBackdrop, addGround, loadImage, readChannels } from "./ground.js";
import { addLandmarks } from "./landmarks.js";
import { addLocals, localSolids } from "./locals.js";
import { createMap } from "./map.js";
import { addPong, pongSolids } from "./pong.js";
import { addProps, addRails } from "./props.js";
import { addSport } from "./sport.js";
import { createStage } from "./stage.js";
import { addStapler, staplerSolids } from "./stapler.js";
import { addSigns } from "./streets.js";
import { Culling, addAtmosphere, time } from "./style.js";
import { addSwing } from "./swing.js";
import { addHaze, createTipsy } from "./tipsy.js";
import { addTrees } from "./trees.js";

const EYE = 1.7, RADIUS = 0.35, CURB = 0.11;
const overlay = document.getElementById("overlay");

const floats = async (name) => new Float32Array(await load(name));
const bytes = async (name) => new Uint8Array(await load(name));

async function main() {
  await unlock(overlay);
  const meta = await load("meta.json");
  const [heights, walls, wallColors, roofs, roofColors, bridges, walks, curbs, dashes, trees, facades, farHeights, farTrees, props, rails, courts, parts] = await Promise.all([
    floats("terrain.bin"), floats("walls.bin"), bytes("wall_colors.bin"), floats("roofs.bin"), bytes("roof_colors.bin"), floats("bridges.bin"),
    floats("walks.bin"), floats("curbs.bin"), floats("dashes.bin"), floats("trees.bin"), floats("facades.bin"),
    floats("backdrop.bin"), floats("backdrop_trees.bin"), floats("props.bin"), floats("rails.bin"), floats("courts.bin"),
    floats("landmarks.bin"),
  ]);
  const [footprints, decks, streets, sport, landmarks, base, a, b, c, d, farTexture, mapImage, plants] = await Promise.all([
    load("footprints.json"), load("decks.json"), load("streets.json"), load("sport.json"), load("landmarks.json"),
    loadImage("ground.jpg", true), loadImage("layers_a.png"), loadImage("layers_b.png"), loadImage("layers_c.png"), loadImage("layers_d.png"),
    loadImage("backdrop.jpg", true), loadImage("map.jpg", true), loadImage("plants.png"),
  ]);
  const { columns, rows, x0, z0, extent } = meta, [minX, minZ, maxX, maxZ] = extent;

  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  // Handys haben wenige, aber feine Bildpunkte: dort schärfer zeichnen, die Rechenlast bleibt gleich
  let ratio = Math.min(devicePixelRatio, Math.max(1.25, Math.min(2, Math.sqrt(1.44e6 / (innerWidth * innerHeight)))));
  renderer.setPixelRatio(ratio);
  renderer.setSize(innerWidth, innerHeight);
  document.body.appendChild(renderer.domElement);
  for (const texture of [base, a, b, c, d]) texture.anisotropy = 2;

  const scene = new THREE.Scene(), culling = new Culling();
  const moveSky = addAtmosphere(scene, renderer);
  addGround(scene, culling, { meta, heights, textures: { base, a, b, c, d }, walks, curbs, dashes, bridges });
  addBackdrop(scene, meta.backdrop, farHeights, farTexture, extent, farTrees);
  addBuildings(scene, { walls, wallColors, roofs, roofColors, layer: c, extent });
  addSmoke(scene, meta.smoke);
  const flowers = addFacades(scene, culling, facades);
  addSigns(scene, streets);
  const { trunks: posts, swarms } = addTrees(scene, trees);
  const things = addProps(scene, props);
  swarms.push(...flowers, ...things.swarms);
  posts.push(...things.solids, ...pongSolids(), ...bolzenSolids(), ...fritzSolids(), ...staplerSolids(), ...localSolids(), ...addSport(scene, culling, courts, sport), ...addLandmarks(scene, culling, parts, landmarks));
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
  /** Abstand zur nächsten Hauswand, drinnen negativ. Weiter als einen Meter weg reicht "weit genug". */
  function wallGap(x, z) {
    let gap = Infinity;
    for (const poly of houses.get(`${Math.floor(x / CELL)},${Math.floor(z / CELL)}`) ?? []) {
      let inside = false, near = Infinity;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const [ax, az] = poly[i], [bx, bz] = poly[j];
        if ((az > z) !== (bz > z) && x < ((bx - ax) * (z - az)) / (bz - az) + ax) inside = !inside;
        const dx = bx - ax, dz = bz - az;
        const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
        near = Math.min(near, Math.hypot(x - ax - t * dx, z - az - t * dz));
      }
      gap = Math.min(gap, inside ? -near : near);
    }
    return gap;
  }
  /** Freier Abstand zu allem, was im Weg steht: Rand, Häuser, Stämme, Zäune, Autos. */
  function gap(x, z) {
    let best = Math.min(x - minX - 1, maxX - 1 - x, z - minZ - 1, maxZ - 1 - z, wallGap(x, z), cars.gap(x, z));
    for (let i = Math.floor((x - 3) / CELL); i <= Math.floor((x + 3) / CELL); i++)
      for (let j = Math.floor((z - 3) / CELL); j <= Math.floor((z + 3) / CELL); j++)
        for (const [px, pz, r] of rounds.get(`${i},${j}`) ?? []) best = Math.min(best, Math.hypot(x - px, z - pz) - r);
    return best;
  }
  const blocked = (x, z) => gap(x, z) < RADIUS;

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

  const camera = new THREE.PerspectiveCamera(68, 1, 0.1, 3600);
  function lens() {
    camera.aspect = innerWidth / innerHeight;
    // im Hochformat mehr Höhe zeigen, sonst sieht man seitlich nur einen schmalen Streifen
    camera.fov = Math.max(68, Math.min(92, THREE.MathUtils.radToDeg(2 * Math.atan(0.47 / camera.aspect))));
    camera.updateProjectionMatrix();
  }
  function fit() {
    lens();
    renderer.setSize(innerWidth, innerHeight);
  }
  fit();
  addEventListener("resize", fit);
  const cars = addCars(scene, things.cars, { camera, gap, wallGap, heightAt, changed: () => (renderer.shadowMap.needsUpdate = true) });

  // freien Startpunkt in der Nähe suchen
  let start = [0, 0];
  for (let r = 0; r < 200 && blocked(...start); r++) start = [Math.cos(r) * r * 0.5, Math.sin(r) * r * 0.5];
  camera.position.set(start[0], heightAt(...start) + EYE, start[1]);
  camera.rotation.set(0, Math.PI / 2, 0, "YXZ");

  const controls = createControls(camera, renderer.domElement, overlay);
  const stage = createStage({ camera, controls, heightAt, eye: EYE, lens });
  const tipsy = createTipsy(), draw = addHaze(renderer, camera, tipsy);
  const games = [
    addPong(scene, { stage, camera, controls, heightAt, eye: EYE, tipsy }), addBolzen(scene, { stage, camera, controls, heightAt }),
    addFritz(scene, { stage, camera, controls, heightAt, cars }), addStapler(scene, { stage, camera, controls, heightAt, gap, wallGap, cars }),
    addSwing(scene, { stage, camera, controls, heightAt }), addBar(scene, { stage, camera, controls, heightAt }),
  ];
  const places = games.map((g) => g.place), map = createMap({ image: mapImage.image, extent, streets, places });
  const locals = addLocals(scene, { camera, heightAt, places, aim: map.aim });

  // Auf langsamen Grafikkarten die Auflösung schrittweise senken
  let slow = 0, frames = -180, hazy = false; // das Ruckeln nach dem Laden zählt nicht
  const sharpen = () => renderer.setPixelRatio(ratio * (hazy ? 0.85 : 1)); // das doppelte Bild beim Schwips kostet Zeit, dafür darf es gröber sein
  function adapt(dt) {
    if (++frames > 0) slow += dt;
    if (frames < 90) return;
    const mean = slow / frames;
    slow = frames = 0;
    if (mean > 1 / 45 && ratio > 0.8 && document.hasFocus()) {
      ratio = Math.max(0.8, ratio * 0.87);
      sharpen();
    }
  }

  scene.updateMatrixWorld(true);
  scene.matrixWorldAutoUpdate = false; // außer Himmel und Sonne bewegt sich nichts, das spart je Bild Tausende Rechnungen
  const clock = new THREE.Clock(), dir = new THREE.Vector3();
  function walk(dt) {
    const { forward, side, speed } = controls.walk(), p = camera.position;
    if (!speed) return;
    camera.getWorldDirection(dir).setY(0).normalize().applyAxisAngle(camera.up, tipsy.sway(0.8, 1.3) * 0.35); // mit Schwips läuft man Schlangenlinien
    const dx = (dir.x * forward - dir.z * side) * speed * dt, dz = (dir.z * forward + dir.x * side) * speed * dt;
    if (!blocked(p.x + dx, p.z)) p.x += dx;
    if (!blocked(p.x, p.z + dz)) p.z += dz;
    p.y += (heightAt(p.x, p.z) + EYE - p.y) * (1 - Math.exp(-dt * 16)); // Bordsteine weich nehmen
  }
  renderer.setAnimationLoop(() => {
    const raw = clock.getDelta(), dt = Math.min(raw, 0.05), p = camera.position;
    time.value += dt;
    if (raw < 0.25) adapt(raw);
    const action = controls.pressed(), game = games.find((g) => g.playing), walking = !cars.driving && !game;
    const chat = walking && games.find((g) => g.near(p.x, p.z)), local = walking && !chat && locals.near(p.x, p.z), near = walking && !chat && !local && cars.near(p.x, p.z);
    if (game) {
      if (controls.active()) game.play(dt, controls.held(), action);
    } else if (cars.driving && controls.active()) {
      cars.drive(dt, controls.drive());
      const spot = action && cars.slow && cars.leave();
      if (spot) {
        p.set(spot.x, heightAt(spot.x, spot.z) + EYE, spot.z);
        camera.rotation.set(0, spot.yaw, 0);
      }
    } else if (action && chat) chat.start();
    else if (action && local) locals.talk(local);
    else if (action && near) cars.enter(near);
    else if (!cars.driving) walk(dt);
    controls.offer(game ? game.prompt : cars.driving ? cars.slow && "Aussteigen" : chat ? chat.greet ?? "Ansprechen" : local ? locals.prompt : near && "Einsteigen");
    for (const g of games) g.update(dt);
    locals.update(dt, walking);
    tipsy.update(controls.active() ? dt : 0);

    culling.update(p.x, p.z);
    for (const swarm of swarms) swarm.update(p.x, p.z);
    moveSky(p);
    const { x, z, yaw } = cars.driving ?? { x: p.x, z: p.z, yaw: camera.rotation.y - Math.PI };
    map.update(x, z, yaw + Math.PI);
    if (hazy !== tipsy.dizzy) {
      hazy = tipsy.dizzy;
      sharpen();
    }
    draw(scene, Boolean(game));
  });
}

main().catch((err) => { overlay.textContent = err.message; console.error(err); });
