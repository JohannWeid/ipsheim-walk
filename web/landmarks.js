// Nachgebaute Häuser: Fachwerk, Loggia, Balkon, Zäune, Vordächer, Pflanzen und Schilder. Maße und Farben kommen aus tools/landmarks.py.
import * as THREE from "three";
import { paint } from "./facades.js";
import { painted } from "./style.js";
import { leafBall } from "./trees.js";

const FIELDS = 10; // Form, x, y, z (Mitte), Drehung um die Hochachse, Neigung in der Ansicht, Breite, Höhe, Tiefe, Farbe als 0xrrggbb
const CELL = 70, FAR = 420; // Meter

/** Einheitskörper, Reihenfolge wie in tools/landmarks.py: Kasten, Rundstab, Laub, Ring, Spitzdach. */
const SHAPES = [
  new THREE.BoxGeometry(1, 1, 1), new THREE.CylinderGeometry(0.5, 0.5, 1, 7), leafBall(5, 0, [0, 0, 0], [0.52, 0.52, 0.52]),
  new THREE.TorusGeometry(0.46, 0.04, 6, 22), new THREE.ConeGeometry(Math.SQRT1_2, 1, 4, 1, true).rotateY(Math.PI / 4),
].map((g) => (g.index ? g.toNonIndexed() : g).attributes.position.array);
const LEAFY = 2;

const FONT = "'Trebuchet MS', system-ui, sans-serif";
/** Schreibt Zeilen so groß wie möglich in ein Feld. */
function lines(c, text, x, y, w, h, weight = 700, font = FONT) {
  const rows = text.split("|");
  let size = (h / rows.length) * 1.02;
  do c.font = `${weight} ${(size -= 2)}px ${font}`; while (Math.max(...rows.map((r) => c.measureText(r).width)) > w && size > 8);
  c.textAlign = "center";
  c.textBaseline = "middle";
  rows.forEach((row, i) => c.fillText(row, x + w / 2, y + (h * (i + 0.5)) / rows.length + size * 0.06));
}

