// Geisterstunde: In der Festhalle ist Halloween-Party, und der Spieler steht hinter der Bar. Hahn ansehen und halten, am Strich loslassen, dann
// den Gast ansehen und ausschenken. Auch der DJ bekommt Durst: Mit Getränk legt er einen Drop hin und das Trinkgeld zählt doppelt, ohne
// bleibt die Musik aus und es gibt nur die Hälfte. Gerechnet wird in Saalkoordinaten (siehe hall.js), der Spieler steht fest.
import * as THREE from "three";
import { GUESTS } from "./costumes.js";
import { paint } from "./facades.js";
import { COUNTER, CUP, DECKS, LAYER, STAGE, TAPS, TAP_Z, buildHall, cupDrink, cupGlass } from "./hall.js";
import { createMusic } from "./music.js";
import { Model } from "./props.js";

const HALL = { x: 300.3, z: -115.7, yaw: -2.5485 }; // Mitte der Festhalle in Spielkoordinaten, +z zeigt zum Haupteingang
const DOOR = { x: 286.6, z: -136.4 }, OUT = { x: 286.2, z: -137, yaw: 0.592 }; // vor der Tür: hier ansprechen, hier kommt man wieder heraus
const STAND = { z: [7.2, 8.3], up: 1.98, pitch: -0.15 }; // Kamera hinter der Theke, quer und hochkant
const TIME = 100; // Sekunden
const DRINKS = [ // flow: Becher je Sekunde
  { name: "Bier", color: 0xffbe2e, css: "#ffc233", flow: 0.6 },
  { name: "Hexentrank", color: 0x5fe03a, css: "#5fd23c", flow: 0.78 },
  { name: "Vampirblut", color: 0xd01c38, css: "#d8283f", flow: 0.68 },
  { name: "Kürbisbowle", color: 0xff7420, css: "#ff7a22", flow: 0.9 },
];
const MARK = 0.82, NICE = 0.045, FAIR = 0.13; // Eichstrich und erlaubte Abweichung für sehr gut und gut
const RUSH = 1.3; // so viel schneller läuft es am Ende aus dem Hahn
const SLOTS = [-0.3, -0.1, 0.1, 0.3], SLOT_Z = 5.74; // Tablett
const SPOTS = [-1.75, -0.6, 0.6, 1.75], LINE = 4.08; // Plätze an der Theke
const EVERY = [4.6, 2.3], PATIENCE = [25, 15], TWICE = [0.05, 0.6]; // Abstand der Gäste, Geduld, Anteil mit zwei Bestellungen: am Anfang und am Ende
const THIRST = [17, 46, 74], DRY = 15; // wann der DJ Durst bekommt und wie lange er wartet
const MOOD = { drop: 2, stop: 0.5 }; // Trinkgeld je nach Musik
const BUILD = 1.94, DROP = 12; // Anlauf (ein Takt) und Drop in Sekunden
const AIM = 0.3; // so weit neben dem Fadenkreuz wird noch getroffen, in Bogenmaß
const SAY = {
  nice: ["Genau bis zum Strich, Respekt!", "Gruselig gut eingeschenkt!", "So muss a Becher ausschauen!", "Sauber! Der Rest ist für dich!"],
  fair: ["Passt scho, danke!", "Prost!", "Geht runter wie Friedhofsnebel."],
  short: ["Des is ja nur a Schluck!", "Da is mehr Luft drin als Trank!"],
  over: ["Etz klebt alles!", "Do schwimmt ja die ganze Theke!"],
  more: ["Und des andere?", "Da fehlt noch was!"],
  wrong: ["Des hab ich net bestellt!", "Falscher Becher, Schatz!"],
  empty: ["Womit denn? Dein Tablett ist leer!"],
  late: ["Bis hier was kommt, bin ich mumifiziert!", "Dann geh ich halt tanzen!", "Do spukt's ja schneller als ihr zapft!"],
  thirst: ["He, Bar! Mir staubt's im Kehlkopf!", "Trockene Knochen legen nicht auf!", "Bar! Der DJ braucht was Flüssiges!"],
  stop: ["So, Musik aus! Erst was zu trinken!"],
  drop: ["Des läuft direkt durch! Und jetzt: HÄNDE HOCH!", "Ahh! Ipsheim, wo seid ihr?!", "Prost! Und jetzt wackelt die Halle!"],
};

