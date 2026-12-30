// Fritz, der blaue Weimaraner vor der Waldstraße 30: Wer ihn streichelt, muss rennen, denn er riecht die Bratwürste im Rucksack.
// Endloslauf auf drei Spuren über einen Rundkurs aus echten Straßen. Gerechnet wird entlang der Strecke: s = Meter ab Waldstraße 30,
// side = Meter rechts der Mitte. Ein Rempler holt Fritz heran, beim zweiten, solange er dicht dahinter ist, hat er einen.
import * as THREE from "three";
import { HUG, SIT, addDog } from "./dog.js";
import { paint } from "./facades.js";
import { LOOKS, addPerson } from "./people.js";
import { Model } from "./props.js";

// Eckpunkte x, z der Strecke in Spielkoordinaten: Waldstraße, Bahnübergang, Bahnhofstraße, Weinbergstraße, Waldstraße.
// Rechts und links davon müssen knapp 2 m frei sein.
const ROUTE = [
  247.3, 230.1, 199.3, 195.9, 175.3, 176.3, 162.6, 163.5, 150.1, 155.3, 133, 138.4, 120.7, 124, 113.1, 111.1, 88.6, 77, 85, 68.8, 86.9, 63.4, 96.4, 60.7,
  137.2, 56.2, 170.1, 53.8, 229.1, 52.9, 242, 51.3, 250.6, 48.9, 258.1, 43.9, 271.3, 30.2, 315.6, -19.4, 331.9, -35.2, 337.4, -45.4, 345.9, -53, 354.2, -58.4,
  364.6, -62, 376.4, -64, 388.4, -63.7, 400.1, -61.3, 413.5, -57, 426, -50.8, 433.5, -47.9, 463.7, -41.1, 492.5, -32.8, 513.8, -27.4, 516.6, -24.6, 517.1, -22.6,
  516.8, -17.7, 514.9, -12, 511.5, -5.9, 499.1, 8.5, 451.9, 58.8, 448.8, 62.7, 447.6, 66.5, 447.9, 68.4, 449.4, 71, 570.4, 191.8, 628.2, 244.2, 646.6, 263.8,
  658, 274.2, 660.9, 278.6, 661.7, 282, 661.4, 284.6, 660, 287.6, 657.3, 290.8, 625.3, 324.9, 614.5, 335.6, 608.8, 339.9, 605.9, 340.8, 602.9, 341, 592, 339.7,
  562, 338.4, 451.1, 335.6, 443.1, 334.7, 433.4, 332.4, 408, 323.3, 399.7, 319.7, 380.9, 310.4, 344.6, 291.3, 305.8, 268.5, 271.2, 246.5,
];
const HOME = { s: 1614.8, side: -3.3 }; // hier sitzt Fritz, am Straßenrand vor dem Zaun
const SIGN = { s: 1612.9, side: -4.5 };
const LANE = 1.35; // Abstand der Spuren
const PACE = [7.5, 13.5], RISE = 1100; // Tempo am Anfang und am Ende, nach so vielen Metern ist es erreicht
const LEAP = 5.6, GRAVITY = 16, DIVE = 0.7; // Absprung, Schwerkraft und Sekunden, die man geduckt bleibt
const NEAR = 1.45, FAR = 3.1; // Abstand von Fritz, wenn er einen fast hat und wenn man ihm davonläuft
const CAMERA = [[5.6, 2.95, -0.23], [6.3, 3.4, -0.27]]; // quer und hochkant: Abstand hinter dem Läufer, Höhe, Neigung. Fritz muss davor Platz haben
const GRUDGE = 7; // Sekunden, die er nach einem Rempler dranbleibt
const SIGHT = 125; // so weit voraus stehen schon Hindernisse

const pick = (list) => list[Math.floor(Math.random() * list.length)];
const clamp = (v, low, high) => Math.max(low, Math.min(high, v));
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