const SIGNS = {
  clock: (c, w, h, text) => { // Zifferblatt der Kirche, text: Uhrzeit
    const ring = (r, color) => {
      c.fillStyle = color;
      c.beginPath();
      c.arc(w / 2, h / 2, r * w, 0, 7);
      c.fill();
    };
    for (const [r, color] of [[0.495, "#d9b25c"], [0.475, "#3c2a30"], [0.335, "#d9b25c"], [0.32, "#b8392f"], [0.13, "#c9493c"]]) ring(r, color);
    const hand = (turn, from, to, wide, color) => {
      c.save();
      c.translate(w / 2, h / 2);
      c.rotate(turn * 2 * Math.PI);
      c.fillStyle = color;
      c.fillRect((-wide * w) / 2, -to * w, wide * w, (to - from) * w);
      c.restore();
    };
    ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"].forEach((digits, i) => {
      c.save();
      c.translate(w / 2, h / 2);
      c.rotate((i * Math.PI) / 6);
      c.fillStyle = "#f6dc96";
      c.font = `700 ${w * 0.125}px Georgia, serif`;
      c.textAlign = "center";
      c.textBaseline = "middle";
      c.fillText(digits, 0, -0.404 * w, w * 0.17);
      c.restore();
    });
    const [hours, minutes] = text.split(":").map(Number);
    hand((hours + minutes / 60) / 12, -0.07, 0.27, 0.045, "#f6dc96");
    hand(minutes / 60, -0.1, 0.43, 0.03, "#fff0c0");
    ring(0.035, "#f6dc96");
  },
  letters: (c, w, h, text) => { // einzelne Metallbuchstaben ohne Tafel
    c.letterSpacing = "7px";
    c.fillStyle = "#55595f";
    lines(c, text, 4, 0, w - 8, h * 1.12);
    c.letterSpacing = "0px";
  },
  number: (c, w, h, text) => {
    c.fillStyle = "#fffaf0";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#2f5fa8";
    c.fillRect(w * 0.06, h * 0.06, w * 0.88, h * 0.88);
    c.fillStyle = "#fffaf0";
    lines(c, text, w * 0.14, h * 0.14, w * 0.72, h * 0.72);
  },
  shield: (c, w, h, text) => {
    c.fillStyle = "#3d3a44";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#fff6e4";
    c.fillRect(14, 14, w - 28, h - 28);
    grapes(c, w / 2, h * 0.24, h * 0.055);
    c.fillStyle = "#3a5a34";
    lines(c, text, 34, h * 0.42, w - 68, h * 0.46);
  },
  banner: (c, w, h, text) => {
    c.fillStyle = "#2a4f8c";
    c.fillRect(0, 0, w, h);
    for (const [shift, color] of [[0, "#f2d24a"], [h * 0.09, "#8cb84a"]]) {
      c.fillStyle = color;
      c.beginPath();
      c.moveTo(0, h * 0.8 + shift);
      c.bezierCurveTo(w * 0.35, h * 0.5 + shift, w * 0.6, h * 1.08 + shift, w, h * 0.68 + shift);
      c.lineTo(w, h * 0.78 + shift);
      c.bezierCurveTo(w * 0.6, h * 1.18 + shift, w * 0.35, h * 0.6 + shift, 0, h * 0.9 + shift);
      c.fill();
    }
    c.fillStyle = "#fffaf0";
    lines(c, text, w * 0.08, h * 0.08, w * 0.84, h * 0.56);
  },
  play: (c, w, h, text) => {
    c.fillStyle = "#fffaf0";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#4f8a4c";
    c.fillRect(10, 10, w - 20, h - 20);
    c.fillStyle = "#fffaf0";
    lines(c, text, 30, h * 0.12, w - 60, h * 0.76);
  },
  inn: (c, w, h, text) => {
    c.fillStyle = "#8a6248";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#fffaf0";
    c.fillRect(8, 8, w - 16, h - 16);
    grapes(c, w * 0.13, h * 0.36, h * 0.07);
    c.fillStyle = "#7a2f38";
    lines(c, text, w * 0.24, h * 0.08, w * 0.7, h * 0.86, "italic 700", "Georgia, 'Times New Roman', serif");
  },
  // Rund um den Bahnhof, siehe tools/station.py
  station: (c, w, h, text) => plain(c, w, h, text, "#1f4a9c", "#ffffff"),
  board: (c, w, h, text) => plain(c, w, h, text, "#23345c", "#f4f2e6", 0.62),
  way: (c, w, h, text) => plain(c, w, h, text, "#6f4a32", "#fff3dc", 0.7),
  wc: (c, w, h, text) => plain(c, w, h, text, "#2f5fa8", "#ffffff", 0.6),
  parking: (c, w, h, text) => {
    plain(c, w, h, "", "#ffffff", "#ffffff");
    c.fillStyle = "#2458b0";
    c.fillRect(w * 0.05, h * 0.05, w * 0.9, h * 0.9);
    c.fillStyle = "#ffffff";
    lines(c, text, w * 0.1, h * 0.06, w * 0.8, h * 0.88);
  },
  charge: (c, w, h) => { // Zapfsäule mit Stecker
    SIGNS.parking(c, w, h, "");
    c.fillRect(w * 0.27, h * 0.2, w * 0.3, h * 0.54);
    c.fillRect(w * 0.21, h * 0.74, w * 0.42, h * 0.07);
    c.fillStyle = "#2458b0";
    c.beginPath(); // Blitz
    for (const [x, y] of [[0.45, 0.27], [0.33, 0.5], [0.41, 0.5], [0.38, 0.68], [0.51, 0.43], [0.43, 0.43]]) c.lineTo(w * x, h * y);
    c.fill();
    c.strokeStyle = "#ffffff";
    c.lineWidth = w * 0.045;
    c.beginPath();
    c.moveTo(w * 0.57, h * 0.62);
    c.bezierCurveTo(w * 0.72, h * 0.62, w * 0.62, h * 0.82, w * 0.75, h * 0.76);
    c.lineTo(w * 0.75, h * 0.4);
    c.stroke();
    c.fillStyle = "#ffffff";
    c.fillRect(w * 0.69, h * 0.3, w * 0.12, h * 0.14);
  },
  stop: (c, w, h, text) => { // Haltestelle
    disc(c, w, h, "#2f8a4c", 0.5);
    disc(c, w, h, "#f6d23c", 0.44);
    c.fillStyle = "#2f8a4c";
    lines(c, text, w * 0.22, h * 0.2, w * 0.56, h * 0.62);
  },
  ban: (c, w, h) => { // Durchgang verboten: Figur, Ring und Balken
    disc(c, w, h, "#c8342c", 0.5);
    disc(c, w, h, "#fffdf6", 0.4);
    c.strokeStyle = c.fillStyle = "#26242a";
    c.lineWidth = w * 0.07;
    c.lineCap = "round";
    c.beginPath();
    c.arc(w * 0.52, h * 0.27, w * 0.06, 0, 7);
    c.fill();
    c.beginPath();
    for (const [x0, y0, x1, y1] of [[0.51, 0.4, 0.48, 0.57], [0.48, 0.57, 0.39, 0.76], [0.48, 0.57, 0.6, 0.74], [0.51, 0.42, 0.37, 0.53], [0.51, 0.42, 0.64, 0.51]]) {
      c.moveTo(w * x0, h * y0);
      c.lineTo(w * x1, h * y1);
    }
    c.stroke();
    c.strokeStyle = "#c8342c";
    c.lineWidth = w * 0.08;
    c.beginPath();
    c.moveTo(w * 0.2, h * 0.2);
    c.lineTo(w * 0.8, h * 0.8);
    c.stroke();
  },
  warn: (c, w, h) => { // gelbes Dreieck mit Blitz
    for (const [color, s] of [["#26242a", 1], ["#f6cc2c", 0.8]]) {
      c.fillStyle = color;
      c.beginPath();
      for (const [x, y] of [[0, -0.64], [0.56, 0.34], [-0.56, 0.34]]) c.lineTo(w * (0.5 + x * s * 0.88), h * (0.64 + y * s));
      c.fill();
    }
    c.fillStyle = "#26242a";
    c.beginPath();
    for (const [x, y] of [[0.53, 0.3], [0.42, 0.62], [0.5, 0.6], [0.46, 0.84], [0.6, 0.52], [0.52, 0.53]]) c.lineTo(w * x, h * y);
    c.fill();
  },
  // Rund um den Marktplatz, siehe tools/market.py
  oval: (c, w, h, text) => { // rundes dunkles Schild mit Teller
    disc(c, w, h, "#3f434a", 0.49);
    c.strokeStyle = "#f4ecdc";
    c.lineWidth = w * 0.02;
    c.beginPath();
    c.ellipse(w / 2, h * 0.36, w * 0.17, h * 0.11, 0, 0, 7);
    c.ellipse(w / 2, h * 0.36, w * 0.1, h * 0.06, 0, 0, 7);
    c.stroke();
    c.fillStyle = "#f4ecdc";
    lines(c, text, w * 0.14, h * 0.52, w * 0.72, h * 0.2);
  },
  gothic: (c, w, h, text) => { // auf den Putz gemalt
    c.fillStyle = "#7d6a58";
    lines(c, text, w * 0.05, 0, w * 0.9, h * 1.1, "", "'Old English Text MT', 'UnifrakturCook', Georgia, serif");
  },
  crest: (c, w, h) => { // dunkles Wappen mit Trauben
    disc(c, w, h, "#4a4650", 0.49);
    disc(c, w, h, "#f0e6d2", 0.42);
    grapes(c, w / 2, h * 0.42, h * 0.085);
  },
  cafe: (c, w, h, text) => {
    plain(c, w, h, "", "#f6f6f2", "#4f6f86");
    lines(c, text, w * 0.1, h * 0.08, w * 0.8, h * 0.36, "italic 700", "Georgia, 'Times New Roman', serif");
    c.strokeStyle = c.fillStyle = "#4f6f86";
    c.lineWidth = w * 0.025;
    c.beginPath(); // Tasse mit Dampf
    c.arc(w * 0.46, h * 0.64, w * 0.19, 0, Math.PI);
    c.fill();
    c.beginPath();
    c.arc(w * 0.68, h * 0.7, w * 0.07, -1.4, 1.6);
    for (const x of [0.38, 0.54]) {
      c.moveTo(w * x, h * 0.6);
      c.quadraticCurveTo(w * (x + 0.05), h * 0.54, w * x, h * 0.48);
    }
    c.stroke();
  },
  fire: (c, w, h, text) => plain(c, w, h, text, "#f6f3ec", "#c03a30", 0.9),
  info: (c, w, h, text) => plain(c, w, h, text, "#2a62b4", "#ffffff", 0.96),
  plain: (c, w, h, text) => plain(c, w, h, text, "#f8f6ee", "#33363c", 0.72),
  route: (c, w, h, text) => {
    plain(c, w, h, "", "#33302c", "#33302c");
    c.fillStyle = "#f4c430";
    c.fillRect(5, 5, w - 10, h - 10);
    c.fillStyle = "#26242a";
    lines(c, text, w * 0.05, h * 0.18, w * 0.9, h * 0.64);
  },
  partner: (c, w, h, text) => plain(c, w, h, text, "#2f2d30", "#e6bc5a", 0.6),
  slate: (c, w, h, text) => plain(c, w, h, text, "#3c4044", "#f2efe6", 0.86),
  plan: (c, w, h, text) => { // Ortsplan
    plain(c, w, h, "", "#fbf7ea", "#4c6f4a");
    lines(c, text, w * 0.1, h * 0.03, w * 0.8, h * 0.15);
    c.fillStyle = "#cfe0b4";
    c.fillRect(w * 0.07, h * 0.2, w * 0.86, h * 0.73);
    c.strokeStyle = "#ffffff";
    c.lineWidth = w * 0.035;
    c.beginPath();
    for (const [x0, y0, x1, y1] of [[0.07, 0.48, 0.55, 0.6], [0.55, 0.6, 0.93, 0.44], [0.5, 0.2, 0.55, 0.6], [0.55, 0.6, 0.66, 0.93], [0.2, 0.51, 0.16, 0.2]]) {
      c.moveTo(w * x0, h * y0);
      c.lineTo(w * x1, h * y1);
    }
    c.stroke();
    c.fillStyle = "#d8826a";
    for (const [x, y] of [[0.3, 0.42], [0.38, 0.63], [0.6, 0.42], [0.7, 0.62], [0.24, 0.62], [0.44, 0.34], [0.78, 0.36], [0.5, 0.76]]) c.fillRect(w * x, h * y, w * 0.07, h * 0.06);
  },
  home: (c, w, h) => { // verkehrsberuhigter Bereich
    plain(c, w, h, "", "#ffffff", "#ffffff");
    c.fillStyle = "#2458b0";
    c.fillRect(w * 0.04, h * 0.03, w * 0.92, h * 0.94);
    c.fillStyle = "#ffffff";
    c.beginPath(); // Haus
    for (const [x, y] of [[0.56, 0.3], [0.72, 0.16], [0.88, 0.3], [0.88, 0.5], [0.56, 0.5]]) c.lineTo(w * x, h * y);
    c.fill();
    for (const [x, y, s] of [[0.28, 0.24, 1], [0.5, 0.56, 0.7]]) { // zwei Figuren
      c.beginPath();
      c.arc(w * x, h * y, w * 0.07 * s, 0, 7);
      c.fill();
      c.fillRect(w * (x - 0.05 * s), h * (y + 0.06 * s), w * 0.1 * s, h * 0.2 * s);
      c.fillRect(w * (x - 0.13 * s), h * (y + 0.07 * s), w * 0.26 * s, h * 0.035 * s);
      c.fillRect(w * (x - 0.05 * s), h * (y + 0.24 * s), w * 0.04 * s, h * 0.15 * s);
      c.fillRect(w * (x + 0.01 * s), h * (y + 0.24 * s), w * 0.04 * s, h * 0.15 * s);
    }
    c.fillRect(w * 0.14, h * 0.82, w * 0.4, h * 0.05); // Auto
    c.fillRect(w * 0.2, h * 0.77, w * 0.26, h * 0.06);
  },
  yield: (c, w, h) => {
    for (const [color, s] of [["#c8342c", 1], ["#fffdf6", 0.62]]) {
      c.fillStyle = color;
      c.beginPath();
      for (const [x, y] of [[-0.5, -0.32], [0.5, -0.32], [0, 0.62]]) c.lineTo(w * (0.5 + x * s), h * (0.35 + y * s));
      c.fill();
    }
  },
  arrow: (c, w, h) => { // rechts vorbei
    disc(c, w, h, "#ffffff", 0.5);
    disc(c, w, h, "#2458b0", 0.46);
    c.save();
    c.translate(w / 2, h / 2);
    c.rotate(Math.PI / 4);
    c.fillStyle = "#ffffff";
    c.fillRect(-w * 0.28, -h * 0.05, w * 0.34, h * 0.1);
    c.beginPath();
    for (const [x, y] of [[0.04, -0.17], [0.32, 0], [0.04, 0.17]]) c.lineTo(w * x, h * y);
    c.fill();
    c.restore();
  },
  // Rund um die Waldstraße, siehe tools/waldstrasse.py
  limit: (c, w, h, text) => { // Tempolimit
    disc(c, w, h, "#c8342c", 0.5);
    disc(c, w, h, "#fffdf6", 0.38);
    c.fillStyle = "#26242a";
    lines(c, text, w * 0.18, h * 0.27, w * 0.64, h * 0.46);
  },
  bake: (c, w, h, text) => { // Bake vor dem Bahnübergang, text: Zahl der roten Streifen
    plain(c, w, h, "", "#fffdf6", "#fffdf6");
    c.fillStyle = "#c8342c";
    for (let i = 0; i < +text; i++) slant(c, w, h * (0.2 + i * 0.27), h * 0.13, w * 0.5);
  },
  marker: (c, w, h) => { // rot-weiße Bake an der Insel
    plain(c, w, h, "", "#fffdf6", "#fffdf6");
    c.fillStyle = "#c8342c";
    for (let i = -1; i < 5; i++) slant(c, w, h * (i * 0.25), h * 0.125, w * 0.9);
  },
  surgery: (c, w, h, text) => { // weiß mit rotem Rahmen
    plain(c, w, h, "", "#c23a34", "#c23a34");
    c.fillStyle = "#fffdf6";
    c.fillRect(w * 0.035, h * 0.07, w * 0.93, h * 0.86);
    c.fillStyle = "#3a3c42";
    lines(c, text, w * 0.14, h * 0.26, w * 0.72, h * 0.48);
  },
  // An der Oberndorfer Straße, siehe tools/oberndorfer.py
  priority: (c, w, h) => { // Vorfahrtstraße
    for (const [color, s] of [["#fffdf6", 0.5], ["#3a3c42", 0.46], ["#fffdf6", 0.44], ["#f2b832", 0.3]]) {
      c.fillStyle = color;
      c.beginPath();
      for (const [x, y] of [[0, -s], [s, 0], [0, s], [-s, 0]]) c.lineTo(w * (0.5 + x), h * (0.5 + y));
      c.fill();
    }
  },
  pharmacy: (c, w, h, text) => plain(c, w, h, text, "#b8322c", "#fffdf6", 0.56),
  speed: (c, w, h, text) => { // leuchtende Ziffern
    c.fillStyle = "#ffc23c";
    lines(c, text, 0, 0, w, h, 700, "'Courier New', monospace");
  },
};
/** Schräger Streifen über die ganze Breite. */
function slant(c, w, y, thick, rise) {
  c.beginPath();
  for (const [u, v] of [[0, y + rise], [w, y], [w, y + thick], [0, y + thick + rise]]) c.lineTo(u, v);
  c.fill();
}
function plain(c, w, h, text, back, front, fill = 0.8) {
  c.fillStyle = back;
  c.fillRect(0, 0, w, h);
  c.fillStyle = front;
  lines(c, text, w * 0.06, (h * (1 - fill)) / 2, w * 0.88, h * fill);
}
function disc(c, w, h, color, r) {
  c.fillStyle = color;
  c.beginPath();
  c.ellipse(w / 2, h / 2, w * r, h * r, 0, 0, 7);
  c.fill();
}
function grapes(c, x, y, r) {
  c.fillStyle = "#6d9a48";
  c.beginPath();
  c.ellipse(x + r, y - r * 2, r * 2, r * 1.1, -0.5, 0, 7);
  c.fill();
  c.fillStyle = "#6a3f86";
  [3, 2, 1].forEach((count, row) => {
    for (let i = 0; i < count; i++) {
      c.beginPath();
      c.arc(x + (i - (count - 1) / 2) * r * 1.9, y + row * r * 1.65, r, 0, 7);
      c.fill();
    }
  });
}