const pick = (list) => list[Math.floor(Math.random() * list.length)];
const clamp = (v, low, high) => Math.max(low, Math.min(high, v));
const mix = ([a, b], k) => a + (b - a) * k;
const euros = (v) => `${v.toFixed(2).replace(".", ",")} €`;
const minutes = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** Becher mit Inhalt als Zeichen, Mitte bei x, y. */
function icon(c, x, y, k, drink) {
  const cup = (top) => {
    const w = 0.36 + 0.12 * top;
    return [[-w, 0.6 - 1.2 * top], [w, 0.6 - 1.2 * top], [0.36, 0.6], [-0.36, 0.6]];
  };
  const shape = (points, color) => {
    c.fillStyle = color;
    c.beginPath();
    for (const [u, v] of points) c.lineTo(u, v);
    c.fill();
  };
  const dot = (u, v, r, color) => {
    c.fillStyle = color;
    c.beginPath();
    c.arc(u, v, r, 0, 6.3);
    c.fill();
  };
  c.save();
  c.translate(x, y);
  c.scale(k, k);
  if (drink === 3) shape([[0.1, -0.2], [0.34, -1.02], [0.44, -1], [0.2, -0.2]], "#2a2433");
  shape(cup(1), "#dfe3f2");
  shape(cup(0.86), DRINKS[drink].css);
  if (drink === 0) for (const [u, r] of [[-0.3, 0.17], [-0.05, 0.22], [0.24, 0.18]]) dot(u, -0.5, r, "#fffdf6");
  if (drink === 1) {
    for (const [u, v, r] of [[-0.2, 0.3, 0.07], [0.22, 0.38, 0.05], [0.2, -0.02, 0.06]]) dot(u, v, r, "#c8ff9e");
    for (const [r, color] of [[0.24, "#fffdf6"], [0.12, "#3a62c8"], [0.06, "#1a1026"]]) dot(-0.06, -0.42, r, color); // Glupschauge
  }
  if (drink === 2) shape([[0, 0.14], [-0.08, -0.02], [-0.32, -0.14], [-0.24, 0.12], [-0.12, 0.1], [0, 0.32], [0.12, 0.1], [0.24, 0.12], [0.32, -0.14], [0.08, -0.02]], "#5a0a1c");
  if (drink === 3) {
    dot(-0.34, -0.56, 0.26, "#ffb238");
    dot(-0.34, -0.56, 0.17, "#ffe08a");
  }
  c.restore();
}
/** Bestellung als Blase, der Rand zeigt die Geduld. */
const order = (drinks, color) => paint(60 + drinks.length * 100, 176, (c, w) => {
  c.fillStyle = color;
  c.beginPath();
  c.roundRect(4, 4, w - 8, 134, 34);
  c.moveTo(w / 2 - 24, 130);
  c.lineTo(w / 2, 172);
  c.lineTo(w / 2 + 24, 130);
  c.fill();
  c.fillStyle = "#fff6e4";
  c.beginPath();
  c.roundRect(15, 15, w - 30, 112, 25);
  c.fill();
  drinks.forEach((drink, i) => icon(c, 80 + i * 100, 78, 56, drink));
});
/** Schildchen vor den Hähnen, alle auf einem Bild. */
const labels = () => paint(512, 512, (c, w) => DRINKS.forEach(({ name, css }, i) => {
  c.fillStyle = css;
  c.fillRect(0, i * 128, w, 128);
  c.fillStyle = "#2a2433";
  c.fillRect(8, i * 128 + 8, w - 16, 112);
  c.fillStyle = css;
  c.font = "700 74px 'Trebuchet MS', system-ui, sans-serif";
  c.textAlign = "center";
  c.textBaseline = "middle";
  c.fillText(name, w / 2, i * 128 + 68, w - 40);
}));
/** Verzierung je Getränk, Ursprung am Boden des Bechers: Schaum, Glupschauge, Fledermaus-Spieß, Orange mit Halm. */
const garnish = () => {
  const { high, top } = CUP, y = high * MARK, straw = (m, x) => m.rod(0.0065, 0.24, [x, y + 0.02, -0.01], 0x2a2433, { sides: 6, turn: [0, 0, -0.18] });
  return [
    new Model().rod(top * 0.9, 0.03, [0, y + 0.01, 0], 0xfffaf0, { sides: 12 }).ball(0.025, [0.02, y + 0.03, 0.01], 0xfffaf0, { detail: 1 }).ball(0.022, [-0.02, y + 0.028, 0.015], 0xfffaf0, { detail: 1 }),
    straw(new Model(), 0.02).ball(0.026, [-0.012, y + 0.012, 0.02], 0xfffaf0, { detail: 1 }).ball(0.014, [-0.012, y + 0.022, 0.036], 0x3a62c8, { detail: 1 }).ball(0.007, [-0.012, y + 0.026, 0.047], 0x1a1026, { detail: 1 }),
    straw(new Model(), 0.022).box([0.05, 0.022, 0.004], [-0.035, y + 0.06, 0.01], 0x2a2433, { turn: [0, 0, 0.4] }).box([0.05, 0.022, 0.004], [0.008, y + 0.06, 0.01], 0x2a2433, { turn: [0, 0, -0.4] }).rod(0.003, 0.09, [-0.014, y + 0.025, 0.01], 0xe2bd74, { sides: 4 }),
    straw(new Model(), 0.02).rod(0.04, 0.009, [-0.05, high + 0.006, 0], 0xff9a24, { sides: 16, turn: [Math.PI / 2, 0, 0] }).rod(0.033, 0.011, [-0.05, high + 0.006, 0], 0xffd27a, { sides: 16, turn: [Math.PI / 2, 0, 0] }),
  ].map((m) => m.build());
};

