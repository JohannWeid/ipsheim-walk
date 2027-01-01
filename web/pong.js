// Bierpong vor der Kaubenheimer Straße 11: ansprechen, dann abwechselnd je ein Wurf. Wer zuerst alle Becher des anderen trifft, gewinnt.
// Vorher wählt man die Stufe (LEVELS).
// Wessen Becher getroffen wird, der trinkt ihn aus und zielt danach schlechter (siehe tipsy.js).
// Gerechnet wird in Tischkoordinaten: Ursprung am Boden unter der Tischmitte, +z zeigt zum Spieler.
import * as THREE from "three";
import { LOOKS, SIPPING, addPerson } from "./people.js";
import { Model } from "./props.js";
import { createTipsy } from "./tipsy.js";

const SPOT = { x: -85.2, z: -362.84, yaw: 0.495 }; // Tischmitte in Spielkoordinaten
const STAND = 2.05, BUDDY = -1.45; // Plätze der beiden entlang des Tischs
const TOP = 0.76, WIDE = 0.36, LONG = 1; // Tischhöhe, halbe Breite und Länge
const CUP = 0.13, MOUTH = 0.064, BALL = 0.024, RIM = TOP + CUP; // Becherhöhe, Öffnung und Ball (Radien)
const GRAVITY = 9.81, STEP = 1 / 240;
const CHARGE = 1.5; // Sekunden bis zur vollen Kraft
const REACH = [0.95, 2.65]; // Wurfweite bei leerer und voller Kraft
const SKILL = 0.36; // Trefferquote des Gegners, nüchtern
const HAND = 0.035; // so weit wackelt die eigene Hand mit vollem Schwips, in Bogenmaß
const SIP = [0.45, 1.6]; // von wann bis wann nach dem Treffer getrunken wird
const YOU = 1, HIM = -1;
// Stufen: Zahl der Becher des Gegners (1 bis 6), ein einzelner steht in der Mitte. Der Spieler hat immer sechs
const LEVELS = [
  { name: "Normal", note: "Jeder hat sechs Becher", cups: 6, start: "Alles klar, jeder sechs Becher. Du fängst an.", won: "Alle weg! Du hast gewonnen. Revanche?" },
  { name: "Phil", note: "Er hat nur einen Becher", cups: 1, start: "Stufe Phil, ich stell nur einen hin. Du fängst an.", won: "Das war mein einziger! Du hast gewonnen. Revanche?" },
];

const pick = (list) => list[Math.floor(Math.random() * list.length)];
const world = (z, x = 0) => [SPOT.x + Math.sin(SPOT.yaw) * z + Math.cos(SPOT.yaw) * x, SPOT.z + Math.cos(SPOT.yaw) * z - Math.sin(SPOT.yaw) * x];

/** Hindernisse [x, z, Radius] für Fußgänger und Autos. */
export const pongSolids = () => [[...world(BUDDY), 0.3], ...[-0.7, 0, 0.7].map((z) => [...world(z), 0.42])];

/** Anfangsgeschwindigkeit, mit der ein Ball von from aus genau bei to landet. */
export function launch(from, to, out = new THREE.Vector3()) {
  const t = 0.52 + 0.13 * Math.hypot(to.x - from.x, to.z - from.z);
  return out.set((to.x - from.x) / t, (to.y - from.y) / t + (GRAVITY * t) / 2, (to.z - from.z) / t);
}