/** Rundkurs mit weichen Kurven, ein Stützpunkt je Meter. */
function course(corners) {
  const points = Array.from({ length: corners.length / 2 }, (_, i) => [corners[i * 2], corners[i * 2 + 1]]), spans = [];
  let total = 0;
  points.forEach(([x, z], i) => {
    const [u, v] = points[(i + 1) % points.length];
    spans.push({ x, z, u, v, from: total, length: Math.hypot(u - x, v - z) });
    total += spans[i].length;
  });
  const count = Math.round(total);
  let line = Array.from({ length: count }, (_, i) => {
    const d = (i * total) / count, { x, z, u, v, from, length } = spans.findLast((span) => span.from <= d), k = (d - from) / length;
    return [x + (u - x) * k, z + (v - z) * k];
  });
  for (let n = 0; n < 10; n++) line = line.map(([x, z], i) => {
    const [a, b] = line[(i + count - 1) % count], [c, d] = line[(i + 1) % count];
    return [(a + 2 * x + c) / 4, (b + 2 * z + d) / 4];
  });
  const at = (i) => line[((i % count) + count) % count];
  /** Punkt bei s Metern, side Meter rechts der Mitte, yaw ist die Laufrichtung einer Figur. */
  function spot(s, side = 0) {
    const i = Math.floor(s), k = s - i, [ax, az] = at(i), [bx, bz] = at(i + 1), [px, pz] = at(i - 1), [qx, qz] = at(i + 2);
    const dx = (bx - px) * (1 - k) + (qx - ax) * k, dz = (bz - pz) * (1 - k) + (qz - az) * k, d = Math.hypot(dx, dz);
    return { x: ax + (bx - ax) * k - (dz / d) * side, z: az + (bz - az) * k + (dx / d) * side, yaw: Math.atan2(dx, dz) };
  }
  /** Krümmung in Bogenmaß je Meter. */
  const bend = (s) => Math.abs(wrap(spot(s + 4).yaw - spot(s - 4).yaw)) / 8;
  return { line, spot, bend };
}
const track = course(ROUTE), home = track.spot(HOME.s, HOME.side);

/** Hindernisse [x, z, Radius] für Fußgänger und Autos. */
export const fritzSolids = () => [[home.x, home.z, 0.35]];

const WOOD = 0xa9774f, STEEL = 0x6b7078;
const sausage = (m, at, turn, size = 1) => { // Bratwurst: gebogen, mit Enden und Grillstreifen
  const r = 0.2 * size, thick = 0.058 * size, spin = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...turn)).setPosition(...at);
  const add = (g, hex) => m.add(g.applyMatrix4(spin), hex);
  add(new THREE.TorusGeometry(r, thick, 6, 9, 2.1).rotateZ(-2.62), 0xc4703a);
  for (const a of [-2.62, -0.52]) add(new THREE.IcosahedronGeometry(thick * 0.98, 1).translate(Math.cos(a) * r, Math.sin(a) * r, 0), 0xb0602f);
  for (const a of [-2.2, -1.57, -0.94]) add(new THREE.TorusGeometry(thick * 1.04, thick * 0.17, 4, 8).rotateY(Math.PI / 2).rotateZ(a + Math.PI / 2 + 0.5).translate(Math.cos(a) * r, Math.sin(a) * r, 0), 0x6e3820);
  return m;
};

