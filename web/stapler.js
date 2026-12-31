// Gabelstapler im Hof des Weinguts: Vier Paletten Wein müssen auf den Anhänger, auf Zeit und möglichst ohne Scherben.
// Gerechnet wird in Hofkoordinaten: x zeigt an der Garagenwand entlang zur Straße, z zum Wohnhaus. Eine Richtung yaw schaut nach (sin, cos).
// Eine Taste genügt für die Gabel, was sie tut, hängt davon ab, wo der Stapler steht (option).
import * as THREE from "three";
import { CRATE, DECK, FLOOR, WHEELS, arrow, cone, crate, forkLines, forkliftBody, forkliftFork, forkliftWheel, pallet as palletModel, slotFrame, trailer, wreck } from "./forklift.js";
import { LOOKS, addPerson } from "./people.js";
import { Model } from "./props.js";
import { blob } from "./style.js";

const YARD = { x: -240, z: 139, yaw: -0.1745 }; // Mitte des Hofs in Spielkoordinaten, hängt vom Startpunkt in config.json ab
const START = { x: 5.6, z: 0.1, yaw: -1.6 }; // hier steht der Stapler
const HOMES = [[-8.4, -3.5, 0.65], [-4.6, -3.9, -0.12], [-0.6, -3.7, 0.18], [3.5, -3.8, -0.35]]; // Paletten: x, z, Drehung
const BED = 0.72, TRAILER = { x: -0.4, z: 5, turn: 0, hx: 2.65, hz: 0.66 }; // Ladefläche: Höhe, Mitte und halbe Maße
const SLOTS = [-1.875, -0.625, 0.625, 1.875]; // Mitten der Stellplätze ab der Mitte des Anhängers
const HELPER = { x: 3.9, z: 3.5, yaw: -2.5 };
const GATE = [[7.4, 3.7], [9.6, -1.6]]; // zwischen diesen Pfeilern geht es auf die Straße

const TOP = 3.4, REVERSE = 2.6; // Meter pro Sekunde
const BASE = 1.15, LOCK = [1.15, 0.42]; // Radstand, größter Einschlag der Hinterräder im Schritt und bei voller Fahrt
const BODY = [-0.95, -0.45, 0.08], ROUND = 0.52; // Umriss: drei Kreise entlang der Achse
const AHEAD = 1.12, TIP = 1.58, HALF = 0.5; // Mitte der Ladung und Gabelspitze ab der Vorderachse, halbe Palette
const LOW = 0.05, CARRY = 0.3, HIGH = BED + 0.36, LIFT = 0.95; // Höhen der Gabel und wie schnell sie sich bewegt
const SWING = 8, CALM = 0.32, SOFT = 0.021, LIMIT = 0.2; // Schwanken der Ladung: Tempo, Dämpfung, Nachgiebigkeit. Ab LIMIT rutscht eine Kiste
const CRATES = 8, FINE = 5; // Kisten je Palette, Strafsekunden je zerbrochene Kiste
// Abstand und Höhe der Kamera, quer und hochkant. Sie schaut schräg über die Schulter (ASIDE) auf einen Punkt vor der Achse (FOCUS),
// denn von genau hinten verdeckt der Stapler seine eigene Gabel
const CAMERA = [[5, 3.5], [6.2, 4.6]], ASIDE = 0.55, FOCUS = 0.75;

const pick = (list) => list[Math.floor(Math.random() * list.length)];
const clamp = (v, low, high) => Math.max(low, Math.min(high, v));
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const quarter = (a) => a - Math.round(a / (Math.PI / 2)) * (Math.PI / 2); // eine Palette sieht von allen vier Seiten gleich aus
const minutes = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
const COS = Math.cos(YARD.yaw), SIN = Math.sin(YARD.yaw);
const world = (x, z) => [YARD.x + COS * x + SIN * z, YARD.z - SIN * x + COS * z];

/** Abstand eines Punkts zu einem gedrehten Rechteck, innen negativ. */
function box(px, pz, { x, z, turn, hx = HALF, hz = HALF }) {
  const dx = px - x, dz = pz - z, c = Math.cos(turn), s = Math.sin(turn);
  const u = Math.abs(dx * c - dz * s) - hx, v = Math.abs(dx * s + dz * c) - hz;
  return Math.hypot(Math.max(u, 0), Math.max(v, 0)) + Math.min(Math.max(u, v), 0);
}
/** Abstand zum Hofrand, dahinter negativ: das Tor zur Straße und die Kante zum Rasen. */
const EDGES = { street: (x, z) => 8.25 - 0.923 * x - 0.383 * z, lawn: (x, z) => 6.24 - 0.428 * x - 0.904 * z };

