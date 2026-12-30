// Bierpong vor der Kaubenheimer Straße 11: ansprechen, dann abwechselnd je ein Wurf. Wer zuerst alle sechs Becher trifft, gewinnt.
// Gerechnet wird in Tischkoordinaten: Ursprung am Boden unter der Tischmitte, +z zeigt zum Spieler.
import * as THREE from "three";
import { addBuddy } from "./buddy.js";
import { Model } from "./props.js";

const SPOT = { x: -85.2, z: -362.84, yaw: 0.495 }; // Tischmitte in Spielkoordinaten
const STAND = 2.05, BUDDY = -1.45; // Plätze der beiden entlang des Tischs
const TOP = 0.76, WIDE = 0.36, LONG = 1; // Tischhöhe, halbe Breite und Länge
const CUP = 0.13, MOUTH = 0.064, BALL = 0.024, RIM = TOP + CUP; // Becherhöhe, Öffnung und Ball (Radien)
const GRAVITY = 9.81, STEP = 1 / 240;
const CHARGE = 1.5; // Sekunden bis zur vollen Kraft
const REACH = [0.95, 2.65]; // Wurfweite bei leerer und voller Kraft
const SKILL = 0.36; // Trefferquote des Gegners
const YOU = 1, HIM = -1;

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

/** heightAt ist die Bodenhöhe, eye die Augenhöhe des Spielers, lens() stellt den normalen Blickwinkel wieder her. */
export function addPong(scene, { camera, controls, heightAt, eye, lens }) {
  const [hisX, hisZ] = world(BUDDY), [yourX, yourZ] = world(STAND);
  const buddy = addBuddy(scene, { x: hisX, y: heightAt(hisX, hisZ), z: hisZ, yaw: SPOT.yaw });
  const table = new THREE.Group(), plain = new THREE.MeshLambertMaterial({ vertexColors: true });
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
    cups.push({ side, x: (i - (2 - row) / 2) * 0.137, z: side * (0.88 - row * 0.119), out: 0 });
  const left = (side) => cups.filter((c) => c.side === side && !c.out).length;
  const matrix = new THREE.Matrix4(), scale = new THREE.Vector3(), place = new THREE.Vector3(), upright = new THREE.Quaternion();
  function drawCups() {
    cups.forEach((c, i) => glasses.setMatrixAt(i, matrix.compose(place.set(c.x, TOP + Math.min(1, c.out) * 0.25, c.z), upright, scale.setScalar(Math.max(1e-4, 1 - c.out)))));
    glasses.instanceMatrix.needsUpdate = true;
  }

  const panel = document.getElementById("pong"), say = document.getElementById("pong-say"), help = document.getElementById("pong-help");
  const power = document.getElementById("pong-power"), [fill, mark] = power.children, quit = document.getElementById("pong-leave"), score = document.getElementById("pong-score");
  function showScore() {
    const row = (side) => cups.filter((c) => c.side === side).map((c) => `<i${c.out ? ' class="gone"' : ""}></i>`).join("");
    score.innerHTML = `<b>Du</b>${row(YOU)}<span></span>${row(HIM)}<b>Er</b>`;
  }

  // Ablauf: aim (Spieler zielt) -> fly -> wait -> his (Gegner holt aus) -> fly -> wait -> aim, am Ende over
  let state = "aim", age = 0, turn = YOU, thrown = 0, playing = false, armed = false, charging = false, charge = 0, last = null;
  let landed = null, bounced = 0, resting = 0, glide = 0;
  const ball = new THREE.Vector3(), speed = new THREE.Vector3(), target = new THREE.Vector3();
  const from = new THREE.Vector3(), stand = new THREE.Vector3(yourX, heightAt(yourX, yourZ) + eye, yourZ), fromTurn = new THREE.Quaternion(), look = new THREE.Quaternion();
  function go(next) {
    state = next;
    age = 0;
    power.hidden = help.hidden = next !== "aim";
    if (next === "aim" && thrown >= 2) help.hidden = true;
    armed = charging = false;
    guide.visible = next === "aim";
  }

  function reset() {
    for (const c of cups) c.out = 0;
    drawCups();
    showScore();
    buddy.cheer = false;
    buddy.throwing = thrown = 0;
    last = null;
    mark.hidden = true;
    turn = YOU;
    say.textContent = "Servus! Runde Bierpong? Du fängst an.";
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
    if (!left(cup.side)) {
      say.textContent = turn === YOU ? "Alle weg! Du hast gewonnen. Revanche?" : "Das war mein letzter, ich hab gewonnen! Noch eine Runde?";
      buddy.cheer = turn === HIM;
      return go("over");
    }
    say.textContent = turn === YOU ? pick(["Respekt, sauber!", "Drin! Nicht schlecht.", "Oha, der sitzt."]) : pick(["Drin! Dein Becher ist weg.", "Zack, getroffen!", "Läuft bei mir."]);
    go("wait");
  }

  /** Ein kurzes Stück Flug. Liefert true, wenn der Wurf vorbei ist. */
  function step(dt) {
    const before = ball.y;
    speed.y -= GRAVITY * dt;
    ball.addScaledVector(speed, dt);
    for (const cup of cups) {
      if (cup.side === turn || cup.out) continue;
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
      // Woran lag es? Für beide Seiten gleich gerechnet, die Becher stehen bei -0,95 bis -0,6
      landed ??= !onTable && Math.abs(ball.x) > WIDE + 0.1 ? "side" : ball.z * turn > -0.6 ? "short" : ball.z * turn < -0.95 ? "long" : "side";
      ball.y = floor + BALL;
      speed.set(speed.x * 0.8, -speed.y * 0.6, speed.z * 0.8);
      bounced++;
    }
    if (ball.z < BUDDY + 0.2 && Math.abs(ball.x) < 0.25 && ball.y < 1.75 && turn === YOU) speed.z = Math.abs(speed.z) * 0.25; // prallt an ihm ab
    if (ball.z < BUDDY - 0.75) speed.z = Math.abs(speed.z) * 0.4; // Hauswand
    return false;
  }

  function missed() {
    if (turn === YOU) say.textContent = { short: "Zu kurz!", long: "Zu weit!", side: "Knapp daneben!", rim: "Oh, nur der Rand!" }[landed] ?? "Daneben!";
    else say.textContent = pick(["Mist, daneben. Du bist dran.", "Ach komm! Dein Wurf.", "Der war warm. Jetzt du."]);
    go("wait");
  }

  function aim(dt, held) {
    const turned = camera.rotation.y - SPOT.yaw, ahead = 0.85, dx = -Math.sin(turned), dz = -Math.cos(turned);
    ball.set(dx * ahead, eye - 0.46, STAND + dz * ahead);
    guide.position.set(ball.x, TOP + 0.004, ball.z);
    guide.rotation.y = turned;
    if (glide < 1) return;
    if (!held) armed = true; // erst loslassen, sonst wirft das E vom Ansprechen gleich mit
    if (held && armed && !charging) [charging, charge] = [true, 0];
    if (!charging) return (fill.style.width = "0");
    const sweep = charge % 2, strength = sweep < 1 ? sweep : 2 - sweep; // steigt und fällt wieder
    fill.style.width = `${strength * 100}%`;
    if (held) return (charge += dt / CHARGE);
    last = strength;
    thrown++;
    mark.hidden = false;
    mark.style.left = `${last * 100}%`;
    const reach = REACH[0] + (REACH[1] - REACH[0]) * strength;
    fly(YOU, target.set(ball.x + dx * reach, RIM, ball.z + dz * reach));
  }

  function his() {
    buddy.throwing = Math.min(1, age / 0.4);
    if (age < 0.9) {
      table.worldToLocal(buddy.hand(ball));
      return;
    }
    const cup = pick(cups.filter((c) => c.side === YOU && !c.out)), a = Math.random() * 6.28, off = Math.random() < SKILL ? Math.random() * 0.03 : 0.1 + Math.random() * 0.12;
    buddy.throwing = 2;
    fly(HIM, target.set(cup.x + Math.cos(a) * off, RIM, cup.z + Math.sin(a) * off));
  }

  /** Kamera zum Tischende führen, danach Blick in Grenzen halten. */
  function watch(dt) {
    const fov = camera.aspect < 1 ? 58 : 44;
    if (glide < 1) {
      glide = Math.min(1, glide + dt / 0.8);
      const k = glide * glide * (3 - 2 * glide);
      camera.position.lerpVectors(from, stand, k);
      camera.quaternion.slerpQuaternions(fromTurn, look, k);
      camera.fov += (fov - camera.fov) * k;
    } else {
      const clamp = (v, r) => Math.max(-r, Math.min(r, v));
      camera.rotation.set(-0.2 + clamp(camera.rotation.x + 0.2, 0.12), SPOT.yaw + clamp(camera.rotation.y - SPOT.yaw, 0.3), 0);
      camera.fov = fov;
    }
    camera.updateProjectionMatrix();
  }

  /** Sprechblase rechts neben seinem Kopf halten. */
  function speak() {
    camera.updateMatrixWorld();
    place.set(hisX, heightAt(hisX, hisZ) + 1.8, hisZ).project(camera);
    say.style.left = `${Math.min(innerWidth - say.offsetWidth - 12, (place.x / 2 + 0.5) * innerWidth + 24 + innerHeight * 0.05)}px`;
    say.style.top = `${(0.5 - place.y / 2) * innerHeight}px`;
  }

  function leave() {
    if (!playing) return;
    playing = false;
    panel.hidden = true;
    document.body.classList.remove("pong");
    sphere.visible = spot.visible = guide.visible = false;
    controls.aim(false);
    camera.position.copy(stand);
    lens();
    reset();
    guide.visible = false;
    table.updateMatrixWorld();
  }
  quit.onclick = leave;
  addEventListener("keydown", (e) => {
    if (e.code === "KeyQ" && controls.active()) leave();
  });

  drawCups();
  return {
    get playing() { return playing; },
    /** Steht der Spieler nah genug, um ihn anzusprechen? Das geht überall am Tisch. */
    near(x, z) {
      const along = (x - SPOT.x) * Math.sin(SPOT.yaw) + (z - SPOT.z) * Math.cos(SPOT.yaw), [nx, nz] = world(Math.max(BUDDY, Math.min(LONG, along)));
      return Math.hypot(x - nx, z - nz) < 1.9;
    },

    start() {
      playing = true;
      glide = 0;
      from.copy(camera.position);
      fromTurn.copy(camera.quaternion);
      look.setFromEuler(new THREE.Euler(-0.2, SPOT.yaw, 0, "YXZ"));
      controls.aim(true);
      quit.innerHTML = controls.touching ? "Aufhören" : "<kbd>Q</kbd> Aufhören";
      help.textContent = controls.touching ? "Wischen: zielen. Knopf halten: Kraft holen, loslassen: werfen." : "Maus bewegen: zielen. Linke Taste halten: Kraft holen, loslassen: werfen.";
      document.body.classList.add("pong");
      panel.hidden = false;
      reset();
    },

    /** Beschriftung für den Aktionsknopf. */
    get prompt() { return state === "over" ? "Nochmal" : state === "aim" && controls.touching && "Werfen"; },

    /** Ein Bild des Minispiels. held: Wurftaste gedrückt, action: E oder Knopf angetippt. */
    play(dt, held, action) {
      age += dt;
      watch(dt);
      if (state === "aim") aim(dt, held);
      else if (state === "his") his();
      else if (state === "fly") {
        buddy.throwing = turn === HIM && age < 0.35 ? 2 : 0;
        for (let t = 0; t < dt && state === "fly"; t += STEP) step(STEP);
        if (state === "fly") {
          resting += bounced ? dt : 0;
          if (resting > 0.55 || age > 3) missed();
        }
      } else if (state === "wait" && age > 1.05) {
        if (turn === YOU) go("his");
        else go("aim");
      } else if (state === "over" && action && age > 0.6) reset();
      for (const c of cups) if (c.out && c.out < 1 && age > 0.45) {
        c.out = Math.min(1, c.out + dt * 3);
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
      speak();
    },

    /** Bewegt die Figur, auch außerhalb des Minispiels. */
    update(dt) {
      buddy.update(dt, camera.position);
    },
  };
}