/** Hindernisse. by: so kommt man daran vorbei (jump, duck oder gar nicht, dann ausweichen), top: Höhe zum Überspringen, half: halbe Tiefe. */
const THINGS = {
  crates: { by: "jump", top: 0.5, half: 0.2, make: () => { // Getränkekisten
    const m = new Model();
    [[-0.3, 0xf2b63f], [0.3, 0x4f86c0]].forEach(([x, hex], i) => {
      m.box([0.52, 0.34, 0.38], [x, 0.17, 0], hex, { shade: 0.2, turn: [0, i ? 0.12 : -0.06, 0] }).box([0.4, 0.1, 0.02], [x, 0.2, -0.2], 0xfff6e4, { turn: [0, i ? 0.12 : -0.06, 0] });
      for (let k = 0; k < 8; k++) m.rod(0.032, 0.14, [x - 0.18 + (k % 4) * 0.12, 0.4, k < 4 ? -0.08 : 0.08], 0x6b4a2c, { top: 0.02 });
    });
    return m;
  } },
  barrier: { by: "jump", top: 0.62, half: 0.12, make: () => { // Absperrung
    const m = new Model();
    for (const s of [-1, 1]) m.box([0.07, 0.6, 0.07], [s * 0.5, 0.3, 0], STEEL).box([0.12, 0.07, 0.5], [s * 0.5, 0.035, 0], STEEL);
    for (let i = 0; i < 6; i++) m.box([0.215, 0.22, 0.05], [-0.54 + i * 0.215, 0.5, 0], i % 2 ? 0xfffaf0 : 0xdb4438);
    return m.ball(0.07, [-0.5, 0.67, 0], 0xffc23e, { detail: 1 }).ball(0.07, [0.5, 0.67, 0], 0xffc23e, { detail: 1 });
  } },
  laundry: { by: "duck", top: 9, half: 0.12, make: () => { // Wäscheleine
    const m = new Model();
    for (const s of [-1, 1]) m.rod(0.035, 2.2, [s * 0.64, 1.1, 0], WOOD).box([0.05, 0.05, 0.4], [s * 0.64, 2.1, 0], WOOD).rod(0.14, 0.06, [s * 0.64, 0.03, 0], STEEL, { sides: 8 });
    m.box([1.28, 0.015, 0.015], [0, 2.06, 0], 0xfff6e4).box([0.68, 0.94, 0.03], [-0.25, 1.59, 0], 0xfffaf0, { shade: 0.08 });
    m.box([0.68, 0.08, 0.034], [-0.25, 1.24, 0], 0x6fa9b8).box([0.42, 0.62, 0.03], [0.35, 1.75, 0], 0xe2604c, { shade: 0.1 }).box([0.18, 0.4, 0.03], [0.25, 1.26, 0], 0xe2604c, { shade: 0.1 }).box([0.18, 0.4, 0.03], [0.46, 1.26, 0], 0xe2604c, { shade: 0.1 });
    for (const x of [-0.5, 0, 0.2, 0.5]) m.box([0.03, 0.09, 0.05], [x, 2.05, 0], WOOD);
    return m;
  } },
  bale: { top: 9, half: 0.62, make: () => new Model() // Strohballen
    .rod(0.68, 1.2, [0, 0.66, 0], 0xe6c476, { sides: 12, turn: [0, 0, Math.PI / 2], shade: 0.22 })
    .rod(0.46, 1.22, [0, 0.66, 0], 0xcfae66, { sides: 10, turn: [0, 0, Math.PI / 2] }).rod(0.2, 1.24, [0, 0.66, 0], 0xb39352, { sides: 8, turn: [0, 0, Math.PI / 2] }) },
  bins: { top: 9, half: 0.34, make: () => { // Mülltonnen
    const m = new Model();
    [[-0.31, 0x4a5058, 0x3f7fc0], [0.31, 0x7a5a42, 0x7a5a42]].forEach(([x, hex, lid], i) => {
      const turn = [0, i ? -0.1 : 0.08, 0];
      m.add(new THREE.CylinderGeometry(0.39, 0.32, 0.98, 4).rotateY(Math.PI / 4), hex, { at: [x, 0.56, 0], turn, shade: 0.15 }).box([0.58, 0.08, 0.62], [x, 1.09, 0], lid, { turn });
      m.box([0.5, 0.06, 0.08], [x, 1.05, -0.33], lid, { turn }).rod(0.09, 0.5, [x, 0.09, 0.24], 0x2f2c38, { sides: 8, turn: [0, 0, Math.PI / 2] });
    });
    return m;
  } },
};
const LOW = ["crates", "barrier"], ALL = Object.keys(THINGS);

/** Rucksack, aus dem die Würste hängen. */
function backpack() {
  const m = new Model().box([0.31, 0.38, 0.17], [0, 0.28, -0.24], 0x3f8f86, { shade: 0.15 }).box([0.33, 0.12, 0.2], [0, 0.45, -0.24], 0x35786f).box([0.2, 0.15, 0.05], [0, 0.2, -0.34], 0x35786f);
  for (const s of [-1, 1]) m.box([0.045, 0.4, 0.02], [s * 0.12, 0.3, 0.155], 0x35786f).box([0.045, 0.02, 0.34], [s * 0.12, 0.505, -0.01], 0x35786f);
  sausage(m, [0.1, 0.52, -0.36], [0, 0.3, 1.4], 0.62);
  sausage(m, [0.13, 0.3, -0.38], [0, 0.2, 1.75], 0.62);
  return sausage(m, [-0.08, 0.56, -0.3], [0, -0.5, -0.9], 0.62).build();
}