// Hindernisse für Fußgänger und Autos. Während des Spiels sind die eigenen abgeschaltet, dann rechnet room() genauer
const ring = (x, z, r) => [...world(x, z), r];
const OWN = [
  ...BODY.map((d) => ring(START.x + Math.sin(START.yaw) * d, START.z + Math.cos(START.yaw) * d, ROUND)), ring(START.x + Math.sin(START.yaw) * 1.1, START.z + Math.cos(START.yaw) * 1.1, 0.4),
  ...HOMES.map(([x, z]) => ring(x, z, 0.62)), ...[-2.4, -1.8, -1.2, -0.6, 0, 0.6, 1.2, 1.8, 2.4].map((d) => ring(TRAILER.x + d, TRAILER.z, 0.66)), ring(TRAILER.x + 3.2, TRAILER.z, 0.3),
];
const SIZES = OWN.map((s) => s[2]);
export const staplerSolids = () => [...OWN, ring(HELPER.x, HELPER.z, 0.3)];

const LINES = {
  first: "Jawoll! Und jetzt sachte rüber zum Anhänger.",
  high: "Gabel runter beim Fahren, sonst schaukelt's!",
  broken: ["Der gute Silvaner!", "Oh nein, der schöne Rotwein!", "Das war die Spätlese!", "Scherben bringen Glück, aber doch nicht so viele!", "Vorsichtig! Da ist Wein drin!"],
  placed: ["Passt wie angegossen!", "Sitzt! Schön gemacht.", "Sauber abgestellt!"],
  street: ["Halt! Die Straße ist tabu!", "Hiergeblieben, der Hof ist groß genug!"],
  lawn: ["Runter vom Rasen!", "Nicht durchs Gras, das hab ich erst gemäht!"],
  wall: ["Rumms! Das steht da schon länger!", "Obacht! Nicht den Hof umbauen!"],
  back: ["Obacht! Hinten auch mal schauen!", "Rückwärts fahren will gelernt sein!"],
  trailer: ["Nicht den Anhänger rammen!", "Langsam! Der Anhänger läuft nicht weg."],
  pallet: ["Schön gerade vor die Palette fahren!", "Mit der Gabel unter die Palette, nicht dagegen!"],
};

/** Strohhut und grüne Schürze für den Helfer, Schutzhelm für den Fahrer. */
const strawHat = () => new Model().rod(0.2, 0.014, [0, 0.235, 0], 0xe9c980, { sides: 14 }).rod(0.125, 0.09, [0, 0.285, 0], 0xf0d48e, { top: 0.1, sides: 12 }).rod(0.128, 0.026, [0, 0.256, 0], 0x5f8f4a, { sides: 12 }).build();
const apron = () => new Model().box([0.3, 0.36, 0.02], [0, 0.26, 0.158], 0x5f8f4a).box([0.36, 0.42, 0.02], [0, -0.13, 0.165], 0x5f8f4a, { shade: 0.1 }).box([0.18, 0.1, 0.016], [0, 0, 0.18], 0x4d773c).build();
const helmet = () => new Model().add(new THREE.SphereGeometry(0.143, 12, 6, 0, 6.29, 0, 1.6), 0xfff6e4, { at: [0, 0.2, -0.012] }).box([0.17, 0.014, 0.1], [0, 0.2, 0.145], 0xfff6e4).box([0.03, 0.02, 0.24], [0, 0.338, -0.012], 0xe2553f).build();

/**
 * heightAt ist die Bodenhöhe, gap(x, z) der freie Abstand zu allen Hindernissen, wallGap nur zu Häusern (alles in Spielkoordinaten).
 * cars räumt Autos aus dem Hof.
 */