/** Alle Schilder in einem Bild und einem Netz. Gleiche Schilder teilen sich einen Platz im Bild, kleine bekommen die halbe Breite. */
function addPlates(scene, signs) {
  const W = 512, slots = new Map(), keyOf = ([kind, text, , , , , w, h]) => `${kind}|${text}|${w}|${h}`;
  let total = 0;
  for (const sign of signs) {
    if (slots.has(keyOf(sign))) continue;
    const [kind, text, , , , , w, h] = sign, wide = w < 0.75 ? W / 2 : W, high = Math.round((wide * h) / w);
    slots.set(keyOf(sign), { kind, text, wide, high, top: total });
    total += high + 4;
  }
  const map = paint(W, total, (c) => {
    for (const { kind, text, wide, high, top } of slots.values()) {
      c.save();
      c.translate(0, top);
      c.beginPath();
      c.rect(0, 0, wide, high);
      c.clip();
      SIGNS[kind](c, wide, high, text);
      c.restore();
    }
  });
  const position = [], normal = [], uv = [];
  signs.forEach((sign) => {
    const [, , x, y, z, turn, w, h] = sign, { wide, high, top } = slots.get(keyOf(sign));
    const cos = Math.cos(turn), sin = Math.sin(turn), v1 = 1 - (top + 0.5) / total, v0 = 1 - (top + high - 0.5) / total;
    for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]) {
      position.push(x + (cos * s * w) / 2, y + (t * h) / 2, z - (sin * s * w) / 2);
      normal.push(sin, 0, cos);
      uv.push(s < 0 ? 0.002 : wide / W - 0.002, t < 0 ? v0 : v1);
    }
  });
  const g = new THREE.BufferGeometry();
  for (const [name, list, size] of [["position", position, 3], ["normal", normal, 3], ["uv", uv, 2]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, size));
  const mesh = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map, alphaTest: 0.4, alphaToCoverage: true, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }));
  mesh.receiveShadow = true;
  scene.add(mesh);
}