/** Schild am Zaun. */
function addSign(scene, heightAt) {
  const { x, z, yaw } = track.spot(SIGN.s, SIGN.side), group = new THREE.Group();
  const face = paint(384, 256, (c, w, h) => {
    c.fillStyle = "#fff6e4";
    c.fillRect(0, 0, w, h);
    c.strokeStyle = "#4a6282";
    c.lineWidth = 14;
    c.strokeRect(13, 13, w - 26, h - 26);
    c.textAlign = "center";
    c.fillStyle = "#4a3a34";
    c.font = "600 44px 'Trebuchet MS', system-ui, sans-serif";
    c.fillText("Hier wache ich!", w / 2, 88);
    c.fillStyle = "#4a6282";
    c.font = "700 104px 'Trebuchet MS', system-ui, sans-serif";
    c.fillText("Fritz", w / 2, 196);
  });
  group.add(new THREE.Mesh(new Model().box([0.05, 0.95, 0.05], [0, 0.45, -0.03], WOOD).box([0.6, 0.41, 0.03], [0, 0.9, 0], WOOD).build(), new THREE.MeshLambertMaterial({ vertexColors: true })));
  group.add(new THREE.Mesh(new THREE.PlaneGeometry(0.56, 0.373).translate(0, 0.9, 0.018), new THREE.MeshLambertMaterial({ map: face })));
  group.position.set(x, heightAt(x, z), z);
  group.rotation.y = yaw - Math.PI / 2; // zur Straße
  for (const part of group.children) part.castShadow = part.receiveShadow = true;
  scene.add(group);
}

/** Kleine Schwärme für Hindernisse und Würste: ein Zeichenauftrag je Sorte, nur sichtbar während des Laufs. */
function pool(scene, name, geometry, material, size, shadow) {
  const mesh = new THREE.InstancedMesh(geometry, material, size);
  mesh.name = name;
  mesh.frustumCulled = false;
  mesh.castShadow = shadow;
  mesh.receiveShadow = true;
  mesh.visible = false;
  scene.add(mesh);
  return {
    draw(matrices) {
      mesh.count = Math.min(size, matrices.length);
      mesh.visible = mesh.count > 0;
      for (let i = 0; i < mesh.count; i++) mesh.setMatrixAt(i, matrices[i]);
      mesh.instanceMatrix.needsUpdate = true;
    },
  };
}

const CHASE = ["Wuff! Wuff!", "Wau! Wau!", "Wuff! (Gib die Bratwurst her!)", "Rrrwau! (Gleich hab ich dich!)"];