function tableModel() {
  const m = new Model().box([WIDE * 2, 0.045, LONG * 2], [0, TOP - 0.0225, 0], 0x3f8f86), white = 0xfff6e4;
  for (const s of [-1, 1]) {
    m.box([WIDE * 2, 0.004, 0.03], [0, TOP, s * (LONG - 0.015)], white).box([0.03, 0.004, LONG * 2], [s * (WIDE - 0.015), TOP, 0], white);
    for (const z of [-0.8, 0.8]) m.box([0.05, TOP - 0.04, 0.05], [s * 0.29, (TOP - 0.04) / 2, z], 0x8a6248);
    m.box([0.03, 0.05, 1.6], [s * 0.29, 0.3, 0], 0x8a6248);
  }
  return m.box([WIDE * 2, 0.004, 0.02], [0, TOP, 0], white).build();
}
const cupModel = () => new Model()
  .add(new THREE.CylinderGeometry(MOUTH, 0.046, CUP, 12, 1, true), 0xdb4438, { at: [0, CUP / 2, 0], shade: 0.18 })
  .add(new THREE.CylinderGeometry(MOUTH - 0.003, 0.044, CUP, 12, 1, true).toNonIndexed().scale(-1, 1, 1), 0xfff3e2, { at: [0, CUP / 2, 0] })
  .add(new THREE.TorusGeometry(MOUTH, 0.005, 4, 12).rotateX(Math.PI / 2), 0xfff6ea, { at: [0, CUP, 0] })
  .add(new THREE.CircleGeometry(0.057, 12).rotateX(-Math.PI / 2), 0xf0b03a, { at: [0, CUP * 0.7, 0] }).build();

