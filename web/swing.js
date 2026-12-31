// Schaukelspringen auf dem Spielplatz am Kuhwasen: Schwung holen, im richtigen Augenblick abspringen und sauber landen. Gegen ein Kind,
// das auf der zweiten Schaukel sitzt, drei Sprünge, der weiteste zählt.
// Gerechnet wird in Schaukelkoordinaten: Ursprung am Boden unter der Mitte der Stange, +z zeigt in Sprungrichtung, x nach links.
import * as THREE from "three";
import { paint } from "./facades.js";
import { LOOKS, addPerson } from "./people.js";
import { Model } from "./props.js";
import { blob } from "./style.js";

const SPOT = { x: 391.2, z: -153.2, yaw: 0.45 }; // muss zu SWINGS und dem Aufruf von swing in tools/playground.py passen
const BAR = 2.45, ROPE = 1.93; // Höhe der Stange, Länge der Ketten
const ME = 0.9, KID = -0.9; // Plätze der beiden Sitze
const GRAVITY = 11.5, FALL = 8.6; // beim Schaukeln etwas flotter, im Flug etwas gemächlicher als echt
const PUSH = 1.15; // so viel bringt das Schwungholen
const BOOST = 1.28, HOP = [0.5, 0.7]; // Absprung: Tempo der Schaukel mal BOOST, dazu nach vorn und nach oben
const CLEAN = 0.36; // so viele Sekunden vor dem Boden darf man frühestens zur Landung ansetzen
const TOUCH = { clean: 0.64, early: 0.2, none: 0.26 }, REACH = { clean: 0.3, early: -0.55, none: -0.4 }; // Höhe der Hüfte beim Aufkommen und Zuschlag auf die Weite
const RIVAL = [4.5, 5.3, 6.1], LUCK = 0.45; // so weit springt das Kind, plus oder minus
const JUMPS = 3, LINES = 8, STEP = 1 / 240;
const CAMERA = [[5.9, 1.15], [9, 1.7]], SLANT = 2.3; // quer und hochkant: Abstand zur Seite, Höhe. So weit steht sie vor dem Springer und schaut schräg zurück

const pick = (list) => list[Math.floor(Math.random() * list.length)];
const metres = (d) => d.toFixed(2).replace(".", ",");
const world = (x, z) => [SPOT.x + Math.sin(SPOT.yaw) * z + Math.cos(SPOT.yaw) * x, SPOT.z + Math.cos(SPOT.yaw) * z - Math.sin(SPOT.yaw) * x];

const SAY = {
  start: ["Wetten, ich spring weiter als du? Drei Sprünge!"],
  slow: ["Springst du heut noch?", "Du musst auch mal loslassen!"],
  clean: ["Boah, sauber gelandet!", "Nicht schlecht für einen Großen!"],
  far: ["Woah! Du kannst ja fliegen!", "Das gibt's doch nicht!"],
  short: ["Das kann ja mein kleiner Bruder!", "War das schon der Sprung?"],
  none: ["Aua, voll auf den Hosenboden!", "Du musst landen, nicht sitzen!"],
  early: ["Bauchlandung! Zu früh gestreckt!", "Platsch! Wie ein Frosch!"],
  back: ["Andere Richtung!", "Hihi, rückwärts zählt nicht!"],
  mine: ["Jetzt ich!", "Pass auf, so geht das!"],
  ahead: ["Haha, weiter als du!", "Siehste? So macht man das!"],
  behind: ["Menno! Die Schaukel war schuld!", "Beim nächsten Mal krieg ich dich!"],
};

/** Sitz mit Ketten, hängt an der Stange. */
const seatModel = (tone) => new Model().box([0.66, 0.05, 0.24], [0, -ROPE, 0], tone)
  .rod(0.011, ROPE, [-0.3, -ROPE / 2, 0], 0x8d949c, { sides: 5 }).rod(0.011, ROPE, [0.3, -ROPE / 2, 0], 0x8d949c, { sides: 5 }).build();
const flagModel = (tone) => new Model().rod(0.014, 0.95, [0, 0.475, 0], 0xf6ead2, { sides: 5 })
  .add(new THREE.ConeGeometry(0.13, 0.36, 3).scale(1, 1, 0.12).rotateZ(-Math.PI / 2), tone, { at: [0.19, 0.82, 0], turn: [0, Math.PI / 2, 0] }).build();