export function addBar(scene, { stage, camera, controls, heightAt }) {
  const floor = heightAt(DOOR.x, DOOR.z), music = createMusic(), most = TAPS.length + SLOTS.length + 6;
  let hall = null, crew = [], signs = [], glasses = null, drinks = null, extras = [], stream = null, arrow = null, drops = null;

  /** Der Saal entsteht erst beim ersten Betreten, das hält die Ladezeit kurz. */
  function furnish() {
    hall = buildHall(scene, { x: HALL.x, y: floor, z: HALL.z, yaw: HALL.yaw });
    crew = GUESTS.map((look, i) => {
      const who = hall.person(0, 0, 0, 0, look, 0.95 + (i % 3) * 0.04);
      who.pace = 12;
      who.cup = hall.put(served[0], undefined, who.joints.right.hand);
      return { who, busy: false };
    });
    const plain = new THREE.MeshLambertMaterial({ vertexColors: true });
    drinks = hall.many(cupDrink(), most, new THREE.MeshBasicMaterial({ vertexColors: true })); // leuchten im Schwarzlicht
    extras = garnish().map((geometry) => hall.many(geometry, most, plain));
    glasses = hall.many(cupGlass(MARK), most, new THREE.MeshLambertMaterial({ vertexColors: true, transparent: true, opacity: 0.42, depthWrite: false, side: THREE.DoubleSide }));
    stream = hall.put(new THREE.CylinderGeometry(0.009, 0.007, 1, 7).translate(0, -0.5, 0), new THREE.MeshBasicMaterial());
    arrow = hall.put(new THREE.ConeGeometry(0.05, 0.09, 4).rotateX(Math.PI), new THREE.MeshBasicMaterial({ color: 0xfff6e4, depthTest: false, transparent: true }));
    arrow.renderOrder = 901;
    drops = hall.many(new THREE.OctahedronGeometry(0.014), 40, new THREE.MeshBasicMaterial());
    // Tablett und Schildchen
    hall.put(new Model().box([0.86, 0.016, 0.25], [0, COUNTER.high + 0.008, SLOT_Z], 0x35303f).box([0.88, 0.03, 0.012], [0, COUNTER.high + 0.015, SLOT_Z + 0.125], 0x5a5368).box([0.88, 0.03, 0.012], [0, COUNTER.high + 0.015, SLOT_Z - 0.125], 0x5a5368).build());
    const sign = new THREE.MeshBasicMaterial({ map: labels() });
    TAPS.forEach((x, i) => {
      const plate = new THREE.PlaneGeometry(0.44, 0.11), uv = plate.attributes.uv;
      for (let k = 0; k < uv.count; k++) uv.setY(k, 1 - (i + 1 - uv.getY(k)) / 4);
      const mesh = hall.put(plate, sign);
      mesh.position.set(x, COUNTER.high + 0.045, TAP_Z + 0.2);
      mesh.rotation.x = -0.7;
    });
    signs = [...SPOTS, 0].map(() => {
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ depthTest: false, transparent: true }));
      sprite.renderOrder = 900;
      hall.hall.add(sprite);
      return sprite;
    });
    hall.settle();
  }
  /** Becher in der Hand eines Gasts: Die Hand zeigt nach vorn, oben ist dann +z. */
  const served = DRINKS.map(({ color: hex }) => new Model().rod(CUP.bottom * 1.1, CUP.high, [0, 0.05, 0], hex, { top: CUP.top * 1.1, sides: 12 }).rod(CUP.top * 1.12, 0.03, [0, 0.16, 0], 0xf4f6ff, { sides: 12 }).build().rotateX(Math.PI / 2));
  const cache = new Map();
  function face(list, color) {
    const key = list.join() + color;
    if (!cache.has(key)) cache.set(key, order(list, color));
    return cache.get(key);
  }

  // Ablauf: idle -> wait (die Uhr läuft ab dem ersten Becher) -> serve -> over
  let state = "idle", age = 0, clock = 0, playing = false, was = true, talk = 0, speaker = null, shown = "", quick = null, target = null;
  let time = TIME, sold = 0, tips = 0, best = 0, next = 0, taught = false;
  let guests = [], tray = [], flights = [], splash = [], pour = null;
  let mode = "groove", since = 0; // was der DJ spielt und seit wann
  const thirst = { drink: -1, left: 0, turn: 0, drinks: 0 };
  const mouth = new THREE.Vector3(), point = new THREE.Vector3(), part = new THREE.Matrix4(), turnBy = new THREE.Quaternion(), color = new THREE.Color();

  const go = (to) => ([state, age] = [to, 0]);
  const set = (to) => ([mode, since] = [to, 0]);
  const progress = () => 1 - time / TIME;
  /** who: Gast, der spricht, sonst der DJ. */
  function say(text, who = null, hold = 3) {
    stage.say(text);
    talk = hold;
    speaker = who;
  }
  function showScore() {
    const text = `<b>${minutes(Math.ceil(time))}</b><i class="drink"></i><b>${sold}</b><b>${euros(tips)}</b>${MOOD[mode] && state !== "over" ? `<b class="${mode}">${mode === "drop" ? "x2" : "x½"}</b>` : ""}`;
    if (text !== shown) stage.score((shown = text));
  }

  function invite(there = false) {
    const free = SPOTS.map((_, i) => i).filter((i) => !guests.some((g) => g.spot === i)), idle = crew.filter((c) => !c.busy);
    if (!free.length || !idle.length) return;
    const spot = pick(free), actor = pick(idle), list = [Math.floor(Math.random() * 4)], patience = mix(PATIENCE, progress()) * (there ? 1.4 : 1);
    if (Math.random() < mix(TWICE, progress())) list.push(Math.floor(Math.random() * 4));
    actor.busy = true;
    actor.who.cup.visible = false;
    guests.push({ actor, spot, x: there ? SPOTS[spot] : SPOTS[spot] * 1.5 + Math.random() - 0.5, z: there ? LINE : 1.2, state: there ? "wait" : "come", list: list.sort(), patience: patience * (1 + 0.25 * (list.length - 1)), left: patience * (1 + 0.25 * (list.length - 1)), t: 0, tip: 0, phase: Math.random() * 6 });
  }
  function reset() {
    time = TIME;
    sold = tips = 0;
    next = EVERY[0];
    tray = SLOTS.map(() => null);
    flights = [];
    splash = [];
    pour = null;
    for (const g of guests) g.actor.busy = false;
    guests = [];
    Object.assign(thirst, { drink: -1, left: 0, turn: 0, drinks: 0 });
    set("groove");
    for (let i = 0; i < 2; i++) invite(true);
    say("Servus, hier spricht DJ Rippchen! Du bist heut die Bar: Hahn halten, am Strich loslassen, Gast anklicken!", null, 8);
    stage.hint(true);
    go("wait");
  }
  function finish() {
    const record = tips > best && best > 0;
    best = Math.max(best, tips);
    const verdict = sold < 10 ? "Naja, fürs erste Mal." : sold < 20 ? "Nicht schlecht!" : sold < 30 ? "Stark, dich nehm ich mit auf Tour!" : "Du bist ja schneller als der Sensenmann!";
    if (pour) music.pour();
    pour = null;
    thirst.drink = -1;
    for (const g of guests) if (g.state !== "go") Object.assign(g, { state: "go", t: 0 });
    set("drop");
    say(`Geisterstunde vorbei! ${sold} Becher, ${euros(tips)} Trinkgeld. ${verdict} ${record ? "Rekord! " : best > tips ? `Rekord: ${euros(best)}. ` : ""}Nochmal?`, null, Infinity);
    stage.hint(false);
    stage.gauge();
    go("over");
  }

  /** Güte eines Bechers: nice, fair, short oder over. */
  const grade = ({ full, over }) => (over ? "over" : Math.abs(full - MARK) < NICE ? "nice" : Math.abs(full - MARK) < FAIR ? "fair" : full < MARK ? "short" : "over");
  const WORTH = { nice: 1.5, fair: 1, short: 0.3, over: 0.4 };
  /** Fliegender Becher: gleitet in dur Sekunden von a nach b, unterwegs arc höher. */
  const fly = (cup, a, b, dur, arc, done) => flights.push({ cup, a, b, dur, arc, done, t: 0 });
  const slot = (i) => [SLOTS[i], COUNTER.high + 0.016, SLOT_Z];

  function tap(dt, held) {
    const { i } = pour, spout = [TAPS[i], COUNTER.high + 0.024, TAP_Z];
    if (held && pour.full < 1.1) {
      pour.full += DRINKS[i].flow * mix([1, RUSH], progress()) * dt;
      if (pour.full > 1) spill(spout, DRINKS[i].color, 2);
      stage.gauge(Math.min(1, pour.full), MARK);
      music.pour(Math.min(1, pour.full));
      return;
    }
    music.pour();
    stage.gauge();
    const cup = { drink: i, full: Math.min(1, pour.full), over: pour.full > 1, ready: false }, free = tray.indexOf(null);
    pour = null;
    if (cup.full < 0.12) return;
    tray[free] = cup;
    fly(cup, spout, slot(free), 0.28, 0.12, () => (cup.ready = true));
    if (grade(cup) === "nice") music.ding(true);
    if (!taught) say(cup.over ? "Hoppla, übergelaufen! Früher loslassen." : "Und jetzt ab damit zum Gast!", null, 3);
  }
  function spill([x, y, z], hex, count) {
    for (let i = 0; i < count && splash.length < 40; i++) splash.push({ hex, x: x + (Math.random() - 0.5) * 0.08, y: y + CUP.high, z: z + (Math.random() - 0.5) * 0.08, vx: (Math.random() - 0.5) * 0.9, vy: 0.3 + Math.random() * 0.8, vz: (Math.random() - 0.2) * 0.7 });
  }
  /** Nimmt den vollsten passenden Becher vom Tablett. */
  function take(drink) {
    let found = -1;
    tray.forEach((cup, i) => {
      if (cup?.ready && cup.drink === drink && (found < 0 || WORTH[grade(cup)] > WORTH[grade(tray[found])])) found = i;
    });
    if (found < 0) return null;
    const cup = tray[found];
    tray[found] = null;
    return { cup, from: slot(found) };
  }
  function refuse(who, text) {
    say(text, who);
    music.ding(false);
    if (who) who.left = Math.max(1, who.left - 1.5);
  }
  function serve(g) {
    const got = g.list.map((drink) => ({ drink, ...take(drink) })).filter((q) => q.cup);
    if (!got.length) return refuse(g, pick(tray.some(Boolean) ? SAY.wrong : SAY.empty));
    const haste = 0.55 + 0.45 * (g.left / g.patience), marks = got.map(({ cup }) => grade(cup)), worst = ["over", "short", "fair", "nice"].find((name) => marks.includes(name));
    for (const { drink, cup, from } of got) {
      g.list.splice(g.list.indexOf(drink), 1);
      const tip = WORTH[grade(cup)] * haste * (MOOD[mode] ?? 1);
      tips += Math.round(tip * 10) / 10;
      sold++;
      fly(cup, from, [g.x - 0.18, 1.18, g.z + 0.32], 0.3, 0.16, () => {
        Object.assign(g, { mug: true });
        Object.assign(g.actor.who.cup, { visible: true, geometry: served[drink] });
      });
    }
    music.ding(true);
    if (g.list.length) g.left = Math.min(g.patience, g.left + 5);
    else Object.assign(g, { state: "happy", t: 0 });
    say(pick(g.list.length && worst !== "over" ? SAY.more : SAY[worst]), g);
    if (!taught) stage.hint(false);
    taught = true;
  }
  /** Der Becher wandert über die Köpfe der Tanzenden zum DJ. */
  function pass() {
    const got = take(thirst.drink);
    if (!got) return refuse(null, `Ich wollte ${DRINKS[thirst.drink].name}!`);
    thirst.drink = -1;
    fly(got.cup, got.from, [0.3, DECKS.high + 0.3, DECKS.z], 2.4, 0.75, () => {
      sold++;
      thirst.drinks = 1.3;
      say(pick(SAY.drop), null, 3.6);
      if (state !== "over") set("rise");
    });
    flights.at(-1).crowd = true;
    say("Einfach durchreichen, immer über die Köpfe!", null, 2.4);
  }

  /** Alles, worauf man zeigen kann, mit seinem Punkt im Saal. */
  function aims() {
    const list = TAPS.map((x, i) => ({ key: `tap${i}`, row: 0, i, at: [x, 1.24, TAP_Z] }));
    for (const g of guests) if (g.state === "wait") list.push({ key: `spot${g.spot}`, row: 1, g, at: [g.x, 1.55, g.z] });
    if (thirst.drink >= 0) list.push({ key: "dj", row: 1, dj: true, at: [0, 2.55, DECKS.z - 0.7] });
    if (tray.some((cup) => cup?.ready)) list.push({ key: "tray", row: 0, tray: true, at: [0, 1.12, SLOT_Z] });
    for (const t of list) {
      const [wx, wz] = hall.world(t.at[0], t.at[2]);
      point.set(wx, floor + t.at[1], wz).sub(camera.position);
      Object.assign(t, { yaw: Math.atan2(-point.x, -point.z), pitch: Math.atan2(point.y, Math.hypot(point.x, point.z)) });
      const dy = Math.atan2(Math.sin(t.yaw - camera.rotation.y), Math.cos(t.yaw - camera.rotation.y));
      t.off = Math.hypot(dy, t.pitch - camera.rotation.x) * (t.key === target?.key ? 0.85 : 1); // das alte Ziel hält ein wenig fest
      t.turn = dy;
    }
    return list;
  }
  /** Mit A und D springt der Blick zum nächsten Ziel, mit W und S zwischen Gästen und Hähnen. */
  function hop(list, held) {
    for (const way of controls.moves()) {
      if (controls.touching || (way === "up" && held)) continue; // Wischen dreht schon den Blick, die Leertaste zapft
      const row = target?.row ?? 0, side = way === "left" ? 1 : -1;
      const reach = way === "left" || way === "right" ? list.filter((t) => t.row === row && !t.tray && t.key !== target?.key && t.turn * side > 0.03) : list.filter((t) => t.row === (way === "up" ? 1 : 0) && !t.tray && t.row !== row);
      const to = reach.sort((a, b) => Math.abs(a.turn) - Math.abs(b.turn))[0];
      if (to) quick = { yaw: camera.rotation.y + to.turn, pitch: to.pitch, t: 0 };
    }
  }
  /** Was die Taste gerade tut: {name, run} oder nichts. */
  function option() {
    if (state === "over") return age < 2.5 ? null : { name: "Nochmal", run() { // erst nach einer Pause, sonst löst das letzte Ausschenken es aus
      stage.blink();
      reset();
    } };
    if (!target) return null;
    if (target.g) return { name: "Ausschenken", run: () => serve(target.g) };
    if (target.dj) return { name: "Zum DJ durchreichen", run: pass };
    if (target.tray) return { name: "Letzten Becher wegkippen", run() {
      const i = tray.findLastIndex((cup) => cup?.ready), [x, y, z] = slot(i);
      spill([x, y, z], DRINKS[tray[i].drink].color, 10);
      tray[i] = null;
    } };
    if (!tray.includes(null)) return { name: "Tablett ist voll", run() {} };
    return { name: `${DRINKS[target.i].name} zapfen`, run() {
      pour = { i: target.i, full: 0 };
      if (state === "wait") go("serve");
    } };
  }

  /** Gäste kommen aus der Menge, warten, freuen sich und gehen wieder tanzen. */
  function attend(dt) {
    const hurry = mode === "stop" ? 1.6 : 1;
    for (const g of guests) {
      const { who } = g.actor;
      g.t += dt;
      let pose = {}, turn = 0, walk = false;
      if (g.state === "come" || g.state === "go") {
        const tx = g.state === "come" ? SPOTS[g.spot] : SPOTS[g.spot] * 1.4, tz = g.state === "come" ? LINE : 0.9, dx = tx - g.x, dz = tz - g.z, far = Math.hypot(dx, dz), step = Math.min(far, dt * 1.9);
        if (far < 0.05) {
          if (g.state === "go") g.gone = true;
          Object.assign(g, { state: g.state === "come" ? "wait" : "go", t: 0 });
        } else {
          g.x += (dx / far) * step;
          g.z += (dz / far) * step;
          turn = Math.atan2(dx, dz);
          walk = true;
        }
      }
      if (g.state === "wait" && state === "serve") {
        g.left -= dt * hurry;
        if (g.left <= 0) {
          say(pick(SAY.late), g);
          music.ding(false);
          Object.assign(g, { state: "go", t: 0 });
        }
      }
      if (g.state === "happy" && g.t > 1.7) Object.assign(g, { state: "go", t: 0 });
      const nod = Math.sin(music.beat * Math.PI + g.phase), drink = { rx: -1.15, rz: 0.12, re: -0.75 };
      if (walk) {
        const s = Math.sin(g.t * 9), up = Math.max(0, s), down = Math.max(0, -s);
        pose = { rt: -0.55 * up + 0.35 * down, rk: 0.7 * up, lt: -0.55 * down + 0.35 * up, lk: 0.7 * down, rx: s * 0.4, lx: -s * 0.4, ...(g.mug ? drink : {}) };
      } else if (g.state === "happy") pose = g.t > 0.5 && g.t < 1.2 ? { ...drink, rx: -1.25, rz: 0.55, re: -1.75, tilt: -0.3 } : { ...drink, lx: -2.5, lz: 0.35, le: -0.3, lean: nod * 0.05 };
      else {
        const cross = g.left / g.patience < 0.3;
        pose = cross ? { rx: -2.3 + Math.sin(clock * 9) * 0.25, rz: -0.35, re: -0.5, lx: -0.75, lz: -0.22, le: -0.9, lean: 0.05 } // winkt ungeduldig
          : { bend: 0.1, lean: nod * 0.045, rx: -0.75, rz: 0.22, re: -0.9, lx: -0.75, lz: -0.22, le: -0.9, ...(g.mug ? drink : {}) }; // Hände auf der Theke
      }
      who.pose = pose;
      who.lift = walk ? Math.abs(Math.sin(g.t * 9)) * 0.03 : g.state === "happy" ? Math.abs(nod) * 0.06 : 0;
      const [wx, wz] = hall.world(g.x, g.z);
      who.shown = !g.gone;
      who.move(wx, floor, wz, HALL.yaw + turn);
    }
    guests = guests.filter((g) => {
      if (g.gone) g.actor.busy = false;
      return !g.gone;
    });
    for (const { who, busy } of crew) {
      who.shown = busy;
      who.update(dt, camera.position);
    }
  }
  /** Durst, Anlauf, Drop und Stille. */
  function spin(dt) {
    since += dt;
    thirst.drinks -= dt;
    if (mode === "rise" && since > BUILD) set("drop");
    else if (mode === "drop" && since > DROP && state !== "over") set("groove");
    if (state !== "serve") return;
    if (thirst.drink < 0 && thirst.turn < THIRST.length && TIME - time > THIRST[thirst.turn] && mode === "groove" && !flights.some((f) => f.crowd)) {
      thirst.turn++;
      Object.assign(thirst, { drink: Math.floor(Math.random() * 4), left: DRY });
      say(pick(SAY.thirst), null, 4);
    }
    if (thirst.drink < 0) return;
    thirst.left -= dt;
    if (thirst.left <= 0 && mode === "groove") {
      set("stop");
      say(pick(SAY.stop), null, 4);
    }
  }

  function draw(dt) {
    let n = 0;
    const counts = extras.map(() => 0);
    const show = ([x, y, z], cup, lean = 0) => {
      const full = cup ? Math.min(1, cup.full) : 0, k = (CUP.bottom + (CUP.top - CUP.bottom) * full) / CUP.top;
      turnBy.setFromAxisAngle(point.set(0, 0, 1), lean);
      glasses.setMatrixAt(n, part.compose(point.set(x, y, z), turnBy, mouth.set(1, 1, 1)));
      drinks.setMatrixAt(n, part.compose(point.set(x, y + 0.004, z), turnBy, mouth.set(k, Math.max(0.001, full * 0.98), k)));
      drinks.setColorAt(n++, color.set(cup ? DRINKS[cup.drink].color : 0xffffff));
      if (cup && full > 0.5 && !cup.wet) extras[cup.drink].setMatrixAt(counts[cup.drink]++, part.compose(point.set(x, y + (full - MARK) * CUP.high, z), turnBy, mouth.set(1, 1, 1)));
    };
    TAPS.forEach((x, i) => show([x, COUNTER.high + 0.024, TAP_Z], pour?.i === i ? { drink: i, full: pour.full, wet: i > 0 } : null));
    tray.forEach((cup, i) => cup?.ready && show(slot(i), cup));
    let above = null;
    flights = flights.filter((f) => {
      f.t = Math.min(1, f.t + dt / f.dur);
      const k = f.t * f.t * (3 - 2 * f.t), hill = f.crowd ? Math.min(1, 5 * f.t, 5 * (1 - f.t)) : 4 * f.t * (1 - f.t), at = f.a.map((v, i) => v + (f.b[i] - v) * k);
      at[1] += f.arc * hill + (f.crowd ? Math.abs(Math.sin(f.t * 16)) * 0.09 * hill : 0);
      show(at, f.cup, f.crowd ? Math.sin(f.t * 21) * 0.16 * hill : 0);
      if (f.crowd) above = { x: at[0], z: at[2] };
      if (f.t >= 1) f.done();
      return f.t < 1;
    });
    glasses.count = drinks.count = n;
    glasses.instanceMatrix.needsUpdate = drinks.instanceMatrix.needsUpdate = drinks.instanceColor.needsUpdate = true;
    extras.forEach((mesh, i) => {
      mesh.count = counts[i];
      mesh.visible = counts[i] > 0;
      mesh.instanceMatrix.needsUpdate = true;
    });

    stream.visible = Boolean(pour);
    if (pour) {
      const top = COUNTER.high + 0.31, low = COUNTER.high + 0.03 + Math.min(1, pour.full) * CUP.high;
      stream.material.color.set(DRINKS[pour.i].color);
      stream.position.set(TAPS[pour.i], top, TAP_Z);
      stream.scale.set(1, Math.max(0.01, top - low), 1);
      stream.updateMatrixWorld();
    }
    splash = splash.filter((d) => {
      d.vy -= 9.8 * dt;
      d.x += d.vx * dt;
      d.y += d.vy * dt;
      d.z += d.vz * dt;
      return d.y > COUNTER.high;
    });
    splash.forEach((d, i) => {
      drops.setMatrixAt(i, part.makeTranslation(d.x, d.y, d.z));
      drops.setColorAt(i, color.set(d.hex));
    });
    drops.count = splash.length;
    drops.visible = splash.length > 0;
    drops.instanceMatrix.needsUpdate = true;
    if (drops.instanceColor) drops.instanceColor.needsUpdate = true;

    // Bestellungen über den Köpfen
    const board = (sprite, on, list, left, aimed, x, y, z, size) => {
      sprite.visible = on;
      if (!on) return;
      const map = face(list, left > 0.55 ? "#5aa04c" : left > 0.28 ? "#f2b63f" : "#db4438"), k = size * (aimed ? 1.14 : 1);
      if (sprite.material.map !== map) {
        sprite.material.map = map;
        sprite.material.needsUpdate = true;
      }
      sprite.scale.set((k * (60 + list.length * 100)) / 176, k, 1);
      sprite.position.set(x + (left < 0.28 ? Math.sin(clock * 24) * 0.014 * size : 0), y, z);
      sprite.updateMatrixWorld();
    };
    SPOTS.forEach((_, i) => {
      const g = guests.find((q) => q.spot === i && q.state === "wait");
      board(signs[i], Boolean(g), g?.list, g ? g.left / g.patience : 0, target?.g === g, g?.x, 2.3, g?.z, 0.5);
    });
    board(signs[4], thirst.drink >= 0, [thirst.drink], thirst.left / DRY, target?.dj, 0, STAGE.high + 3.05, DECKS.z - 0.4, 1.5);

    const pointed = !pour && state !== "over" && target && !target.g && !target.dj;
    arrow.visible = Boolean(pointed);
    if (pointed) {
      arrow.position.set(target.at[0], (target.tray ? 1.42 : 1.36) + Math.sin(clock * 6) * 0.012, target.at[2] + (target.tray ? 0 : 0.1));
      arrow.updateMatrixWorld();
    }
    return above;
  }

  /** Kamera an ihren Platz, je nach Hoch- oder Querformat. */
  function stand() {
    const [wx, wz] = hall.world(0, STAND.z[camera.aspect < 1 ? 1 : 0]);
    stage.carry(wx, floor + STAND.up, wz, HALL.yaw, STAND.pitch);
  }
  function leave() {
    playing = false;
    camera.layers.set(0);
    music.pour();
    if (pour) pour = null;
    stage.gauge();
    go("idle");
  }

  return {
    greet: "Zur Halloween-Party",
    place: { name: "Geisterstunde", icon: "pumpkin", x: DOOR.x, z: DOOR.z }, // Zeichen auf der Karte
    get playing() { return playing; },
    near: (x, z) => Math.hypot(x - DOOR.x, z - DOOR.z) < 2.1,
    start() {
      if (!hall) furnish();
      playing = true;
      stage.blink();
      const [wx, wz] = hall.world(0.5, 8.2);
      camera.layers.set(LAYER);
      camera.position.set(wx, floor + 2.2, wz);
      camera.rotation.set(-0.05, HALL.yaw, 0);
      stage.open({
        x: wx, z: wz, yaw: HALL.yaw, pitch: STAND.pitch, room: [0.85, 0.5], fov: [58, 70], charge: 1, cross: true, calm: 0.75, low: true, back: OUT, leave,
        help: ["Hahn ansehen und Maustaste halten, am blauen Strich loslassen. Dann den Gast ansehen und klicken. Auch: A, D, W, S und Leertaste.", "Umsehen: wischen. Hahn ansehen und den Knopf halten, am blauen Strich loslassen. Dann den Gast ansehen und tippen."],
        sound: () => (music.toggle(), !music.muted), loud: !music.muted,
      });
      stand();
      was = true;
      taught = false;
      reset();
      stage.aiming(true);
      stage.gauge();
      showScore();
    },
    get prompt() {
      if (pour) return "Loslassen am Strich";
      return option()?.name;
    },
    play(dt, held) {
      stand();
      stage.watch(dt);
      if (state === "serve") time = Math.max(0, time - dt);
      const list = aims();
      if (pour) tap(dt, held);
      else {
        hop(list, held);
        const near = list.reduce((a, b) => (b.off < a.off ? b : a));
        target = near.off < AIM ? near : null;
        if (held && !was) option()?.run();
      }
      was = held;
      if (quick) {
        quick.t += dt;
        const k = 1 - Math.exp(-dt * 16);
        camera.rotation.y += Math.atan2(Math.sin(quick.yaw - camera.rotation.y), Math.cos(quick.yaw - camera.rotation.y)) * k;
        camera.rotation.x += (quick.pitch - camera.rotation.x) * k;
        if (quick.t > 0.3) quick = null;
      }
      if (state === "serve") {
        next -= dt;
        const most = progress() < 0.12 ? 2 : progress() < 0.35 ? 3 : 4;
        if ((next <= 0 || !guests.length) && guests.length < most) {
          invite();
          next = mix(EVERY, progress());
        }
        if (time <= 0) finish();
      }
      showScore();
    },
    update(dt) {
      music.update(dt, playing && controls.active(), mode);
      if (!playing) return;
      if (!controls.active()) dt = 0; // Pause
      clock += dt;
      age += dt;
      talk -= dt;
      if (talk <= 0) stage.say("");
      spin(dt);
      attend(dt);
      const cup = draw(dt);
      hall.update(dt, { clock, beat: music.beat, mode, mood: thirst.drinks > 0 ? "drinks" : thirst.drink >= 0 ? "thirsty" : "", cup, eye: camera.position });
      const [wx, wz] = speaker ? hall.world(speaker.x, speaker.z) : hall.world(0, DECKS.z - 0.7);
      stage.call(mouth.set(wx, floor + (speaker ? 1.62 : 2.6), wz), speaker ? 0.05 : 0.03);
    },
  };
}
