// Bärlebolzen auf dem Bolzplatz: Bärle, ein Braunbär, steht gebückt im Tor, der Spieler hat fünf Schüsse auf seinen Hintern.
// Gerechnet wird in Torkoordinaten: Ursprung am Boden in der Tormitte, +z zeigt ins Feld zum Spieler.
import * as THREE from "three";
import { LOOKS, addPerson } from "./people.js";
import { Model } from "./props.js";

const SPOT = { x: 409.99, z: -213.82, yaw: -2.643 }; // südliches Tor des Trainingsplatzes in Spielkoordinaten, muss zu tools/sport.py passen
const KEEPER = 0.45, SPOT_Z = 5.2, STAND = 8.5; // Abstände von der Torlinie: Bärle, Ball, Spieler
const MATES = [{ x: -3.35, z: 0.7, turn: 0.5, look: "blond", size: 0.95 }, { x: 3.3, z: 0.9, turn: -0.45, look: "dark", size: 1 }];
const HALF = 2.5, BAR = 2; // halbe Torbreite und Lattenhöhe
const BALL = 0.11, GRAVITY = 9.81, STEP = 1 / 240;
const SHOTS = 5;
const CHARGE = 1.2; // Sekunden bis zur vollen Kraft
const PACE = [3, 16], TRUE = 11.5; // Schussgeschwindigkeit bei leerer und voller Kraft. Mit TRUE landet der Ball genau im Fadenkreuz
const SWAY = [0.1, 0.3, 0.48, 0.64, 0.8]; // So weit läuft er bei jedem Schuss hin und her
const POINTS = { butt: 3, back: 1, legs: 1, head: 0 };

const pick = (list) => list[Math.floor(Math.random() * list.length)];
const world = (x, z) => [SPOT.x + Math.sin(SPOT.yaw) * z + Math.cos(SPOT.yaw) * x, SPOT.z + Math.cos(SPOT.yaw) * z - Math.sin(SPOT.yaw) * x];

/** Hindernisse [x, z, Radius] für Fußgänger und Autos. */
export const bolzenSolids = () => [[0, KEEPER], ...MATES.map((m) => [m.x, m.z])].map(([x, z]) => [...world(x, z), 0.3]);

/** Klassischer Fußball: weiß, dunkle Flecken an den zwölf Ecken des Ikosaeders. */
function football() {
  const g = new THREE.IcosahedronGeometry(BALL, 4), corners = new THREE.IcosahedronGeometry(1, 0).attributes.position, pos = g.attributes.position;
  const colors = new Float32Array(pos.count * 3), middle = new THREE.Vector3(), corner = new THREE.Vector3(), dark = new THREE.Color(0x35303c), white = new THREE.Color(0xfffaf0);
  for (let i = 0; i < pos.count; i += 3) {
    middle.set(0, 0, 0);
    for (let j = 0; j < 3; j++) middle.add(corner.fromBufferAttribute(pos, i + j));
    middle.normalize();
    let near = 0;
    for (let j = 0; j < corners.count; j++) near = Math.max(near, middle.dot(corner.fromBufferAttribute(corners, j)));
    for (let j = 0; j < 3; j++) (near > 0.93 ? dark : white).toArray(colors, (i + j) * 3);
  }
  g.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  return g;
}

const LINES = {
  butt: {
    soft: ["Hihi, das kitzelt im Pelz!", "Brumm? War das schon alles?"],
    firm: ["Aua! Volltreffer!", "Autsch, mein Bärenhintern!", "Brumm! Genau aufs Schwänzle!"],
    hard: ["ROOAAAR! Der brennt!", "Aaaah! Bärle kann nie wieder sitzen!"],
  },
  back: ["Uff! Das war der Rücken!", "Au, zu hoch! Weiter unten!"],
  legs: ["Au! Mei Haxn!", "Autsch, meine Tatze!"],
  head: ["Ey! Kopf gilt nicht!", "Spinnst du? Nicht auf den Kopf!"],
  frame: ["Haha, Alu!", "Klong! Knapp daneben!"],
  miss: ["Haha, daneben!", "Huhu, hier ist Bärle!", "Da ist ja ein Scheunentor kleiner!"],
  mate: ["Ey! Ich steh doch gar nicht im Tor!", "Au! Auf den Bären, Mann!"],
  short: ["Mehr Dampf! Der kommt ja gar nicht an!", "Fester! Bärle hat ein dickes Fell!"],
};