/** Tafeln mit den Metern am Rand der Bahn, eine je Linie, Blick zur Kamera. */
function signs(ground) {
  const W = 96, map = paint(W * LINES, 72, (c) => {
    for (let i = 0; i < LINES; i++) {
      c.fillStyle = "#8a6248";
      c.fillRect(i * W, 0, W, 72);
      c.fillStyle = "#fffaf0";
      c.fillRect(i * W + 6, 6, W - 12, 60);
      c.fillStyle = "#4a3a34";
      c.font = "700 52px 'Trebuchet MS', system-ui, sans-serif";
      c.textAlign = "center";
      c.textBaseline = "middle";
      c.fillText(i + 1, (i + 0.5) * W, 39);
    }
  });
  const position = [], uv = [], normal = [];
  for (let i = 0; i < LINES; i++) {
    const y = ground(-2.4, i + 1) + 0.42;
    for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) {
      position.push(-2.37, y + t * 0.13, i + 1 - s * 0.17);
      uv.push((i + 0.5 + s * 0.49) / LINES, 0.5 + t * 0.49);
      normal.push(1, 0, 0);
    }
  }
  const g = new THREE.BufferGeometry();
  for (const [name, list, size] of [["position", position, 3], ["uv", uv, 2], ["normal", normal, 3]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, size));
  return new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map, side: THREE.DoubleSide }));
}
/** Weiße Linien am Boden und die Pfosten der Tafeln. */
function lane(ground) {
  const m = new Model();
  for (let i = 1; i <= LINES; i++) {
    for (let x = -2; x < 2; x += 0.5) {
      const a = ground(x, i), b = ground(x + 0.5, i);
      m.box([0.52, 0.03, 0.06], [x + 0.25, (a + b) / 2 + 0.025, i], 0xfffaf0, { turn: [0, 0, Math.atan2(b - a, 0.5)] });
    }
    m.box([0.05, 0.62, 0.05], [-2.42, ground(-2.4, i) + 0.2, i], 0x8a6248);
  }
  return m.build();
}

/** Flugbahn bis zur Höhe low, liefert die Weite der Hüfte. */
function range(z, y, vz, vy, low) {
  const t = (vy + Math.sqrt(Math.max(0, vy * vy + 2 * FALL * (y - low)))) / FALL;
  return z + vz * t;
}