/** heightAt ist die Bodenhöhe, eye die Augenhöhe des Spielers, tipsy sein Schwips. */
export function addPong(scene, { stage, camera, controls, heightAt, eye, tipsy }) {
  const [hisX, hisZ] = world(BUDDY), [yourX, yourZ] = world(STAND);
  const buddy = addPerson(scene, { x: hisX, y: heightAt(hisX, hisZ), z: hisZ, yaw: SPOT.yaw }, LOOKS.buddy);
  const table = new THREE.Group(), plain = new THREE.MeshLambertMaterial({ vertexColors: true }), hisTipsy = createTipsy();
  const mug = new THREE.Mesh(cupModel().rotateX(Math.PI / 2), plain); // in seiner Hand, wenn er trinkt
  mug.visible = false;
  buddy.joints.right.hand.add(mug);
  table.position.set(SPOT.x, heightAt(SPOT.x, SPOT.z), SPOT.z);
  table.rotation.y = SPOT.yaw;
  const board = new THREE.Mesh(tableModel(), plain), glasses = new THREE.InstancedMesh(cupModel(), plain, 12);
  board.castShadow = board.receiveShadow = glasses.castShadow = true;
  const sphere = new THREE.Mesh(new THREE.IcosahedronGeometry(BALL, 2), new THREE.MeshLambertMaterial({ color: 0xff9a3e, emissive: 0x5a2a08 }));
  const spot = new THREE.Mesh(new THREE.CircleGeometry(BALL * 1.3, 12).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x2c2646, transparent: true, opacity: 0.4, depthWrite: false }));
  const line = new Model();
  for (let d = 0.66; d < 1.8; d += 0.12) line.box([0.014, 0.002, 0.06], [0, 0, -d], 0xffffff);
  const guide = new THREE.Mesh(line.build(), new THREE.MeshBasicMaterial({ color: 0xfff6e4, transparent: true, opacity: 0.75 }));
  sphere.visible = spot.visible = guide.visible = false;
  table.add(board, glasses, sphere, spot, guide);
  scene.add(table);

  // Je Seite ein Dreieck aus 3, 2 und 1 Bechern, die Spitze zeigt zur Mitte
  const cups = [];
  for (const side of [YOU, HIM]) for (let row = 0; row < 3; row++) for (let i = 0; i < 3 - row; i++)
    cups.push({ side, x: (i - (2 - row) / 2) * 0.137, z: side * (0.88 - row * 0.119), out: 0, used: true });
  const rival = cups.filter((c) => c.side === HIM), first = { x: rival[0].x, z: rival[0].z };
  let level = LEVELS[0];
  const left = (side) => cups.filter((c) => c.side === side && c.used && !c.out).length;
  /** Stellt die Becher für die gewählte Stufe auf. */
  function rack() {
    rival.forEach((c, i) => (c.used = i < level.cups));
    Object.assign(rival[0], level.cups === 1 ? { x: 0, z: -0.761 } : first);
    for (const c of cups) c.out = 0;
    drawCups();
    showScore();
  }
  const matrix = new THREE.Matrix4(), scale = new THREE.Vector3(), place = new THREE.Vector3(), tip = new THREE.Quaternion(), across = new THREE.Vector3(1, 0, 0);
  function drawCups() {
    cups.forEach((c, i) => {
      const k = c.out * c.out * (3 - 2 * c.out);
      place.set(c.x, TOP + c.out * 0.25, c.z);
      if (c.side === YOU) place.lerp(target.set(0, eye - 0.2, STAND - 0.34), k); // der eigene kommt an den Mund
      tip.setFromAxisAngle(across, c.side === YOU ? k * k * 1.3 : 0);
      scale.setScalar(!c.used ? 1e-4 : Math.max(1e-4, c.side === YOU ? Number(c.out < 1) : 1 - c.out));
      glasses.setMatrixAt(i, matrix.compose(place, tip, scale));
    });
    glasses.instanceMatrix.needsUpdate = true;
  }

  function showScore() {
    const row = (side) => cups.filter((c) => c.side === side && c.used).map((c) => `<i${c.out ? ' class="gone"' : ""}></i>`).join("");
    stage.score(`<b>Du</b>${row(YOU)}<span></span>${row(HIM)}<b>Er</b>`);
  }

  // Ablauf: choose (Stufe wählen), dann aim (Spieler zielt) -> fly -> wait -> his (Gegner holt aus) -> fly -> wait -> aim, am Ende over
  let state = "choose", age = 0, asked = false, turn = YOU, thrown = 0, playing = false;
  let landed = null, bounced = 0, resting = 0, throwing = 0, cheer = false, clock = 0; // throwing: bis 1 ausgeholt, darüber geworfen
  const ball = new THREE.Vector3(), speed = new THREE.Vector3(), target = new THREE.Vector3();
  function go(next) {
    state = next;
    age = 0;
    stage.aiming(next === "aim", next === "aim" && thrown < 2);
    guide.visible = next === "aim";
  }

  function choose() {
    asked = true;
    stage.choose(LEVELS, begin);
  }

  function begin(next) {
    level = next;
    rack();
    asked = cheer = false;
    throwing = thrown = 0;
    stage.forget();
    turn = YOU;
    stage.say(level.start);
    go("aim");
  }

  function fly(side, to) {
    turn = side;
    launch(ball, to, speed);
    landed = null;
    bounced = resting = 0;
    go("fly");
  }

  function hit(cup) {
    cup.out = 0.001; // verschwindet gleich, siehe play
    ball.set(cup.x, TOP + CUP * 0.75, cup.z);
    landed = "cup";
    showScore();
    (turn === YOU ? hisTipsy : tipsy).drink();
    if (!left(cup.side)) {
      stage.say(turn === YOU ? level.won : "Das war mein letzter, ich hab gewonnen! Noch eine Runde?");
      cheer = turn === HIM;
      return go("over");
    }
    stage.say(turn === YOU ? pick(["Respekt, sauber! Na dann, Prost.", "Drin! Den muss ich wohl trinken.", "Oha, der sitzt. Runter damit!"]) : pick(["Drin! Austrinken!", "Zack, getroffen! Prost!", "Läuft bei mir. Und bei dir gleich das Bier."]));
    go("wait");
  }

  /** Ein kurzes Stück Flug. Liefert true, wenn der Wurf vorbei ist. */
  function step(dt) {
    const before = ball.y;
    speed.y -= GRAVITY * dt;
    ball.addScaledVector(speed, dt);
    for (const cup of cups) {
      if (cup.side === turn || cup.out || !cup.used) continue;
      const dx = ball.x - cup.x, dz = ball.z - cup.z, off = Math.hypot(dx, dz);
      if (off < MOUTH && before >= RIM && ball.y < RIM) {
        hit(cup);
        return true;
      }
      if (off < MOUTH || off > MOUTH + BALL || ball.y > RIM + BALL * 0.6 || ball.y < TOP) continue;
      const nx = dx / off, nz = dz / off, into = speed.x * nx + speed.z * nz; // Rand oder Becherwand
      landed ??= "rim";
      if (into < 0) {
        speed.x -= 1.5 * into * nx;
        speed.z -= 1.5 * into * nz;
      }
      ball.x = cup.x + nx * (MOUTH + BALL);
      ball.z = cup.z + nz * (MOUTH + BALL);
      if (ball.y > RIM - 0.02) speed.y = Math.abs(speed.y) * 0.45;
    }
    const onTable = Math.abs(ball.x) < WIDE && Math.abs(ball.z) < LONG, floor = onTable && before >= TOP ? TOP : 0;
    if (ball.y < floor + BALL && speed.y < 0) {
      // Woran lag es? Verglichen wird mit dem vordersten und dem hintersten Becher
      const far = -ball.z * turn, rows = cups.filter((c) => c.side !== turn && c.used).map((c) => Math.abs(c.z));
      landed ??= !onTable && Math.abs(ball.x) > WIDE + 0.1 ? "side" : far < Math.min(...rows) - 0.042 ? "short" : far > Math.max(...rows) + 0.07 ? "long" : "side";
      ball.y = floor + BALL;
      speed.set(speed.x * 0.8, -speed.y * 0.6, speed.z * 0.8);
      bounced++;
    }
    if (ball.z < BUDDY + 0.2 && Math.abs(ball.x) < 0.25 && ball.y < 1.75 && turn === YOU) speed.z = Math.abs(speed.z) * 0.25; // prallt an ihm ab
    if (ball.z < BUDDY - 0.75) speed.z = Math.abs(speed.z) * 0.4; // Hauswand
    return false;
  }

  function missed() {
    if (turn === YOU) stage.say({ short: "Zu kurz!", long: "Zu weit!", side: "Knapp daneben!", rim: "Oh, nur der Rand!" }[landed] ?? "Daneben!");
    else stage.say(pick(["Mist, daneben. Du bist dran.", "Ach komm! Dein Wurf.", "Der war warm. Jetzt du."]));
    go("wait");
  }

  function aim(dt, held) {
    const turned = camera.rotation.y - SPOT.yaw + tipsy.sway(1.9, 1.2) * HAND, ahead = 0.85, dx = -Math.sin(turned), dz = -Math.cos(turned);
    ball.set(dx * ahead, eye - 0.46, STAND + dz * ahead);
    guide.position.set(ball.x, TOP + 0.004, ball.z);
    guide.rotation.y = turned;
    const strength = stage.charge(dt, held);
    if (strength === null) return;
    thrown++;
    const reach = REACH[0] + (REACH[1] - REACH[0]) * strength;
    fly(YOU, target.set(ball.x + dx * reach, RIM, ball.z + dz * reach));
  }

  function his() {
    throwing = Math.min(1, age / 0.4);
    if (age < 0.9) {
      table.worldToLocal(buddy.joints.right.hand.getWorldPosition(ball));
      return;
    }
    const cup = pick(cups.filter((c) => c.side === YOU && !c.out)), a = Math.random() * 6.28, off = Math.random() < SKILL * (1 - hisTipsy.level * 0.4) ? Math.random() * 0.03 : 0.1 + Math.random() * 0.12;
    throwing = 2;
    fly(HIM, target.set(cup.x + Math.cos(a) * off, RIM, cup.z + Math.sin(a) * off));
  }

  function leave() {
    playing = cheer = false;
    throwing = 0;
    level = LEVELS[0];
    rack();
    go("choose");
    sphere.visible = spot.visible = guide.visible = false;
    table.updateMatrixWorld();
  }

  /** Trinkt er gerade den Becher aus, den der Spieler getroffen hat? */
  const sipping = () => playing && turn === YOU && landed === "cup" && (state === "wait" || state === "over") && age > SIP[0] && age < SIP[1];
  /** Trinken, Wurf und Jubel als Pose. */
  function posture() {
    if (sipping()) return SIPPING;
    if (throwing) {
      const up = Math.min(1, throwing), swing = Math.max(0, throwing - 1);
      return { rx: -1.15 * up - swing * 0.35, re: -1.9 * up + swing * 1.6, rz: -0.08 };
    }
    const hop = Math.sin(clock * 9) * 0.16;
    return cheer ? { rz: -2.65 + hop, lz: 2.65 - hop, re: -0.2, le: -0.2 } : null;
  }

  drawCups();
  return {
    place: { name: "Bierpong", icon: "cup", x: SPOT.x, z: SPOT.z }, // Zeichen auf der Karte
    get playing() { return playing; },
    /** Steht der Spieler nah genug, um ihn anzusprechen? Das geht überall am Tisch. */
    near(x, z) {
      const along = (x - SPOT.x) * Math.sin(SPOT.yaw) + (z - SPOT.z) * Math.cos(SPOT.yaw), [nx, nz] = world(Math.max(BUDDY, Math.min(LONG, along)));
      return Math.hypot(x - nx, z - nz) < 1.9;
    },

    start() {
      playing = true;
      stage.open({
        x: yourX, z: yourZ, yaw: SPOT.yaw, pitch: -0.2, room: [0.3, 0.12], fov: [44, 58], charge: CHARGE, leave,
        help: ["Maus bewegen: zielen. Linke Taste halten: Kraft holen, loslassen: werfen.", "Wischen: zielen. Knopf halten: Kraft holen, loslassen: werfen."],
      });
      showScore();
      stage.say("Servus! Runde Bierpong? Welche Stufe?");
      go("choose");
      choose();
    },

    /** Beschriftung für den Aktionsknopf. */
    get prompt() { return state === "aim" && controls.touching && "Werfen"; },

    /** Ein Bild des Minispiels. held: Wurftaste gedrückt. */
    play(dt, held) {
      age += dt;
      stage.watch(dt);
      if (state === "aim") aim(dt, held);
      else if (state === "his") his();
      else if (state === "fly") {
        throwing = turn === HIM && age < 0.35 ? 2 : 0;
        for (let t = 0; t < dt && state === "fly"; t += STEP) step(STEP);
        if (state === "fly") {
          resting += bounced ? dt : 0;
          if (resting > 0.55 || age > 3) missed();
        }
      } else if (state === "wait" && age > (landed === "cup" ? 1.9 : 1.05)) {
        if (turn === YOU) go("his");
        else go("aim");
      } else if (state === "over" && !asked && age > SIP[1]) choose();
      for (const c of cups) if (c.out && c.out < 1 && age > SIP[0]) {
        c.out = Math.min(1, c.out + dt * (c.side === YOU ? 0.9 : 3));
        drawCups();
        if (landed === "cup") sphere.visible = false;
      }
      if (state === "aim" || state === "his" || state === "fly") sphere.visible = true;
      else if (state === "wait" && landed !== "cup") sphere.visible = age < 0.5;
      sphere.position.copy(ball);
      const above = Math.abs(ball.x) < WIDE && Math.abs(ball.z) < LONG && ball.y > TOP;
      spot.visible = sphere.visible && landed !== "cup";
      spot.position.set(ball.x, (above ? TOP : 0) + 0.006, ball.z);
      table.updateMatrixWorld();
      stage.speak(hisX, heightAt(hisX, hisZ) + 1.8, hisZ);
    },

    /** Bewegt die Figur, auch außerhalb des Minispiels. */
    update(dt) {
      clock += dt;
      hisTipsy.update(controls.active() ? dt : 0);
      mug.visible = sipping();
      buddy.pose = posture();
      if (hisTipsy.level > 0.05) buddy.pose = { ...buddy.pose, lean: hisTipsy.sway(1.3, 0.8) * 0.16, roll: hisTipsy.sway(0.8, 1.3) * 0.05 }; // schwankt
      buddy.pace = throwing ? 22 : 9;
      buddy.update(dt, camera.position);
    },
  };
}