/** heightAt ist die Bodenhöhe. */
export function addBolzen(scene, { stage, camera, controls, heightAt }) {
  const field = new THREE.Group(), floor = heightAt(SPOT.x, SPOT.z);
  field.position.set(SPOT.x, floor, SPOT.z);
  field.rotation.y = SPOT.yaw;
  const ground = (x, z) => heightAt(...world(x, z)) - floor;
  const sphere = new THREE.Mesh(football(), new THREE.MeshLambertMaterial({ vertexColors: true, emissive: 0x2a2622 }));
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(BALL * 1.15, 16).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x2c2646, transparent: true, opacity: 0.4, depthWrite: false }));
  const ring = new Model(), stars = new THREE.Mesh(undefined, new THREE.MeshBasicMaterial({ vertexColors: true })); // Sternchen beim Treffer
  for (let i = 0; i < 9; i++) {
    const angle = (i / 9) * 6.28, far = i % 2 ? 0.34 : 0.46;
    ring.add(new THREE.OctahedronGeometry(i % 2 ? 0.04 : 0.055).scale(1, 1, 0.4), i % 2 ? 0xfff6e4 : 0xffd23e, { at: [Math.cos(angle) * far, Math.sin(angle) * far, 0], turn: [0, 0, angle] });
  }
  stars.geometry = ring.build();
  stars.visible = false;
  field.add(sphere, shadow, stars);
  scene.add(field);
  field.updateMatrixWorld();

  const person = (x, z, turn, look, size) => {
    const [px, pz] = world(x, z);
    return addPerson(scene, { x: px, y: heightAt(px, pz), z: pz, yaw: SPOT.yaw + turn, size, lively: true }, LOOKS[look]);
  };
  const keeper = person(0, KEEPER, 0, "bear", 1), mates = MATES.map((m) => person(m.x, m.z, m.turn, m.look, m.size));

  // Ablauf: aim (Spieler zielt) -> fly -> react (Reaktion) -> aim, nach fünf Schüssen over
  let state = "idle", age = 0, clock = 0, playing = false, shots = [], speaker = keeper;
  let hit = null, force = 0, frame = false, limp = "right", victim = null, flash = 1; // flash: Alter der Sternchen, ab 1 aus
  const ball = new THREE.Vector3(), speed = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), push = new THREE.Vector3(), axis = new THREE.Vector3();
  const points = () => shots.reduce((sum, shot) => sum + shot, 0);

  function say(text, who = keeper) {
    speaker = who;
    stage.say(text);
  }
  function showScore() {
    const balls = Array.from({ length: SHOTS }, (_, i) => `<i class="ball${i < shots.length ? (shots[i] === 3 ? " good" : shots[i] ? " fair" : " miss") : ""}"></i>`).join("");
    stage.score(`<b>Schüsse</b>${balls}<b>Punkte ${points()}</b>`);
  }
  function go(next) {
    state = next;
    age = 0;
    stage.aiming(next === "aim", next === "aim" && shots.length < 2);
    if (next === "aim" || next === "idle") {
      ball.set(0, ground(0, SPOT_Z) + BALL, SPOT_Z);
      speed.set(0, 0, 0);
      hit = victim = null;
      frame = false;
      force = 0;
    }
  }
  function reset() {
    shots = [];
    stage.forget();
    showScore();
    say("Bärlebolzen! Ich bin der Bärle. Fünf Schüsse, triff meinen Hintern!");
    go("aim");
  }

  function finish() {
    const sum = points();
    if (sum >= 12) say(`${sum} Punkte! Bärle sitzt heut nimmer. Nochmal?`);
    else if (sum >= 6) say(`${sum} Punkte. Das gibt blaue Flecken! Nochmal?`);
    else say(sum ? `Nur ${sum} ${sum === 1 ? "Punkt" : "Punkte"}? Das geht besser! Nochmal?` : "Kein einziger Treffer! Nochmal?");
    go("over");
  }

  /** Bärles Trefferzonen: [Zone, Gelenk, Anfang, Ende, Radius], von oben nach unten der Reihe nach geprüft. */
  const J = keeper.joints, at = (...v) => new THREE.Vector3(...v);
  const ZONES = [
    ["butt", J.pelvis, at(0, -0.045, -0.04), at(0, -0.045, -0.04), 0.19],
    ["head", J.head, at(0, 0.16, 0.02), at(0, 0.16, 0.02), 0.17],
    ["back", J.chest, at(0, 0.16, 0), at(0, 0.44, 0), 0.19],
    ...["right", "left"].flatMap((side) => [
      ["legs", J[side].leg, at(0, -0.08, 0), at(0, -0.4, 0), 0.1, side],
      ["legs", J[side].knee, at(0, 0, 0), at(0, -0.45, 0), 0.09, side],
    ]),
  ];
  /** Stößt den Ball von der Strecke a-b ab, wenn er näher als r ist. */
  function bump(r, bounce) {
    axis.subVectors(b, a);
    const along = Math.max(0, Math.min(1, push.subVectors(ball, a).dot(axis) / (axis.lengthSq() || 1)));
    push.subVectors(ball, a).addScaledVector(axis, -along);
    const off = push.length();
    if (off > r + BALL) return false;
    push.divideScalar(off || 1);
    const into = speed.dot(push);
    if (into < 0) speed.addScaledVector(push, -(1 + bounce) * into);
    ball.addScaledVector(push, r + BALL - off);
    return true;
  }

  /** Ein kurzes Stück Flug. Gewertet wird nur, bis der Schuss vorbei ist, danach prallt der Ball noch überall ab. */
  function step(dt) {
    const behind = ball.z < 0, counts = state === "fly" && !hit && !victim;
    speed.y -= GRAVITY * dt;
    ball.addScaledVector(speed, dt);
    if (Math.abs(ball.z - KEEPER) < 1.3) {
      const before = speed.length();
      for (const [zone, joint, start, end, r, side] of ZONES) {
        field.worldToLocal(joint.localToWorld(a.copy(start)));
        field.worldToLocal(joint.localToWorld(b.copy(end)));
        if (!bump(r, 0.35)) continue;
        if (counts) {
          hit = zone;
          force = before;
          flash = 0;
          stars.position.copy(ball);
          if (side) limp = side;
        }
        break;
      }
    }
    for (const [ax, ay, bx] of [[-HALF, 0, -HALF], [HALF, 0, HALF], [-HALF, BAR, HALF]]) { // Pfosten und Latte
      a.set(ax, ay, 0);
      b.set(bx, BAR, 0);
      if (bump(0.05, 0.5) && counts) frame = true;
    }
    MATES.forEach((m, i) => {
      a.set(m.x, 0.15, m.z);
      b.set(m.x, 1.5, m.z);
      if (bump(0.19, 0.3) && counts) victim = mates[i];
    });
    // Netz: hinter der Linie bremst es den Ball ab
    const net = -0.08 - Math.max(0, BAR - ball.y) * 0.55;
    if (behind && Math.abs(ball.x) < HALF && ball.y < BAR && ball.z < net + BALL) {
      ball.z = net + BALL;
      speed.set(speed.x * 0.3, Math.min(speed.y, 0) * 0.5, 0.4);
    }
    const low = ground(ball.x, ball.z) + BALL;
    if (ball.y < low) {
      ball.y = low;
      speed.y = speed.y < -0.6 ? -speed.y * 0.5 : 0;
      const drag = speed.y ? 0.86 : Math.exp(-dt * 1.4); // rollt aus
      speed.x *= drag;
      speed.z *= drag;
    }
  }

  function shoot(strength) {
    // Ziel: wo der Blick Bärles Ebene trifft
    const turned = camera.rotation.y - SPOT.yaw, tilt = camera.rotation.x, eye = field.worldToLocal(a.copy(camera.position));
    const deep = (eye.z - KEEPER - 0.2) / (Math.cos(turned) * Math.cos(tilt));
    const x = eye.x - Math.sin(turned) * Math.cos(tilt) * deep, y = eye.y + Math.sin(tilt) * deep, z = KEEPER + 0.2;
    const far = Math.hypot(x - ball.x, z - ball.z), t = far / TRUE, k = (PACE[0] + (PACE[1] - PACE[0]) * strength) / TRUE;
    speed.set((x - ball.x) / t, (y - ball.y) / t + (GRAVITY * t) / 2, (z - ball.z) / t).multiplyScalar(k);
    speed.y = Math.max(0.4, speed.y);
    go("fly");
  }

  /** Nach dem Treffer oder wenn der Ball vorbei ist. */
  function judge() {
    const score = hit ? POINTS[hit] : 0;
    shots.push(score);
    showScore();
    if (hit === "butt") say(pick(LINES.butt[force < 9 ? "soft" : force < 13.2 ? "firm" : "hard"]));
    else if (hit) say(pick(LINES[hit]));
    else if (victim) say(pick(LINES.mate), victim);
    else if (frame) say(pick(LINES.frame), pick(mates));
    else if (ball.z > 1) say(pick(LINES.short), pick(mates));
    else say(pick(LINES.miss));
    go("react");
  }

  const STOOP = { turn: Math.PI, bend: 1.2, rt: -0.42, rk: 0.52, lt: -0.42, lk: 0.52, rx: -0.62, lx: -0.62, rz: 0.16, lz: -0.16, re: -0.1, le: -0.1, yaw: 0, tilt: -0.5 };
  const RUB = { rx: 0.95, lx: 0.95, rz: 0.1, lz: -0.1, re: -0.75, le: -0.75 }; // beide Hände am Hintern
  /** Bärles Haltung. */
  function keeperPose(dt) {
    keeper.lift = 0;
    keeper.pace = 9;
    const beat = Math.sin(clock * 15), trot = { rt: -0.55 * Math.max(0, beat), rk: 1.1 * Math.max(0, beat), lt: -0.55 * Math.max(0, -beat), lk: 1.1 * Math.max(0, -beat) };
    if (state === "idle") return null;
    if (state === "aim" || state === "fly") {
      // hin und her, dabei wackelt der Hintern
      const wide = SWAY[Math.min(shots.length, SHOTS - 1)];
      const swing = Math.sin(clock * 1.7), step = Math.abs(Math.cos(clock * 1.7)) * Math.min(1, wide * 2), shuffle = Math.sin(clock * 11);
      keeper.slide += (wide * swing - keeper.slide) * (1 - Math.exp(-dt * 7));
      return { ...STOOP, roll: Math.sin(clock * 7) * 0.1, rt: STOOP.rt - 0.22 * step * Math.max(0, shuffle), rk: STOOP.rk + 0.44 * step * Math.max(0, shuffle), lt: STOOP.lt - 0.22 * step * Math.max(0, -shuffle), lk: STOOP.lk + 0.44 * step * Math.max(0, -shuffle) };
    }
    if (state === "over") {
      if (points() >= 6) return { ...RUB, turn: 0.5, bend: 0.15, lean: Math.sin(clock * 3) * 0.06 };
      keeper.lift = Math.abs(Math.sin(clock * 6)) * 0.12;
      return { rz: -2.6, lz: 2.6, re: -0.2, le: -0.2 };
    }
    if (age > 1.9) return STOOP; // wieder in Stellung
    if (hit === "butt") {
      const wild = force < 9 ? 0 : force < 13.2 ? 1 : 1.7;
      if (!wild) return { ...STOOP, bend: 0.75, roll: Math.sin(clock * 12) * 0.16, ...RUB, turn: Math.PI };
      keeper.pace = 18;
      if (age < 0.38) {
        keeper.lift = Math.sin((age / 0.38) * Math.PI) * 0.3 * wild;
        return { turn: Math.PI, bend: -0.3, tilt: -0.4, yaw: 0, rx: 0.2, lx: 0.2, rz: -2.2, lz: 2.2, rt: 0.35, rk: 0.7, lt: 0.35, lk: 0.7 };
      }
      keeper.lift = Math.abs(beat) * 0.1 * wild;
      return { ...RUB, ...trot, turn: Math.PI + Math.sin(age * 4) * 0.9 * wild, bend: 0.12, tilt: -0.35, yaw: 0 };
    }
    if (hit === "back") return { turn: Math.PI - 0.7, bend: -0.28, lean: 0.1, rx: 1.0, re: -1.0, rz: 0.12, lx: -0.2, lz: 0.5, tilt: -0.3, yaw: 0.6 };
    if (hit === "legs") {
      keeper.pace = 16;
      keeper.lift = Math.abs(Math.sin(clock * 9)) * 0.13;
      const [t, k] = limp === "right" ? ["rt", "rk"] : ["lt", "lk"];
      return { turn: Math.PI - 0.9, bend: 0.4, [t]: -1.35, [k]: 1.9, rx: -1.0, lx: -1.0, rz: 0.25, lz: -0.25, re: -0.5, le: -0.5, tilt: 0.2, yaw: 0.4 };
    }
    if (hit === "head") return { turn: 0, bend: 0.1, rx: -2.2 + Math.sin(clock * 14) * 0.25, rz: -0.2, re: -0.9, lx: 0.3, lz: 0.7, le: -1.4 };
    if (ball.z > 1) return { ...STOOP, roll: Math.sin(clock * 9) * 0.2 };
    keeper.lift = Math.abs(Math.sin(clock * 7)) * 0.08;
    return { turn: 0, rz: -2.5 + Math.sin(clock * 9) * 0.25, lz: 2.5 + Math.sin(clock * 9) * 0.25, re: -0.2, le: -0.2 }; // lacht den Schützen aus
  }
  /** Die zwei neben dem Tor. */
  function matePose(mate, i) {
    mate.lift = 0;
    const calm = i ? { lx: 0.35, lz: 0.75, le: -1.75 } : { rx: 0.45, lx: 0.45, rz: 0.12, lz: -0.12, re: -0.3, le: -0.3 }; // Hand in der Hüfte, Hände hinter dem Rücken
    if (state === "idle") return null;
    if (state !== "react" || age > 1.9) return calm;
    if (mate === victim) return { turn: 0, rx: -2.2 + Math.sin(clock * 14) * 0.25, rz: -0.2, re: -0.9, lx: 0.3, lz: 0.7, le: -1.4 }; // schimpft
    if (hit === "butt" && (i || force > 13.2)) {
      mate.lift = Math.abs(Math.sin(clock * 8 + i)) * 0.16;
      return { rz: -2.6, lz: 2.6, re: -0.2, le: -0.2 };
    }
    if (hit && hit !== "head") return { bend: 0.55 + Math.sin(clock * 13 + i) * 0.07, tilt: -0.3, rx: -0.9, lx: -0.9, rz: 0.35, lz: -0.35, re: -1.1, le: -1.1 }; // hält sich den Bauch vor Lachen
    return i ? { ...calm, rx: -1.5, rz: 0.3, re: -2.1, tilt: 0.3 } : { rz: -0.75, lz: 0.75, rx: -0.5, lx: -0.5, re: -0.9, le: -0.9 }; // Hand vor die Stirn, Schulterzucken
  }

  function leave() {
    playing = false;
    go("idle");
    keeper.slide = 0;
  }
  go("idle");

  return {
    greet: "Bärle ansprechen",
    place: { name: "Bärlebolzen", icon: "ball", x: SPOT.x, z: SPOT.z }, // Zeichen auf der Karte
    get playing() { return playing; },
    /** Steht der Spieler nah genug bei Bärle, den Jungs oder am Ball? */
    near(x, z) {
      return [[0, KEEPER], [0, SPOT_Z], ...MATES.map((m) => [m.x, m.z])].some(([u, v]) => {
        const [px, pz] = world(u, v);
        return Math.hypot(x - px, z - pz) < 2.4;
      });
    },
    start() {
      playing = true;
      const [x, z] = world(0, STAND);
      stage.open({
        x, z, up: 1.25, yaw: SPOT.yaw, pitch: -0.06, room: [0.46, 0.14], fov: [34, 50], charge: CHARGE, cross: true, leave,
        help: ["Maus bewegen: zielen. Linke Taste halten: Kraft holen, loslassen: schießen.", "Wischen: zielen. Knopf halten: Kraft holen, loslassen: schießen."],
      });
      reset();
    },
    /** Beschriftung für den Aktionsknopf. */
    get prompt() { return state === "over" ? "Nochmal" : state === "aim" && controls.touching && "Schießen"; },

    /** Ein Bild des Minispiels. held: Schusstaste gedrückt, action: E oder Knopf angetippt. */
    play(dt, held, action) {
      age += dt;
      stage.watch(dt);
      if (state === "aim") {
        const strength = stage.charge(dt, held);
        if (strength !== null) shoot(strength);
      } else if (state === "over" && action && age > 0.6) reset();
      else if (state === "react" && age > 2.5) {
        const open = SHOTS - shots.length;
        if (open) {
          say(open > 1 ? `Weiter, noch ${open} Schüsse!` : "Letzter Schuss, streng dich an!");
          go("aim");
        } else finish();
      }
      if (state === "fly" || state === "react") {
        for (let t = 0; t < dt; t += STEP) step(STEP);
        if (state === "fly" && (hit || victim || ball.z < -0.35 || age > 2 || (age > 0.5 && speed.length() < 1.2))) judge();
      }
      const { x, y, z } = speaker.joints.head.getWorldPosition(a);
      stage.speak(x, Math.max(y, floor + 1.25) + 0.25, z, 0.035);
    },

    /** Bewegt Ball und Figuren, auch außerhalb des Minispiels. */
    update(dt) {
      clock += dt;
      field.visible = Math.hypot(camera.position.x - SPOT.x, camera.position.z - SPOT.z) < 120;
      if (state !== "aim" && state !== "fly") keeper.slide *= state === "react" && age < 1.9 ? 1 : Math.exp(-dt * 4);
      sphere.position.copy(ball);
      sphere.rotateOnWorldAxis(axis.set(speed.z, 0, -speed.x).applyAxisAngle(THREE.Object3D.DEFAULT_UP, SPOT.yaw).normalize(), (Math.hypot(speed.x, speed.z) / BALL) * dt * 0.35);
      shadow.position.set(ball.x, ground(ball.x, ball.z) + 0.02, ball.z);
      flash = Math.min(1, flash + dt / 0.4);
      stars.visible = flash < 1;
      stars.scale.setScalar(0.4 + Math.sqrt(flash) * (0.4 + force * 0.05));
      stars.rotation.z = flash;
      field.updateMatrixWorld();
      keeper.pose = keeperPose(dt);
      keeper.update(dt, camera.position);
      mates.forEach((mate, i) => {
        mate.pose = matePose(mate, i);
        mate.update(dt, camera.position);
      });
    },
  };
}