export function addStapler(scene, { stage, camera, controls, heightAt, gap, wallGap, cars }) {
  const yard = new THREE.Group(), floor = heightAt(YARD.x, YARD.z), paint = new THREE.MeshLambertMaterial({ vertexColors: true });
  yard.position.set(YARD.x, floor, YARD.z);
  yard.rotation.y = YARD.yaw;
  scene.add(yard);
  const ground = (x, z) => heightAt(...world(x, z)) - floor, bedY = ground(TRAILER.x, TRAILER.z);
  const put = (geometry, parent = yard, material = paint) => {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  };
  /** Viele gleiche Dinge in einem Zeichenauftrag. */
  const many = (geometry, count, material = paint, parent = yard) => {
    const mesh = new THREE.InstancedMesh(geometry, material, count);
    mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    parent.add(mesh);
    return mesh;
  };

  const vehicle = new THREE.Group(), fork = new THREE.Group();
  yard.add(vehicle);
  vehicle.add(fork);
  put(forkliftBody(), vehicle);
  put(forkliftFork(), fork);
  const wheels = many(forkliftWheel(), 4, paint, vehicle), shade = blob(1.7, 3.1);
  shade.position.z = -0.5;
  vehicle.add(shade);
  const load = put(trailer(TRAILER.hx * 2, TRAILER.hz * 2, BED, SLOTS));
  load.position.set(TRAILER.x, bedY, TRAILER.z);
  load.castShadow = true;
  const frame = put(slotFrame(), yard, new THREE.MeshBasicMaterial({ color: 0xffffff })), pointer = put(arrow(), yard, new THREE.MeshLambertMaterial({ vertexColors: true, emissive: 0x7a5a10 }));
  const lines = put(forkLines(), vehicle, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.55, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 }));
  const patch = blob(1.5, 1.5), total = HOMES.length * CRATES;
  const woods = many(palletModel(), HOMES.length), patches = many(patch.geometry, HOMES.length, patch.material), boxes = many(crate(), total), wrecks = many(wreck(), total);
  const puddles = many(new THREE.CircleGeometry(0.62, 11).rotateX(-Math.PI / 2), total, new THREE.MeshLambertMaterial({ color: 0x8a1f3c, transparent: true, opacity: 0.72, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -5, polygonOffsetUnits: -5 }));
  const cones = many(cone(), 5);
  for (let i = 0; i < 5; i++) {
    const k = (i + 0.5) / 5, x = GATE[0][0] + (GATE[1][0] - GATE[0][0]) * k, z = GATE[0][1] + (GATE[1][1] - GATE[0][1]) * k;
    cones.setMatrixAt(i, new THREE.Matrix4().makeTranslation(x, ground(x, z), z));
  }

  const [hx, hz] = world(HELPER.x, HELPER.z);
  const helper = addPerson(scene, { x: hx, y: heightAt(hx, hz), z: hz, yaw: YARD.yaw + HELPER.yaw, lively: true }, LOOKS.cellar);
  put(strawHat(), helper.joints.head);
  put(apron(), helper.joints.chest);
  const driver = addPerson(scene, { x: hx, y: 0, z: hz, yaw: 0, size: 0.92, lively: true, grounded: false }, LOOKS.runner);
  put(helmet(), driver.joints.head);
  driver.shown = false;
  driver.pace = 14;

  // Ablauf: idle -> drive (die Uhr läuft ab dem ersten Gasgeben) -> over
  let state = "idle", age = 0, clock = 0, playing = false, dirty = true, was = false, restore = null, best = Infinity;
  let time = 0, running = false, broken = 0, shown = "", talk = 0, warned = false, mood = "", moodAge = 0;
  const truck = { x: 0, z: 0, yaw: 0 }, sway = { x: 0, z: 0, vx: 0, vz: 0 }; // sway: Neigung der Ladung, x nach links, z nach vorn
  let speed = 0, steering = 0, spin = 0, height = LOW, goal = LOW, calm = 0, before = [0, 0], cause = "";
  let pallets = [], cargo = null, dropping = null, falling = [], shards = []; // cargo: Palette auf der Gabel samt Lage {pallet, ahead, left, turn}, face: welche Seite vorn ist
  let distance = CAMERA[0][0], view = 0, rise = 0;
  const head = new THREE.Vector3(), spot = new THREE.Vector3(), base = new THREE.Matrix4(), part = new THREE.Matrix4(), euler = new THREE.Euler(0, 0, 0, "YXZ"), turnBy = new THREE.Quaternion(), size = new THREE.Vector3();

  function say(text, feel = "") {
    stage.say(text);
    talk = 3.6;
    if (feel) [mood, moodAge] = [feel, 0];
  }
  function showScore() {
    const text = `<b>Paletten ${pallets.filter((p) => p.slot >= 0).length}/${pallets.length}</b><i class="crate"></i><b>${total - broken}</b><b>${minutes(time)}</b>`;
    if (text !== shown) stage.score((shown = text));
  }
  /** Alles zurück auf Anfang. */
  function arrange() {
    Object.assign(truck, START);
    Object.assign(sway, { x: 0, z: 0, vx: 0, vz: 0 });
    speed = steering = broken = time = 0;
    height = goal = LOW;
    before = [0, 0];
    running = warned = false;
    pallets = HOMES.map(([x, z, turn]) => ({ x, z, turn, y: ground(x, z), slot: -1, crates: Array(CRATES).fill(true) }));
    cargo = dropping = null;
    falling = [];
    shards = [];
    mood = "";
    dirty = true;
  }
  function reset() {
    arrange();
    showScore();
    stage.hint(true);
    say("Servus! Vier Paletten müssen auf den Anhänger. Aber sachte, da ist Wein drin!");
    state = "drive";
    age = 0;
  }
  function finish() {
    const sum = time + broken * FINE, record = sum < best, last = best;
    best = Math.min(best, sum);
    const loss = broken ? `${broken} ${broken === 1 ? "Kiste" : "Kisten"} kaputt, macht ${broken * FINE} Strafsekunden: ${minutes(sum)}.` : "Und keine einzige Scherbe!";
    say(`Alles drauf in ${minutes(time)}! ${loss} ${last === Infinity ? "" : record ? "Rekord! " : `Rekord: ${minutes(best)}. `}Nochmal?`, broken > total / 3 ? "shock" : "cheer");
    talk = Infinity;
    stage.hint(false);
    state = "over";
    age = 0;
  }

  /** Punkt vor (ahead) und links (left) der Vorderachse. */
  const from = (x, z, yaw, ahead, left = 0) => [x + Math.sin(yaw) * ahead + Math.cos(yaw) * left, z + Math.cos(yaw) * ahead - Math.sin(yaw) * left];
  /** Lage einer Palette, vom Stapler aus gesehen: Meter voraus, Meter links, Verdrehung. */
  function seen(p, x = truck.x, z = truck.z, yaw = truck.yaw) {
    const dx = p.x - x, dz = p.z - z, s = Math.sin(yaw), c = Math.cos(yaw);
    return { ahead: dx * s + dz * c, left: dx * c - dz * s, turn: quarter(p.turn - yaw) };
  }
  const straight = ({ left, turn }) => Math.abs(left) < 0.27 && Math.abs(turn) < 0.32;

  /** Freier Abstand rund um den Stapler an dieser Stelle, negativ bei Berührung. In cause steht, was am nächsten ist. */
  function room(x, z, yaw) {
    let free = Infinity;
    const near = (value, why) => { if (value < free) [free, cause] = [value, why]; };
    const open = ([px, pz], r) => {
      for (const why in EDGES) near(EDGES[why](px, pz) - r, why);
      near(gap(...world(px, pz)) - r, Math.hypot(px - HELPER.x, pz - HELPER.z) < r + 0.5 ? "helper" : "wall");
    };
    for (const d of BODY) {
      const p = from(x, z, yaw, d);
      open(p, ROUND);
      near(box(...p, TRAILER) - ROUND, "trailer");
      for (const other of pallets) if (other !== cargo?.pallet && other.slot < 0) near(box(...p, other) - ROUND, other);
    }
    if (cargo) {
      const p = from(x, z, yaw, AHEAD);
      open(p, 0.56);
      if (height < BED + LOW) near(box(...p, TRAILER) - HALF, "trailer");
      for (const other of pallets) if (other !== cargo.pallet && (other.slot < 0 ? height < 0.95 : height > BED - 0.1)) near(Math.hypot(p[0] - other.x, p[1] - other.z) - 0.98, other);
    } else for (const left of [-0.25, 0.25]) {
      const p = from(x, z, yaw, TIP, left);
      open(p, 0.08);
      if (height < BED - 0.1) near(box(...p, TRAILER) - 0.06, "trailer");
      for (const other of pallets) if (Math.abs(height - LOW - (other.slot < 0 ? 0 : BED)) < 0.25 && !straight(seen(other, x, z, yaw))) near(box(...p, other), other);
    }
    return free;
  }

  /** Eine Kiste rutscht von der Palette, am ehesten oben und auf der Seite (dx, dz). */
  function spill(p, dx, dz) {
    const c = Math.cos(p.turn), s = Math.sin(p.turn), layer = p.crates.some((full, i) => full && i > 3) ? 1 : 0;
    let found = -1, far = -Infinity;
    for (let i = layer * 4; i < layer * 4 + 4; i++) {
      if (!p.crates[i]) continue;
      const [x, z] = corner(i), reach = (x * c + z * s) * dx + (z * c - x * s) * dz;
      if (reach > far) [found, far] = [i, reach];
    }
    if (found < 0) return;
    p.crates[found] = false;
    broken++;
    const [x, z] = corner(found), push = 1.3 / (Math.hypot(dx, dz) || 1), v = p === cargo?.pallet ? speed * Math.cos(steering) : 0;
    falling.push({
      x: p.x + x * c + z * s, y: p.y + DECK + layer * CRATE, z: p.z + z * c - x * s, turn: p.turn, tip: 0,
      vx: dx * push + Math.sin(truck.yaw) * v, vy: 0.9, vz: dz * push + Math.cos(truck.yaw) * v, ax: dz * push * 2.4, az: -dx * push * 2.4,
    });
  }
  /** Platz der Kiste i auf der Palette, vier je Lage. */
  const corner = (i) => [(i & 1 ? 1 : -1) * 0.242, (i & 2 ? 1 : -1) * 0.242];

  function crash(hard) {
    if (typeof cause === "object") {
      if (hard > 1.6) spill(cause, Math.sin(truck.yaw) * Math.sign(speed), Math.cos(truck.yaw) * Math.sign(speed));
      say(pick(LINES.pallet));
    } else if (cause === "helper") say("Obacht! Meine Zehen!", "shock");
    else say(pick(LINES[cause === "wall" && speed < 0 ? "back" : cause]));
    sway.vz += Math.sign(speed) * hard * 0.75;
  }

  function move(dt, gas, steer) {
    const back = gas * speed < 0;
    if (back) {
      const braked = speed + Math.sign(gas) * (cargo ? 4 : 5.5) * dt;
      speed = braked * speed < 0 ? 0 : braked;
    } else if (gas) speed += Math.sign(gas) * 3.4 * Math.max(-1, 1 - Math.abs(speed) / ((gas > 0 ? TOP : REVERSE) * Math.abs(gas))) * dt;
    else speed -= Math.sign(speed) * Math.min(Math.abs(speed), 2.6 * dt);
    const lock = LOCK[0] + (LOCK[1] - LOCK[0]) * clamp((Math.abs(speed) - 1.3) / (TOP - 1.3), 0, 1);
    steering += (steer * lock - steering) * (1 - Math.exp(-dt * (cargo ? 4 : 7)));

    // Angetrieben und gelenkt wird hinten, die Vorderachse rollt geradeaus. Deshalb dreht er sich fast auf der Stelle
    const ahead = speed * Math.cos(steering), turn = (-speed * Math.sin(steering)) / BASE;
    if (Math.abs(speed) > 0.01) {
      const now = room(truck.x, truck.z, truck.yaw);
      let moved = false;
      for (const nudge of [0, 0.02, -0.02, 0.05, -0.05]) { // streift er etwas, dreht er sich daran entlang
        const yaw = truck.yaw + turn * dt + nudge, x = truck.x + Math.sin(yaw) * ahead * dt, z = truck.z + Math.cos(yaw) * ahead * dt, free = room(x, z, yaw);
        if (free < 0 && free <= now) continue;
        Object.assign(truck, { x, z, yaw });
        spin += ahead * dt;
        if (nudge) speed -= speed * Math.min(1, dt * 4);
        moved = true;
        break;
      }
      if (!moved) {
        room(truck.x + Math.sin(truck.yaw) * ahead * dt, truck.z + Math.cos(truck.yaw) * ahead * dt, truck.yaw + turn * dt);
        const hard = Math.abs(speed);
        if (hard > 1) crash(hard);
        speed = hard > 1 ? -speed * 0.2 : 0;
        before = [speed * Math.cos(steering), (-speed * Math.sin(steering) * AHEAD) / BASE];
        return;
      }
    }
    // Wie stark die Ladung beschleunigt wird, nach vorn und nach links
    const swing = turn * AHEAD, front = (ahead - before[0]) / dt - turn * swing, left = (swing - before[1]) / dt + turn * ahead;
    before = [ahead, swing];
    return [front, left];
  }

  /** Die Ladung schwankt wie ein weiches Pendel, oben stärker als unten. */
  function balance(dt, [front, left] = [0, 0]) {
    if (!cargo) return Object.assign(sway, { x: 0, z: 0, vx: 0, vz: 0 });
    const soft = SOFT * (1 + 0.8 * clamp((height - CARRY) / (HIGH - CARRY), 0, 1));
    for (const [at, v, push] of [["x", "vx", left], ["z", "vz", front]]) {
      sway[v] += (SWING * SWING * (-clamp(push, -12, 12) * soft - sway[at]) - 2 * CALM * SWING * sway[v]) * dt;
      sway[at] += sway[v] * dt;
    }
    const tilt = Math.hypot(sway.x, sway.z);
    calm += dt;
    if (tilt < LIMIT || calm < 0.7) return; // danach hat die nächste Kiste kurz Ruhe
    calm = 0;
    const s = Math.sin(truck.yaw), c = Math.cos(truck.yaw);
    spill(cargo.pallet, (sway.x * c + sway.z * s) / tilt, (sway.z * c - sway.x * s) / tilt);
    for (const key in sway) sway[key] *= 0.35;
  }

  /** Freier Stellplatz, der der Palette auf der Gabel am nächsten ist, und ob sie genau genug darüber schwebt. */
  function slotBelow() {
    const { x, z, turn } = cargo.pallet, open = SLOTS.map((s, i) => i).filter((i) => !pallets.some((p) => p.slot === i));
    const slot = open.reduce((a, b) => (Math.abs(TRAILER.x + SLOTS[b] - x) < Math.abs(TRAILER.x + SLOTS[a] - x) ? b : a)), at = TRAILER.x + SLOTS[slot];
    return { slot, x: at, z: TRAILER.z, fits: Math.abs(at - x) < 0.36 && Math.abs(TRAILER.z - z) < 0.45 && Math.abs(quarter(turn)) < 0.36 };
  }
  const liftable = (p) => {
    const at = seen(p);
    return p.slot < 0 && straight(at) && at.ahead > 0.9 && at.ahead < 1.42;
  };

  /** Was die Taste gerade tut: {name, run} oder nichts. */
  function option() {
    if (state === "over") return age > 0.6 && { name: "Nochmal", run: reset };
    if (state !== "drive" || dropping || Math.abs(height - goal) > 0.1) return null;
    if (!cargo) {
      const p = height < 0.1 && pallets.find(liftable);
      return p && { name: "Heben", run() {
        const at = seen(p);
        cargo = { pallet: p, ...at, face: p.turn - truck.yaw - at.turn };
        goal = CARRY;
        if (!broken && pallets.every((q) => q.slot < 0)) say(LINES.first);
        stage.hint(false);
      } };
    }
    const { pallet: p } = cargo, away = box(p.x, p.z, TRAILER);
    if (goal === CARRY) return away < 1.8 ? { name: "Gabel hoch", run: () => (goal = HIGH) } : { name: "Absetzen", run: () => ([dropping, goal] = [{ slot: -1 }, LOW]) };
    const below = slotBelow();
    if (below.fits) return { name: "Abladen", run: () => ([dropping, goal] = [below, BED + LOW]) };
    return away > 0.75 && pallets.every((q) => q === p || q.slot >= 0 || Math.hypot(q.x - p.x, q.z - p.z) > 1.1) && { name: "Gabel runter", run: () => (goal = CARRY) };
  }

  /** Gabel und die Palette darauf. */
  function hoist(dt) {
    height += clamp(goal - height, -LIFT * dt, LIFT * dt);
    if (!cargo) {
      // Nach dem Abladen erst zurücksetzen, dann senkt sich die Gabel von selbst
      const over = [0.75, TIP].some((d) => box(...from(truck.x, truck.z, truck.yaw, d), TRAILER) < 0.1);
      goal = over && height > LOW + 0.1 ? height : LOW;
      return;
    }
    const { pallet: p } = cargo, k = 1 - Math.exp(-dt * 6);
    p.y = ground(truck.x, truck.z) + height - LOW;
    if (dropping?.slot >= 0) {
      p.x += (dropping.x - p.x) * k * 1.6;
      p.z += (dropping.z - p.z) * k * 1.6;
      p.turn -= quarter(p.turn) * k * 1.6;
    } else {
      cargo.ahead += (AHEAD - cargo.ahead) * k;
      cargo.left -= cargo.left * k;
      cargo.turn -= cargo.turn * k;
      [p.x, p.z] = from(truck.x, truck.z, truck.yaw, cargo.ahead, cargo.left);
      p.turn = truck.yaw + cargo.face + cargo.turn;
    }
    if (!dropping || Math.abs(height - goal) > 0.005) return;
    if (dropping.slot >= 0) {
      Object.assign(p, { x: dropping.x, z: dropping.z, y: bedY + BED, turn: Math.round(p.turn / (Math.PI / 2)) * (Math.PI / 2), slot: dropping.slot });
      const open = pallets.filter((q) => q.slot < 0).length;
      if (open) say(`${pick(LINES.placed)} ${open > 1 ? `Noch ${open}.` : "Eine noch!"}`, "cheer");
    } else p.y = ground(p.x, p.z);
    cargo = dropping = null;
    if (pallets.every((q) => q.slot >= 0)) finish();
  }

  /** Fallende Kisten. */
  function tumble(dt) {
    falling = falling.filter((f) => {
      f.vy -= 9.8 * dt;
      f.x += f.vx * dt;
      f.y += f.vy * dt;
      f.z += f.vz * dt;
      f.tip = Math.min(1.2, f.tip + dt * 1.6);
      const on = box(f.x, f.z, TRAILER) < 0 ? bedY + BED : ground(f.x, f.z);
      if (f.y > on) return true;
      shards.push({ x: f.x, y: on + 0.012, z: f.z, turn: clock * 5, age: 0 });
      say(pick(LINES.broken), "shock");
      return false;
    });
    for (const s of shards) s.age += dt;
  }

  /** Kamera hinter dem Stapler. Vor Hauswänden rückt sie heran und schaut steiler von oben. */
  function film(dt, fresh = false) {
    const [far, up] = CAMERA[camera.aspect < 1 ? 1 : 0], ease = (rate) => (fresh ? 1 : 1 - Math.exp(-dt * rate)), focus = from(truck.x, truck.z, truck.yaw, FOCUS);
    view += wrap(truck.yaw + ASIDE - view) * ease(3.6);
    rise += (clamp((height - CARRY) / (HIGH - CARRY), 0, 1) - rise) * ease(3);
    let free = 1;
    while (free < far && wallGap(...world(...from(...focus, view, -free - 0.3))) > 0.45) free += 0.2;
    free = Math.min(free, far);
    distance += (free - distance) * ease(free < distance ? 12 : 2.5);
    const [wx, wz] = world(...from(...focus, view, -distance)), high = up + rise * 0.6 + (far - distance) * 0.6, target = 0.85 + rise * 0.3;
    return [wx, floor + ground(truck.x, truck.z) + high, wz, YARD.yaw + view + Math.PI, -Math.atan2(high - target, distance)];
  }

  function draw() {
    const { x, z, yaw } = truck, y = ground(x, z);
    vehicle.position.set(x, y, z);
    vehicle.rotation.y = yaw;
    fork.position.y = height;
    WHEELS.forEach(([wx, wz, r], i) => {
      part.compose(spot.set(wx, r, wz), turnBy.setFromEuler(euler.set((spin / r) % 6.283, i > 1 ? steering : 0, 0)), size.set(1, r, r));
      wheels.setMatrixAt(i, part);
    });
    let n = 0;
    pallets.forEach((p, i) => {
      const held = p === cargo?.pallet, facing = held ? yaw : p.turn;
      base.makeRotationFromEuler(euler.set(held ? sway.z * 0.5 : 0, facing, held ? -sway.x * 0.5 : 0)).setPosition(p.x, p.y, p.z);
      woods.setMatrixAt(i, part.makeRotationY(p.turn - facing).premultiply(base));
      const c = Math.cos(p.turn - facing), s = Math.sin(p.turn - facing);
      p.crates.forEach((full, k) => {
        if (!full) return;
        const [u, v] = corner(k), layer = k >> 2, lean = held ? 0.35 * (layer + 0.4) : 0, twist = ((i * 5 + k * 3) % 7) * 0.012 - 0.036;
        part.makeRotationY(p.turn - facing + twist).setPosition(u * c + v * s + sway.x * lean, DECK + layer * CRATE, v * c - u * s + sway.z * lean);
        boxes.setMatrixAt(n++, part.premultiply(base));
      });
      const low = p.slot < 0 ? ground(p.x, p.z) : bedY + BED;
      patches.setMatrixAt(i, part.makeRotationY(p.turn).setPosition(p.x, low - (p.slot < 0 ? 0 : 0.03), p.z));
    });
    for (const f of falling) boxes.setMatrixAt(n++, part.makeRotationFromEuler(euler.set(f.ax * f.tip, f.turn, f.az * f.tip)).setPosition(f.x, f.y, f.z));
    boxes.count = n;
    shards.forEach((s, i) => {
      wrecks.setMatrixAt(i, part.makeRotationY(s.turn).setPosition(s.x, s.y, s.z));
      const wide = 0.25 + 0.95 * (1 - Math.exp(-s.age * 2.2));
      puddles.setMatrixAt(i, part.makeRotationY(s.turn).scale(size.set(wide, 1, wide * 0.8)).setPosition(s.x, s.y + 0.003, s.z));
    });
    wrecks.count = puddles.count = shards.length;
    wrecks.visible = puddles.visible = shards.length > 0;
    for (const mesh of [wheels, woods, boxes, patches, wrecks, puddles]) mesh.instanceMatrix.needsUpdate = true;

    // Wegweiser: Pfeil über der nächsten Palette oder dem nächsten freien Platz, Rahmen beim Einweisen
    const guide = state === "drive" && !dropping, below = guide && cargo && slotBelow();
    frame.visible = Boolean(below) && (goal === HIGH || Math.hypot(below.x - x, below.z - z) < 4);
    if (below) frame.position.set(below.x, bedY + BED + 0.02, below.z);
    if (below) frame.material.color.setHex(below.fits ? 0x6fd04f : 0xffd23e);
    const next = guide && (below || pallets.filter((p) => p.slot < 0).reduce((a, p) => (!a || Math.hypot(p.x - x, p.z - z) < Math.hypot(a.x - x, a.z - z) ? p : a), null));
    pointer.visible = Boolean(next) && !frame.visible && !(next && !below && liftable(next));
    if (next) pointer.position.set(next.x, (below ? bedY + BED + 0.35 : next.y + 1.2) + Math.abs(Math.sin(clock * 3)) * 0.22, next.z);
    pointer.rotation.y = clock * 1.4;
    const ahead = !cargo && pallets.some((p) => p.slot < 0 && straight(seen(p)) && seen(p).ahead > 0.9 && seen(p).ahead < 3.4);
    lines.visible = playing && guide && !cargo && height < 0.2; // Hilfslinien vor der Gabel, grün heißt: einfach geradeaus
    lines.material.color.setHex(ahead ? 0x6fd04f : 0xffffff);
    cones.visible = playing;
    yard.updateMatrixWorld();
  }

  /** Haltung des Helfers: weist ein, jubelt oder schlägt die Hände über dem Kopf zusammen. */
  function helperPose() {
    helper.lift = 0;
    if (state === "idle") return null;
    if (mood === "shock" && moodAge < 1.8) return { bend: 0.12, rx: -2.5, lx: -2.5, rz: 0.42, lz: -0.42, re: -1.25, le: -1.25, tilt: 0.1 };
    if (state === "over" || (mood === "cheer" && moodAge < 1.6)) {
      helper.lift = Math.abs(Math.sin(clock * 6.5)) * 0.12;
      return { rz: -2.6, lz: 2.6, re: -0.25, le: -0.25 };
    }
    if (cargo && goal === HIGH) { // Einweisen
      const wave = Math.sin(clock * 6) * 0.4;
      return { rx: -1.35, lx: -1.35, rz: -0.15, lz: 0.15, re: -0.95 + wave, le: -0.95 + wave };
    }
    return { rx: 0.35, rz: -0.75, re: -1.75, lx: 0.35, lz: 0.75, le: -1.75 }; // Hände in den Hüften
  }

  function leave() {
    playing = false;
    state = "idle";
    driver.shown = false;
    driver.update(0, camera.position);
    arrange();
    OWN.forEach((s, i) => (s[2] = SIZES[i]));
    restore();
  }
  arrange();

  return {
    greet: "Gabelstapler fahren",
    place: { name: "Gabelstapler", icon: "fork", x: YARD.x, z: YARD.z }, // Zeichen auf der Karte
    get playing() { return playing; },
    near(x, z) {
      return [START, HELPER].some((p) => {
        const [px, pz] = world(p.x, p.z);
        return Math.hypot(x - px, z - pz) < 2.5;
      });
    },
    start() {
      const back = { x: camera.position.x, z: camera.position.z, yaw: camera.rotation.y };
      playing = true;
      restore = cars.clear((x, z) => Math.hypot(x - YARD.x, z - YARD.z) < 17);
      for (const s of OWN) s[2] = -Infinity;
      was = true;
      stage.open({
        x: back.x, z: back.z, yaw: 0, pitch: 0, room: [0, 0], fov: [62, 80], drive: true, leave, back,
        help: ["W und S: fahren. A und D: lenken. E: Gabel heben und senken.", "Linker Daumen: fahren und lenken. Rechts der Knopf: Gabel."],
      });
      stage.aiming(false);
      driver.shown = true;
      reset();
      stage.carry(...film(0, true));
    },
    /** Beschriftung für den Aktionsknopf. */
    get prompt() { return option()?.name; },

    /** Ein Bild des Minispiels. held: Maustaste, E oder Leertaste gedrückt, action: E oder Knopf angetippt. */
    play(dt, held, action) {
      age += dt;
      moodAge += dt;
      const tap = action || (!controls.touching && held && !was);
      was = held;
      if (tap) option()?.run?.();
      const { gas, steer } = state === "drive" && !dropping ? controls.drive() : { gas: 0, steer: 0 };
      if (gas) running = true;
      if (running && state === "drive") time += dt;
      if (dropping) speed = 0;
      balance(dt, move(dt, gas, steer));
      hoist(dt);
      tumble(dt);
      if (cargo && goal === HIGH && !warned && Math.abs(speed) > 1.8 && box(cargo.pallet.x, cargo.pallet.z, TRAILER) > 1.5) {
        warned = true;
        say(LINES.high);
      }
      if (talk > 0 && (talk -= dt) <= 0) stage.say("");
      showScore();
      stage.carry(...film(dt));
      stage.watch(dt);

      // Die Sprechblase hängt am Helfer. Ist er nicht im Bild, steht sie links oben
      camera.updateMatrixWorld();
      helper.joints.head.getWorldPosition(head);
      spot.copy(head).project(camera);
      if (spot.z > 1 || Math.abs(spot.x) > 0.9 || Math.abs(spot.y) > 0.85) {
        const tall = Math.tan((camera.fov * Math.PI) / 360) * 4;
        camera.localToWorld(head.set(-0.95 * tall * camera.aspect, 0.55 * tall, -4));
        stage.speak(head.x, head.y, head.z, 0);
      } else stage.speak(head.x, head.y + 0.25, head.z, 0.03);
    },

    /** Bewegt Helfer und Fahrer, zeichnet den Hof, auch außerhalb des Minispiels. */
    update(dt) {
      clock += dt;
      yard.visible = Math.hypot(camera.position.x - YARD.x, camera.position.z - YARD.z) < 130;
      if (yard.visible && (playing || dirty)) {
        draw();
        dirty = false;
      }
      const [x, z] = world(truck.x, truck.z), y = floor + ground(truck.x, truck.z);
      helper.pose = helperPose();
      helper.update(dt, playing ? head.set(x, y + 1.6, z) : camera.position);
      if (!playing) return;
      const [px, pz] = world(...from(truck.x, truck.z, truck.yaw, -0.1));
      driver.move(px, y + FLOOR, pz, YARD.yaw + truck.yaw);
      driver.pose = {
        bend: 0.06, lean: -steering * 0.1, yaw: speed < -0.2 ? 1.1 : -steering * 0.5, tilt: speed < -0.2 ? 0 : 0.18, rt: -1.45, rk: 1.4, lt: -1.45, lk: 1.4,
        rx: -1.0 - steering * 0.2, lx: -1.0 + steering * 0.2, rz: 0.14, lz: -0.14, re: -0.62, le: -0.62,
      };
      driver.update(dt, camera.position);
    },
  };
}