/** heightAt ist die Bodenhöhe, cars räumt die geparkten Autos von der Strecke. */
export function addFritz(scene, { stage, camera, controls, heightAt, cars }) {
  const fritz = addDog(scene, 1.06), solid = new THREE.MeshLambertMaterial({ vertexColors: true });
  const runner = addPerson(scene, { x: home.x, y: 0, z: home.z, yaw: 0, lively: true }, LOOKS.runner);
  runner.shown = false;
  runner.pace = 40;
  runner.joints.chest.add(new THREE.Mesh(backpack(), solid));
  addSign(scene, heightAt);
  const pools = Object.fromEntries(ALL.map((kind) => [kind, pool(scene, kind, THINGS[kind].make().build(), solid, 40, true)]));
  const treats = pool(scene, "treats", sausage(new Model(), [0, 0.13, 0], [0, 0, 0]).build(), new THREE.MeshLambertMaterial({ vertexColors: true, emissive: 0x4a2410 }), 90, false);

  // Ablauf: ready (Fritz wittert die Wurst) -> run -> caught -> over
  let state = "idle", age = 0, clock = 0, playing = false, fresh = false, back = null, restore = null, best = 0;
  let s = 0, begun = 0, lane = 0, side = 0, lift = 0, rise = 0, ground = 0, dive = 0, speed = 0, stride = 0; // der Läufer
  let hurt = 9, grudge = 0, lead = NEAR, chaser = { ...HOME, lift: 0 }, bark = 0; // Fritz: lead = Abstand zum Läufer
  let eaten = 0, reached = 0, record = false, flank = 1, // flank: Straßenseite, von der die Kamera das Fangen zeigt
    shown = "", things = [], food = [], trail = [], path = 0, next = 0;
  const cam = { x: 0, y: 0, z: 0, yaw: 0, pitch: 0 }, q = new THREE.Quaternion(), euler = new THREE.Euler(), at = new THREE.Vector3(), size = new THREE.Vector3();

  function showScore() {
    const text = `<i class="wurst"></i><b>${eaten}</b><b>${reached} m</b>`;
    if (text !== shown) stage.score((shown = text));
  }
  function go(to) {
    state = to;
    age = 0;
  }

  function reset() {
    begun = s;
    lane = path = 0;
    side = lift = rise = dive = speed = eaten = reached = grudge = 0;
    hurt = 9;
    next = s + 34;
    things = [];
    food = [];
    trail = [];
    controls.moves(); // alte Wischer verwerfen
    showScore();
    stage.hint(true);
    stage.say("Schnüff, schnüff … Bratwurst?! Wuff!");
    go("ready");
  }

  /** Eine Reihe Hindernisse und die Würste auf dem Weg dorthin. path ist die Spur, auf der man immer durchkommt. */
  function addRow() {
    const hard = Math.min(1, (next - begun) / 700), from = path, before = next;
    path = clamp(path + pick([-1, 0, 1]), -1, 1);
    const row = [-1, 0, 1].map((l) => (l === path ? Math.random() < 0.28 + 0.3 * hard && pick([...LOW, "laundry"]) : Math.random() < 0.5 + 0.35 * hard && pick(ALL)));
    if (!row.some(Boolean)) row[pick([0, 1, 2])] = pick([...LOW, "laundry"]);
    row.forEach((kind, i) => {
      if (!kind) return;
      const { x, z, yaw } = track.spot(next, (i - 1) * LANE);
      things.push({ ...THINGS[kind], kind, s: next, side: (i - 1) * LANE, x, y: heightAt(x, z) - 0.02, z, yaw, hit: 0 });
    });
    next += Math.max(12, (PACE[0] + (PACE[1] - PACE[0]) * hard) * (1.65 - 0.5 * hard)) + Math.random() * 5;
    const put = (l, where, high) => {
      const { x, z } = track.spot(where, l * LANE);
      food.push({ s: where, side: l * LANE, x, y: heightAt(x, z) + high, high, z });
    };
    if (Math.random() < 0.7) for (let k = 0; k < 4; k++) put(from, before - 10.5 + k * 1.7, 0.75);
    if (LOW.includes(row[path + 1])) [-1.5, 0, 1.5].forEach((d) => put(path, before + d, d ? 1.05 : 1.45));
    while (track.bend(next - 6) > 0.045 || track.bend(next) > 0.045 || track.bend(next + 5) > 0.045) next += 3; // nicht in engen Kurven, dort sieht man sie zu spät
  }

  function stumble(thing) {
    thing.hit = 0.001;
    if (hurt < 0.8) return;
    hurt = 0;
    speed *= 0.5;
    if (grudge > 0) return caught();
    grudge = GRUDGE;
    bark = 0;
  }
  function caught() {
    record = reached > best;
    best = Math.max(best, reached);
    showScore();
    lane = side / LANE;
    flank = side > 0 ? -1 : 1;
    for (const t of things) if (Math.abs(t.s - s) < 8) t.hit ||= 0.001; // Platz für die beiden
    food = food.filter((f) => Math.abs(f.s - s) > 8);
    stage.say("");
    stage.hint(false);
    go("caught");
  }

  function run(dt) {
    for (const move of controls.moves()) {
      if (move === "left") lane = Math.max(-1, lane - 1);
      else if (move === "right") lane = Math.min(1, lane + 1);
      else if (move === "up" && lift < 0.25 && rise <= 0) [rise, dive, lift] = [LEAP, 0, Math.max(lift, 0.001)];
      else if (move === "down") {
        dive = DIVE;
        if (lift) rise = Math.min(rise, -7); // aus dem Sprung heraus schnell nach unten
      }
    }
    const far = s - begun, turn = track.bend(s + 4);
    const goal = Math.min(PACE[0] + (PACE[1] - PACE[0]) * Math.min(1, far / RISE), 1.15 / Math.max(turn, 0.001)); // in engen Kurven etwas langsamer
    speed += (goal - speed) * (1 - Math.exp(-dt * (speed > goal ? 4 : 2.2)));
    s += speed * dt;
    side += clamp(lane * LANE - side, -8.5 * dt, 8.5 * dt);
    if (lift || rise > 0) {
      rise -= GRAVITY * dt;
      lift = Math.max(0, lift + rise * dt);
      if (!lift) rise = 0;
    } else dive = Math.max(0, dive - dt);
    hurt += dt;

    while (next < s + SIGHT) addRow();
    things = things.filter((t) => t.s > s - 14);
    for (const t of things) {
      if (t.hit || Math.abs(t.s - s) > t.half + 0.25 || Math.abs(t.side - side) > 0.82) continue;
      if (t.by === "jump" && lift > t.top - 0.16) continue;
      if (t.by === "duck" && dive > 0 && lift < 0.2) continue;
      stumble(t);
      if (state !== "run") return;
    }
    food = food.filter((f) => f.s > s - 6 && !(Math.abs(f.s - s) < 0.6 && Math.abs(f.side - side) < 0.75 && Math.abs(f.high - 0.85 - lift) < 0.75 && ++eaten));
    reached = Math.floor(s - begun);
    showScore();

    // Fritz ist immer hinter einem her, nach einem Rempler dicht dran
    grudge = Math.max(0, grudge - dt);
    lead += ((grudge ? NEAR : FAR + Math.sin(clock * 0.9) * 0.35) - lead) * (1 - Math.exp(-dt * (grudge ? 5 : 0.7)));
    trail.push({ s, side, lift });
    if (grudge) {
      if (bark <= 0) stage.say(pick(CHASE));
      bark = bark <= 0 ? 2.2 : bark - dt;
    } else if (age > 1.5) stage.say("");
    stage.hint(far < 45);
  }

  /** Fritz folgt genau der Spur des Läufers und springt, wo der gesprungen ist. */
  function follow(dt) {
    const goal = Math.max(chaser.s, s - lead);
    while (trail.length > 1 && trail[1].s <= goal) trail.shift();
    const mark = trail[0] ?? { side, lift: 0 }, k = 1 - Math.exp(-dt * 9);
    chaser.s = goal;
    chaser.side += (mark.side + (state === "run" && !grudge ? Math.sin(clock * 1.3) * 0.28 : 0) - chaser.side) * k;
    chaser.lift += (mark.lift * 0.8 - chaser.lift) * (1 - Math.exp(-dt * 25));
  }

  /** Kamera hinter dem Läufer, nach dem Fangen schräg vor den beiden. */
  function film(dt) {
    const tall = camera.aspect < 1, close = state === "caught" || state === "over";
    const [behind, up, tilt] = CAMERA[tall ? 1 : 0], a = track.spot(s - behind, side * 0.6), b = track.spot(s + 5, side * 0.6);
    let goal = { x: a.x, y: heightAt(a.x, a.z) + up, z: a.z, yaw: Math.atan2(a.x - b.x, a.z - b.z), pitch: tilt };
    if (close) {
      const c = track.spot(s - 0.9, side + flank * (tall ? 4.2 : 3)), d = track.spot(s - 0.35, side);
      goal = { x: c.x, y: ground + 1.35, z: c.z, yaw: Math.atan2(c.x - d.x, c.z - d.z), pitch: -0.08 };
    }
    const k = fresh ? 1 : 1 - Math.exp(-dt * (close ? 3.5 : state === "ready" ? 5 : 14));
    fresh = false;
    for (const key of ["x", "y", "z", "pitch"]) cam[key] += (goal[key] - cam[key]) * (state === "run" && (key === "x" || key === "z") ? 1 : k);
    cam.yaw += wrap(goal.yaw - cam.yaw) * k;
    const jolt = Math.max(0, 0.35 - hurt) * 0.12 * Math.sin(hurt * 60);
    stage.carry(cam.x, cam.y + jolt, cam.z, cam.yaw, cam.pitch);
  }

  function runnerPose() {
    const swing = Math.sin(stride), push = Math.cos(stride), calm = { yaw: 0, tilt: 0 };
    if (state === "ready") return age < 0.75 ? { turn: -2.2, yaw: -0.3, tilt: 0.25, rx: -0.5, re: -0.8 } : { ...calm, bend: 0.2, rx: -0.7, re: -1.4, lx: 0.7, le: -1.4, rt: 0.4, lt: -0.4, rk: 0.3, lk: 0.5 };
    if (state !== "run") { // Fritz steht mit den Pfoten auf der Brust und schleckt das Gesicht ab
      const giggle = Math.sin(clock * 11) * 0.05;
      return { turn: Math.PI, bend: -0.2 + giggle * 0.5, lean: giggle, yaw: 0.35, tilt: -0.3, rx: -0.75, lx: -0.75, rz: -0.35, lz: 0.35, re: -0.9 + giggle, le: -0.9 - giggle, rt: 0.12, lt: -0.2, lk: 0.15 };
    }
    if (hurt < 0.55) return { ...calm, bend: 0.55, lean: Math.sin(hurt * 18) * 0.3, rz: -1.7, lz: 1.7, re: -0.4, le: -0.4, rt: 0.7 * swing, rk: 0.6, lt: -0.7 * swing, lk: 0.6 };
    if (lift) return { ...calm, bend: 0.22, rt: -1.15, rk: 1.5, lt: 0.35, lk: 1.0, rz: -1.1, lz: 1.1, rx: -0.4, lx: -0.4, re: -0.5, le: -0.5 };
    if (dive) return { ...calm, bend: 1.15, tilt: -0.7, rt: -1.55, rk: 2.25, lt: -1.5, lk: 2.15, rx: 0.9, lx: 0.9, re: -0.4, le: -0.4 };
    const leg = (a, b) => [-0.2 + 0.9 * a, 0.25 + 1.35 * Math.max(0, -b)], [rt, rk] = leg(swing, push), [lt, lk] = leg(-swing, -push);
    return { ...calm, bend: 0.2, lean: (lane * LANE - side) * 0.16, rt, rk, lt, lk, rx: -0.15 - 0.85 * swing, lx: -0.15 + 0.85 * swing, re: -1.45, le: -1.45, rz: -0.1, lz: 0.1 };
  }

  function drawThings(dt) {
    const lists = Object.fromEntries(ALL.map((kind) => [kind, []]));
    for (const t of things) {
      let up = 0, spin = 0;
      if (t.hit) { // fliegt nach dem Rempler im Bogen nach vorn weg
        t.hit += dt;
        if (t.hit > 0.9) continue;
        up = t.hit * 5 - t.hit * t.hit * 5.5;
        spin = t.hit * 7;
      }
      const on = t.hit * 9, away = t.hit * 3 * (t.side < side ? -1 : 1);
      q.setFromEuler(euler.set(spin, t.yaw, spin * 0.4, "YXZ"));
      at.set(t.x + Math.sin(t.yaw) * on - Math.cos(t.yaw) * away, t.y + up, t.z + Math.cos(t.yaw) * on + Math.sin(t.yaw) * away);
      lists[t.kind].push(new THREE.Matrix4().compose(at, q, size.setScalar(t.hit ? Math.min(1, (0.9 - t.hit) * 4) : 1)));
    }
    for (const kind of ALL) pools[kind].draw(lists[kind]);
    treats.draw(food.filter((f) => f.s < s + 80).map((f) => {
      q.setFromEuler(euler.set(0.25, clock * 3 + f.s * 0.35, 0, "YXZ"));
      return new THREE.Matrix4().compose(at.set(f.x, f.y + Math.sin(clock * 4 + f.s) * 0.05, f.z), q, size.setScalar(1.25));
    }));
  }

  function leave() {
    playing = false;
    go("idle");
    runner.shown = false;
    things = [];
    food = [];
    drawThings(0);
    chaser = { ...HOME, lift: 0 };
    restore();
  }

  return {
    place: { name: "Fritz", icon: "paw", x: home.x, z: home.z }, // Zeichen auf der Karte
    greet: "Streicheln",
    get playing() { return playing; },
    near(x, z) { return Math.hypot(x - home.x, z - home.z) < 2.3; },
    start() {
      playing = fresh = true;
      back = { x: camera.position.x, z: camera.position.z, yaw: camera.rotation.y };
      restore = cars.clear((x, z) => track.line.some(([u, v]) => Math.abs(u - x) < 5 && Math.abs(v - z) < 5));
      s = HOME.s + 2.2;
      chaser = { ...HOME, lift: 0 };
      const { x, z } = track.spot(s);
      ground = heightAt(x, z);
      stage.open({
        x, z, yaw: 0, pitch: 0, room: [0, 0], fov: [60, 80], leave, back,
        help: ["A und D: Spur wechseln. W: springen. S: ducken. (Oder Pfeiltasten)", "Wischen: links und rechts Spur wechseln, hoch springen, runter ducken."],
      });
      stage.aiming(false);
      runner.shown = true;
      reset();
    },
    /** Beschriftung für den Aktionsknopf. */
    get prompt() { return state === "over" && "Nochmal"; },

    /** Ein Bild des Minispiels. action: E oder Knopf angetippt. */
    play(dt, held, action) {
      film(dt);
      age += dt;
      if (state === "ready") {
        lead = s - chaser.s;
        if (age > 1.25) {
          stage.say("Lauf! Fritz will deine Bratwürste!");
          go("run");
        }
      } else if (state === "run") run(dt);
      else {
        speed *= Math.exp(-dt * 6);
        s += speed * dt;
        lift = Math.max(0, lift - dt * 4);
        lead += (0.7 - lead) * (1 - Math.exp(-dt * 7));
        trail = [{ s, side, lift: 0 }];
        if (state === "caught" && age > 1.3) {
          const loot = eaten === 1 ? "eine Bratwurst" : `${eaten} Bratwürste`;
          stage.say(`Schleck, schleck! ${eaten ? `Fritz futtert ${loot}.` : "Keine Wurst, aber lieb hat er dich trotzdem."} ${reached} m, ${record ? "Rekord!" : `Rekord: ${best} m.`} Nochmal?`);
          go("over");
        } else if (state === "over" && action && age > 0.5) reset();
      }
      if (state !== "ready") follow(dt);
      const { x, z, yaw } = track.spot(s, side), low = heightAt(x, z);
      ground += (low - ground) * (1 - Math.exp(-dt * 18));
      stride += dt * (8.5 + speed * 0.95);
      runner.move(x, ground, z, yaw);
      runner.lift = lift + (state === "run" && !lift && !dive ? Math.abs(Math.cos(stride)) * 0.06 : 0);
      runner.pose = runnerPose();
      runner.pace = state === "run" ? 40 : 10;
      drawThings(dt);
      stage.watch(dt);
      const head = (state === "over" && flank > 0 ? runner.joints.head : fritz.head).getWorldPosition(at); // rechts von beiden, sonst verdeckt der Text ein Gesicht
      stage.speak(head.x, head.y + 0.25, head.z, state === "run" ? 0.09 : 0.05);
    },

    /** Bewegt Fritz und den Läufer, auch außerhalb des Minispiels. */
    update(dt) {
      clock += dt;
      const { x, z, yaw } = track.spot(chaser.s, chaser.side), running = state === "run" || (state === "caught" && age < 0.25);
      const roadside = yaw + (-Math.PI / 2) * (state === "idle" ? 1 : state === "ready" ? clamp(1 - (age - 0.5) * 2, 0, 1) : 0); // sitzt mit Blick zur Straße
      fritz.move(x, heightAt(x, z), z, roadside);
      fritz.stride = running ? stride * 0.92 : null;
      fritz.lift = chaser.lift;
      fritz.pace = running ? 14 : 7;
      if (state === "idle" || (state === "ready" && age < 0.5)) fritz.pose = SIT;
      else if (state === "ready") fritz.pose = { yaw: 0, jaw: Math.max(0, Math.sin(age * 16)) * 0.6, nod: -0.25, wag: 0.5, tail: 0.5 };
      else if (running) fritz.pose = grudge ? { jaw: 0.25 + Math.max(0, Math.sin(clock * 15)) * 0.4 } : null;
      else fritz.pose = { ...HUG, nod: 0.05 + Math.sin(clock * 9) * 0.22, yaw: Math.sin(clock * 4.5) * 0.25, tilt: Math.sin(clock * 4.5) * 0.15, jaw: 0.4, wag: 0.8 };
      fritz.update(dt, camera.position);
      runner.update(dt, camera.position);
    },
  };
}