export function addSwing(scene, { stage, camera, controls, heightAt }) {
  const place = new THREE.Group(), floor = heightAt(SPOT.x, SPOT.z), ground = (x, z) => heightAt(...world(x, z)) - floor;
  place.position.set(SPOT.x, floor, SPOT.z);
  place.rotation.y = SPOT.yaw;
  scene.add(place);
  const plain = new THREE.MeshLambertMaterial({ vertexColors: true });
  const put = (geometry, material = plain) => {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.receiveShadow = true;
    place.add(mesh);
    return mesh;
  };
  const seats = [put(seatModel(0xd8473c)), put(seatModel(0x3f6fb0))], flags = [put(flagModel(0xe2553f)), put(flagModel(0x3f6fb0))], shades = [blob(0.75, 0.75, true), blob(0.6, 0.6, true)];
  seats.forEach((seat, i) => seat.position.set(i ? KID : ME, BAR, 0));
  put(lane(ground));
  place.add(signs(ground), ...shades);
  const dust = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.1, 0), new THREE.MeshLambertMaterial({ color: 0xcfc4ae }), 12);
  dust.frustumCulled = false;
  place.add(dust);

  const [x, z] = world(0, 0);
  const me = addPerson(scene, { x, y: floor, z, yaw: SPOT.yaw, size: 0.92, lively: true, grounded: false }, LOOKS.runner);
  const kid = addPerson(scene, { x, y: floor, z, yaw: SPOT.yaw, size: 0.74, lively: true, grounded: false }, LOOKS.kid);
  me.shown = false;

  // Zwei Springer mit demselben Aufbau. mode: swing, fly, clean, none, early (so gelandet), a und w: Winkel und Drehgeschwindigkeit der Schaukel
  const jumpers = [{ who: me, x: ME, size: 0.92 }, { who: kid, x: KID, size: 0.74 }].map((j) => ({ ...j, mode: "swing", a: 0, w: 0, z: 0, y: 0, vz: 0, vy: 0, since: 0, legs: 0, best: 0, seat: 0, ready: "" }));
  const [mine, theirs] = jumpers;

  // Ablauf: idle -> swing -> fly -> land -> wait (das Kind holt Schwung) -> watch (es fliegt) -> reply -> swing ... -> over
  let state = "idle", age = 0, clock = 0, playing = false, round = 0, swings = 0, was = true, talk = 0, last = 0, follow = 2.2, puff = 1, puffAt = [0, 0], won = false;
  const head = new THREE.Vector3(), part = new THREE.Matrix4();

  function say(text, hold = 3.2) {
    stage.say(text);
    talk = hold;
  }
  const go = (next) => ([state, age] = [next, 0]);
  function showScore() {
    const balls = Array.from({ length: JUMPS }, (_, i) => `<i class="ball${i < round ? " good" : ""}"></i>`).join("");
    stage.score(`<b>Du ${metres(mine.best)}</b>${balls}<b>Kind ${metres(theirs.best)}</b>`);
  }
  function mount(j, a) {
    Object.assign(j, { mode: "swing", a, w: 0, ready: "", since: 0, seat: 0 });
  }
  function begin() {
    mount(mine, -0.3);
    mount(theirs, 0.2);
    swings = 0;
    was = true;
    controls.moves(); // alte Wischer verwerfen
    stage.hint(round === 0);
    showScore();
    go("swing");
  }
  function reset() {
    round = 0;
    mine.best = theirs.best = 0;
    follow = 2.2;
    say(pick(SAY.start), 4.5);
    begin();
  }

  /** Ein Schritt auf der Schaukel, push: Beine nach vorn. */
  function pendulum(j, push, dt) {
    const k = GRAVITY / ROPE, high = swingOf(j);
    j.w += (-k * Math.sin(j.a) - (0.05 + 0.17 * high * high) * j.w + push * PUSH) * dt;
    j.a += j.w * dt;
  }
  /** Größter Winkel, den die Schaukel mit diesem Schwung erreicht. */
  const swingOf = ({ a, w }) => Math.acos(Math.max(-1, Math.cos(a) - (0.5 * w * w * ROPE) / GRAVITY));

  function launch(j, speed = j.w * ROPE * BOOST) {
    const r = ROPE - 0.1;
    Object.assign(j, { mode: "fly", z: Math.sin(j.a) * r, y: BAR - Math.cos(j.a) * r, vz: Math.cos(j.a) * speed + HOP[0], vy: Math.sin(j.a) * speed + HOP[1], since: 0, seat: 0, ready: "", tip: -j.a, from: -j.a });
  }
  /** Tempo, mit dem das Kind genau so weit springt. */
  function speedFor(j, goal) {
    const r = ROPE - 0.1, z = Math.sin(j.a) * r, y = BAR - Math.cos(j.a) * r;
    let low = 0, high = 16;
    for (let i = 0; i < 30; i++) {
      const v = (low + high) / 2;
      if (range(z, y, Math.cos(j.a) * v + HOP[0], Math.sin(j.a) * v + HOP[1], TOUCH.clean * j.size) + REACH.clean < goal) low = v;
      else high = v;
    }
    return low;
  }
  const left = (j) => (j.vy + Math.sqrt(Math.max(0, j.vy * j.vy + 2 * FALL * (j.y - TOUCH.clean * j.size)))) / FALL; // Sekunden bis zum Boden

  /** Ein Schritt im Flug, liefert true beim Aufkommen. */
  function glide(j, dt) {
    j.vy -= FALL * dt;
    j.z += j.vz * dt;
    j.y += j.vy * dt;
    const how = j.ready || "none", soil = ground(j.x, j.z);
    if (j.vy > 0 || j.y > soil + TOUCH[how] * j.size) return false;
    Object.assign(j, { mode: how, since: 0, y: soil, feet: j.z + (how === "clean" ? REACH.clean : 0), length: Math.max(0, j.z + REACH[how]) });
    j.best = Math.max(j.best, j.length);
    [puff, puffAt] = [0, [j.x, j.z]];
    return true;
  }

  function judge() {
    const { mode, length, vz } = mine;
    last = length;
    showScore();
    const text = vz < 0 ? pick(SAY.back) : mode !== "clean" ? pick(SAY[mode]) : pick(SAY[length > 6.6 ? "far" : length < 4 ? "short" : "clean"]);
    say(`${metres(length)} m! ${text}`, 9);
    go("land");
  }
  function finish() {
    won = mine.best >= theirs.best;
    say(won ? `Gewonnen! ${metres(mine.best)} m gegen meine ${metres(theirs.best)} m. Nochmal?` : `Ich hab gewonnen! ${metres(theirs.best)} m, und du nur ${metres(mine.best)} m. Nochmal?`, Infinity);
    go("over");
  }

  /** Haltung und Ort einer Figur. */
  function dress(j, dt) {
    const { who, size } = j;
    j.since += dt;
    who.lift = 0;
    who.pace = 10;
    if (j.mode === "swing" || j.mode === "fly") {
      let z = j.z, y = j.y;
      if (j.mode === "swing") {
        const r = ROPE - 0.1 * size - 0.02;
        [z, y] = [Math.sin(j.a) * r, BAR - Math.cos(j.a) * r];
        const k = j.legs;
        who.pose = { yaw: 0, tilt: 0.1 - k * 0.1, bend: 0.12 - 0.42 * k, rx: 0.3 - 0.75 * k, lx: 0.3 - 0.75 * k, rz: -0.3, lz: 0.3, re: -2.45 + 1.15 * k, le: -2.45 + 1.15 * k, rt: -1.4 - 0.1 * k, lt: -1.4 - 0.1 * k, rk: 1.75 - 1.6 * k, lk: 1.75 - 1.6 * k };
      } else {
        // Aus der Schräglage der Schaukel aufrichten, bei falscher Landung nach vorn oder hinten kippen
        const goal = j.ready === "early" ? 1.35 : j.ready === "clean" ? -0.12 : -0.25;
        j.tip += (goal - j.tip) * (1 - Math.exp(-dt * (j.ready ? 9 : 5)));
        const paddle = Math.sin(j.since * 17) * 0.5;
        who.pace = 14;
        who.pose = j.ready === "early" ? { yaw: 0, tilt: -0.5, rx: -2.8, lx: -2.8, rz: -0.35, lz: 0.35, re: 0, le: 0, rt: 0.1, lt: 0.1, rk: 0.3, lk: 0.3 }
          : j.ready ? { yaw: 0, tilt: 0.25, bend: 0.35, rx: -1.3, lx: -1.3, rz: -0.5, lz: 0.5, re: -0.2, le: -0.2, rt: -0.75, lt: -0.75, rk: 0.8, lk: 0.8 }
            : { yaw: 0, tilt: 0, bend: 0.1, rx: -2.2 + paddle, lx: -2.2 - paddle, rz: -0.7, lz: 0.7, re: -0.3, le: -0.3, rt: -1.0 + paddle, rk: 0.9, lt: -1.0 - paddle, lk: 0.9 };
      }
      const [wx, wz] = world(j.x, z);
      who.hang = { x: wx, y: floor + y, z: wz, tip: j.mode === "swing" ? -j.a : j.tip };
      return;
    }
    const [wx, wz] = world(j.x, j.feet), t = j.since, y = floor + ground(j.x, j.feet);
    if (j.mode === "clean") {
      who.hang = null;
      who.move(wx, y, wz, SPOT.yaw);
      who.pace = 14;
      if (t < 0.4) who.pose = { yaw: 0, bend: 0.75, rx: -1.2, lx: -1.2, rz: -0.6, lz: 0.6, rt: -1.05, lt: -1.05, rk: 1.9, lk: 1.9 };
      else {
        const glad = j === mine ? last > 3.5 : state === "over" ? !won : theirs.length >= mine.best;
        if (glad && t < 2.4) who.lift = Math.abs(Math.sin(t * 7)) * 0.16;
        who.pose = glad ? { turn: 1.1, rz: -2.6, lz: 2.6, re: -0.2, le: -0.2 } : { turn: 1.1, tilt: 0.35, rx: 0.35, rz: -0.75, re: -1.75, lx: 0.35, lz: 0.75, le: -1.75 };
      }
      return;
    }
    // Hosenboden oder Bauch: liegen bleiben
    const back = j.mode === "none", bounce = Math.exp(-t * 7) * Math.abs(Math.sin(t * 16)) * 0.18;
    who.hang = { x: wx, y: y + (back ? 0.15 : 0.13) * size + bounce, z: wz, tip: back ? -0.12 : 1.5 };
    who.pose = back ? { yaw: 0.9, tilt: 0.1, bend: -0.12, rx: 0.75, lx: 0.75, rz: -0.3, lz: 0.3, re: 0, le: 0, rt: -1.4, lt: -1.4, rk: 0.05, lk: 0.05, roll: Math.sin(t * 9) * 0.06 * Math.exp(-t) }
      : { yaw: 0.8, tilt: -0.7, rx: -2.9, lx: -2.9, rz: -0.5, lz: 0.5, re: 0, le: 0, rt: 0.05, lt: 0.05, rk: t < 1.4 ? 0.5 + 0.4 * Math.sin(t * 12) : 0.1, lk: t < 1.4 ? 0.5 - 0.4 * Math.sin(t * 12) : 0.1 };
  }

  function draw(dt) {
    jumpers.forEach((j, i) => {
      if (j.mode !== "swing") { // leerer Sitz pendelt aus
        if (!j.seat) j.seat = 1;
        pendulum(j, 0, dt);
        j.w *= Math.exp(-dt * 0.8);
      }
      seats[i].rotation.x = -j.a;
      dress(j, dt);
      const on = i ? true : me.shown, z = j.mode === "swing" ? Math.sin(j.a) * ROPE : j.mode === "fly" ? j.z : j.feet, soil = ground(j.x, z), high = j.mode === "swing" ? BAR - Math.cos(j.a) * ROPE - soil : j.mode === "fly" ? j.y - soil : 0.3;
      shades[i].visible = on;
      shades[i].position.set(j.x, soil, z);
      shades[i].scale.setScalar(1 / (0.75 + high * 0.35));
      flags[i].visible = playing && j.best > 0;
      flags[i].position.set(i ? -2.05 : 2.05, ground(i ? -2.05 : 2.05, j.best), j.best);
    });
    puff = Math.min(1, puff + dt / 0.6);
    dust.visible = puff < 1;
    if (dust.visible) {
      for (let i = 0; i < dust.count; i++) {
        const a = (i / dust.count) * 6.283, r = 0.25 + Math.sqrt(puff) * (0.55 + (i % 3) * 0.16), size = (1 - puff) * (0.7 + (i % 4) * 0.25);
        dust.setMatrixAt(i, part.makeScale(size, size, size).setPosition(puffAt[0] + Math.cos(a) * r, ground(...puffAt) + 0.06 + Math.sin(puff * 3.1) * (0.12 + (i % 3) * 0.08), puffAt[1] + Math.sin(a) * r));
      }
      dust.instanceMatrix.needsUpdate = true;
    }
    place.updateMatrixWorld();
  }

  /** Kamera neben der Bahn, sie fährt mit dem Springer mit. */
  function film(dt) {
    const flying = state === "fly" || state === "land" ? mine : state === "watch" || state === "reply" || state === "over" ? theirs : null;
    const goal = !flying ? 1.9 : state === "over" ? (mine.feet + theirs.feet) / 2 : Math.max(1.9, (flying.mode === "fly" ? flying.z : flying.feet) - 0.4);
    follow += (goal - follow) * (1 - Math.exp(-dt * 5));
    const [side, up] = CAMERA[camera.aspect < 1 ? 1 : 0], [cx, cz] = world(side, follow + SLANT), [tx, tz] = world(0, follow);
    stage.carry(cx, floor + ground(side, follow) + up, cz, Math.atan2(cx - tx, cz - tz), Math.atan2(0.42, side));
  }

  function leave() {
    playing = false;
    me.shown = false;
    mount(mine, 0);
    mount(theirs, 0.2);
    go("idle");
  }
  leave();

  return {
    greet: "Schaukeln",
    place: { name: "Schaukelspringen", icon: "swing", x: SPOT.x, z: SPOT.z }, // Zeichen auf der Karte
    get playing() { return playing; },
    near: (px, pz) => Math.hypot(px - SPOT.x, pz - SPOT.z) < 3.4,
    start() {
      const back = { x: camera.position.x, z: camera.position.z, yaw: camera.rotation.y };
      playing = me.shown = true;
      stage.open({
        x: back.x, z: back.z, yaw: 0, pitch: 0, room: [0, 0], fov: [44, 60], leave, back,
        help: ["Linke Taste halten, solange es nach vorn geht, beim Zurückschwingen loslassen. W: abspringen. Kurz vor dem Boden noch ein Klick: landen.",
          "Knopf halten, solange es nach vorn geht, beim Zurückschwingen loslassen. Nach oben wischen: abspringen. Kurz vor dem Boden tippen: landen."],
      });
      stage.aiming(false);
      reset();
      film(1);
    },
    /** Beschriftung für den Aktionsknopf. */
    get prompt() { return state === "over" ? age > 0.6 && "Nochmal" : controls.touching && (state === "swing" ? "Schwung" : state === "fly" && "Landen"); },

    /** Ein Bild des Minispiels. action: E oder Knopf angetippt. */
    play(dt, _, action) {
      age += dt;
      const held = controls.held(false), moves = controls.moves(), tap = (held && !was) || moves.length > 0;
      if (!held) was = false;
      if (state === "swing") {
        const push = held && !was;
        mine.legs += ((push ? 1 : 0) - mine.legs) * (1 - Math.exp(-dt * 9));
        for (let t = 0; t < dt; t += STEP) {
          const before = mine.w;
          pendulum(mine, push ? 1 : 0, STEP);
          if (before <= 0 && mine.w > 0 && ++swings === 9) say(pick(SAY.slow));
        }
        stage.gauge(Math.min(1, swingOf(mine) / 1.4));
        if (moves.includes("up") && age > 0.4) {
          launch(mine);
          was = held;
          stage.gauge();
          stage.hint(false);
          go("fly");
        }
      } else if (state === "fly") {
        if (tap && !mine.ready && age > 0.12) mine.ready = left(mine) < CLEAN ? "clean" : "early";
        for (let t = 0; t < dt && state === "fly"; t += STEP) if (glide(mine, STEP)) judge();
        was = held;
      } else if (state === "land" && age > 2.3) {
        say(pick(SAY.mine), 9);
        go("wait");
      } else if (state === "wait" && theirs.w > 0 && theirs.a > 0.55 && swingOf(theirs) > 0.75) {
        launch(theirs, speedFor(theirs, RIVAL[round] + (Math.random() * 2 - 1) * LUCK));
        theirs.ready = "clean";
        go("watch");
      } else if (state === "watch") {
        for (let t = 0; t < dt && state === "watch"; t += STEP) if (glide(theirs, STEP)) {
          round++;
          showScore();
          say(`${metres(theirs.length)} m! ${pick(SAY[theirs.length > last ? "ahead" : "behind"])}`, 9);
          go("reply");
        }
      } else if (state === "reply" && age > 2.4) {
        if (round >= JUMPS) finish();
        else {
          stage.blink();
          follow = 2.2;
          say(round === JUMPS - 1 ? "Letzter Sprung! Jetzt gilt's!" : "Nochmal! Du bist dran!");
          begin();
        }
      } else if (state === "over" && action && age > 0.6) {
        stage.blink();
        reset();
      }
      if (talk > 0 && (talk -= dt) <= 0) stage.say("");
      film(dt);
      stage.watch(dt);
      kid.joints.head.getWorldPosition(head).y += 0.2;
      stage.call(head);
    },

    /** Bewegt die Figuren, auch außerhalb des Minispiels. */
    update(dt) {
      clock += dt;
      const away = Math.hypot(camera.position.x - SPOT.x, camera.position.z - SPOT.z);
      place.visible = away < 110;
      if (!place.visible) return kid.update(dt, camera.position);
      if (theirs.mode === "swing") {
        // Das Kind schaukelt gemütlich. Ist es gleich dran, holt es Schwung
        const eager = state === "fly" || state === "land" || state === "wait", push = theirs.w > 0 && swingOf(theirs) < (eager ? 1.05 : 0.42);
        theirs.legs += ((push ? 1 : 0) - theirs.legs) * (1 - Math.exp(-dt * 7));
        for (let t = 0; t < dt; t += STEP) pendulum(theirs, push ? (eager ? 1.5 : 0.7) : 0, STEP);
      }
      draw(dt);
      me.update(dt, camera.position);
      kid.update(dt, camera.position);
    },
  };
}