/** Zeichnet alles aus landmarks.bin und landmarks.json. Liefert die Hindernisse [x, z, Radius]. */
export function addLandmarks(scene, culling, parts, { signs, solids }) {
  const cells = new Map(), m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, "YXZ"), at = new THREE.Vector3(), size = new THREE.Vector3();
  for (let i = 0; i < parts.length; i += FIELDS) {
    const key = `${Math.floor(parts[i + 1] / CELL)},${Math.floor(parts[i + 3] / CELL)}`;
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push(i);
  }
  const material = painted({ vertexColors: true, flatShading: true }, {
    color: /* glsl */ `
      vec3 nrm = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
      vec2 q = abs(nrm.y) > 0.7 ? vWorld.xz : vec2(dot(vWorld.xz, normalize(vec2(-nrm.z, nrm.x))), vWorld.y);
      diffuseColor.rgb *= mix(0.95, 1.04, smoothstep(0.4, 0.6, texture2D(uNoise, q / 3.1).b));`,
  });
  const color = new THREE.Color(), corner = new THREE.Vector3();
  for (const [key, list] of cells) {
    const count = list.reduce((sum, i) => sum + SHAPES[parts[i]].length, 0), position = new Float32Array(count), tint = new Float32Array(count);
    let k = 0;
    for (const i of list) {
      const [shape, x, y, z, turn, roll, w, h, d, hex] = parts.subarray(i, i + FIELDS), body = SHAPES[shape];
      m.compose(at.set(x, y, z), q.setFromEuler(e.set(0, turn, roll)), size.set(w, h, d));
      color.setHex(hex);
      for (let j = 0; j < body.length; j += 3, k += 3) {
        const light = shape === LEAFY ? 0.86 + 0.3 * body[j + 1] : 1; // Laub ist unten dunkler
        corner.set(body[j], body[j + 1], body[j + 2]).applyMatrix4(m).toArray(position, k);
        tint.set([color.r * light, color.g * light, color.b * light], k);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(position, 3));
    g.setAttribute("color", new THREE.BufferAttribute(tint, 3));
    g.computeVertexNormals();
    const [cx, cz] = key.split(",").map((v) => (Number(v) + 0.5) * CELL);
    const mesh = culling.add(new THREE.Mesh(g, material), cx, cz, FAR);
    mesh.castShadow = mesh.receiveShadow = true;
    scene.add(mesh);
  }
  if (signs.length) addPlates(scene, signs);
  return solids;
}
