import { streetFinder } from "./streets.js";

const BASE = 1.5; // Pixel pro Meter im vorbereiteten Kartenbild
const MINI = 0.9; // Bildschirmpixel pro Meter in der Minikarte
const THERE = 14; // so nah am Ziel ist man da

/** Zeichen der besonderen Orte, gezeichnet in einen Kreis mit Radius 1. */
const ICONS = {
  cup: { ground: "#3f8f86", draw(c) {
    c.fillStyle = "#db4438";
    c.beginPath();
    for (const [x, y] of [[-0.46, -0.4], [0.46, -0.4], [0.3, 0.58], [-0.3, 0.58]]) c.lineTo(x, y);
    c.fill();
    c.fillStyle = "#fffaf0";
    c.fillRect(-0.54, -0.56, 1.08, 0.24);
  } },
  paw: { ground: "#5f7fa3", draw(c) {
    c.fillStyle = "#fffaf0";
    for (const [x, y, w, h, turn] of [[0, 0.28, 0.4, 0.31, 0], [-0.52, -0.06, 0.14, 0.2, -0.5], [-0.2, -0.42, 0.15, 0.22, -0.15], [0.2, -0.42, 0.15, 0.22, 0.15], [0.52, -0.06, 0.14, 0.2, 0.5]]) {
      c.beginPath();
      c.ellipse(x, y, w, h, turn, 0, 6.3);
      c.fill();
    }
  } },
  pumpkin: { ground: "#5a3f86", draw(c) { // Kürbis mit Gesicht
    c.fillStyle = "#6f9f4c";
    c.fillRect(-0.09, -0.74, 0.18, 0.3);
    c.fillStyle = "#f0842a";
    for (const x of [-0.34, 0.34, 0]) {
      c.beginPath();
      c.ellipse(x, 0.08, 0.36, 0.54, 0, 0, 6.3);
      c.fill();
    }
    c.fillStyle = "#3a2433";
    for (const points of [[[-0.36, 0.02], [-0.22, -0.24], [-0.08, 0.02]], [[0.36, 0.02], [0.22, -0.24], [0.08, 0.02]], [[-0.42, 0.18], [-0.2, 0.28], [-0.1, 0.18], [0.1, 0.28], [0.2, 0.18], [0.42, 0.18], [0.2, 0.46], [-0.2, 0.46]]]) {
      c.beginPath();
      for (const [x, y] of points) c.lineTo(x, y);
      c.fill();
    }
  } },
  swing: { ground: "#4f8a4c", draw(c) { // Schaukel im Gestell
    c.strokeStyle = "#fffaf0";
    c.lineWidth = 0.13;
    c.beginPath();
    for (const [x, y] of [[-0.62, 0.55], [-0.4, -0.5], [0.4, -0.5], [0.62, 0.55]]) c.lineTo(x, y);
    c.stroke();
    c.lineWidth = 0.07;
    c.beginPath();
    for (const [a, b] of [[-0.16, 0.06], [0.12, 0.34]]) {
      c.moveTo(a, -0.5);
      c.lineTo(b, 0.28);
    }
    c.stroke();
    c.fillStyle = "#ffd23e";
    c.fillRect(-0.02, 0.24, 0.46, 0.13);
  } },
  fork: { ground: "#8a4a72", draw(c) { // Gabelstapler von der Seite
    c.fillStyle = "#ffd23e";
    c.fillRect(-0.62, -0.08, 0.68, 0.4);
    c.strokeStyle = "#fffaf0";
    c.lineWidth = 0.11;
    c.beginPath();
    for (const [x, y] of [[-0.5, -0.08], [-0.42, -0.56], [0, -0.56], [0.04, -0.08]]) c.lineTo(x, y);
    c.stroke();
    c.fillStyle = "#fffaf0";
    c.fillRect(0.14, -0.62, 0.11, 0.98);
    c.fillRect(0.14, 0.28, 0.56, 0.1);
    for (const x of [-0.42, -0.04]) {
      c.beginPath();
      c.arc(x, 0.36, 0.17, 0, 6.3);
      c.fill();
    }
  } },
  ball: { ground: "#4f9a48", draw(c) {
    const pentagon = (x, y, r, turn) => {
      c.beginPath();
      for (let i = 0; i < 5; i++) c.lineTo(x + Math.sin(turn + i * 1.2566) * r, y - Math.cos(turn + i * 1.2566) * r);
      c.fill();
    };
    c.fillStyle = "#fffaf0";
    c.beginPath();
    c.arc(0, 0, 0.66, 0, 6.3);
    c.fill();
    c.clip();
    c.fillStyle = "#35303c";
    pentagon(0, 0, 0.27, 0);
    for (let i = 0; i < 5; i++) pentagon(Math.sin(i * 1.2566) * 0.68, -Math.cos(i * 1.2566) * 0.68, 0.24, i * 1.2566 + Math.PI);
  } },
};

/**
 * Minikarte oben rechts (Norden oben) mit Straßenname, Taste M oder Antippen öffnet die ganze Karte.
 * places sind besondere Orte {name, icon, x, z}. Liegen sie außerhalb der Minikarte, zeigt ihr Zeichen am Rand die Richtung.
 * Liefert update(x, z, Blickrichtung) für jedes Bild und aim(Ort): Der ist dann größer und die Entfernung steht dabei, bis man dort ist.
 */
export function createMap({ image, extent: [minX, minZ, maxX, maxZ], streets, places }) {
  const panel = document.getElementById("map"), caption = document.getElementById("street"), distance = document.getElementById("goal");
  const mini = panel.querySelector("canvas"), big = document.getElementById("bigmap");
  const width = maxX - minX, height = maxZ - minZ;
  const streetAt = streetFinder(streets);

  // Kartenbild aus tools/ground.py, auf eine handliche Größe gebracht
  const base = document.createElement("canvas");
  base.width = Math.round(width * BASE);
  base.height = Math.round(height * BASE);
  base.getContext("2d").drawImage(image, 0, 0, base.width, base.height);

  // erst je Straße eine Beschriftung, große Straßen zuerst, dann die Wiederholungen
  const labels = streets.flatMap(({ name, houses, labels }) => labels.map(([x, z, angle], n) => ({ name, x, z, angle, n, size: houses.length })))
    .sort((a, b) => a.n - b.n || b.size - a.size);

  /**
   * Schreibt die Namen; place liefert den Bildpunkt. Am Rand rücken sie ins Bild, was andere verdecken würde, entfällt.
   * taken sind Punkte, die frei bleiben sollen.
   */
  function drawLabels(c, font, place, taken) {
    c.font = `600 ${font}px 'Trebuchet MS', system-ui, sans-serif`;
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.lineJoin = "round";
    for (const { name, x, z, angle } of labels) {
      let [px, py] = place(x, z);
      if (px < 0 || py < 0 || px > c.canvas.width || py > c.canvas.height) continue;
      const half = c.measureText(name).width / 2;
      const w = Math.abs(Math.cos(angle)) * half + font * 0.7, h = Math.abs(Math.sin(angle)) * half + font * 0.7;
      px = Math.max(w, Math.min(c.canvas.width - w, px));
      py = Math.max(h, Math.min(c.canvas.height - h, py));
      const dots = []; // Punkte entlang der Schrift, damit schräge Namen dicht nebeneinander passen
      for (let t = -half; t <= half; t += font / 2) dots.push([px + Math.cos(angle) * t, py + Math.sin(angle) * t]);
      if (dots.some(([ax, ay]) => taken.some(([bx, by]) => Math.hypot(ax - bx, ay - by) < font * 1.3))) continue;
      taken.push(...dots);
      c.save();
      c.translate(px, py);
      c.rotate(angle);
      c.strokeStyle = "rgba(255,250,238,.95)";
      c.lineWidth = font / 3.5;
      c.strokeText(name, 0, 0);
      c.fillStyle = "#4a3a34";
      c.fillText(name, 0, 0);
      c.restore();
    }
  }

  let goal = null; // Ort, zu dem man gerade unterwegs ist
  function drawPlace(c, place, px, py, radius) {
    const { ground, draw } = ICONS[place.icon];
    c.save();
    c.translate(px, py);
    c.scale(radius, radius);
    if (place === goal) {
      c.scale(1.3, 1.3);
      c.beginPath();
      c.arc(0, 0, 1.3, 0, 6.3);
      c.fillStyle = "#e2553f";
      c.fill();
    }
    c.beginPath();
    c.arc(0, 0, 1, 0, 6.3);
    c.fillStyle = ground;
    c.fill();
    c.lineWidth = 0.24;
    c.strokeStyle = "#fff6e4";
    c.stroke();
    draw(c);
    c.restore();
  }

  function drawPlayer(c, px, py, yaw, size) {
    c.save();
    c.translate(px, py);
    c.rotate(-yaw);
    c.beginPath();
    c.moveTo(0, -size);
    c.lineTo(size * 0.7, size * 0.8);
    c.lineTo(0, size * 0.4);
    c.lineTo(-size * 0.7, size * 0.8);
    c.closePath();
    c.fillStyle = "#e2553f";
    c.fill();
    c.lineWidth = size / 5;
    c.strokeStyle = "#fffaf0";
    c.stroke();
    c.restore();
  }

  let open = false, still, scale; // still: ganze Karte ohne Standort
  let last = [], drawn = 0;
  function layout() {
    const ratio = Math.min(devicePixelRatio, 2);
    const side = Math.round(Math.min(210, innerWidth * 0.36, innerHeight * 0.36));
    mini.style.width = mini.style.height = `${side}px`;
    mini.width = mini.height = Math.round(side * ratio);
    if (open) {
      const fit = Math.min((innerWidth - 32) / width, (innerHeight - 64) / height); // unten bleibt die Quellenangabe frei
      big.style.width = `${width * fit}px`;
      big.style.height = `${height * fit}px`;
      big.width = Math.round(width * fit * ratio);
      big.height = Math.round(height * fit * ratio);
      scale = fit * ratio;
      still = document.createElement("canvas");
      still.width = big.width;
      still.height = big.height;
      const c = still.getContext("2d");
      c.imageSmoothingQuality = "high";
      c.drawImage(base, 0, 0, still.width, still.height);
      const font = Math.max(11, Math.min(15, 22 * fit)) * ratio, at = (x, z) => [(x - minX) * scale, (z - minZ) * scale], radius = font * 0.95;
      const marks = places.map((p) => [p, ...at(p.x, p.z)]), taken = [];
      c.font = `700 ${font}px 'Trebuchet MS', system-ui, sans-serif`;
      for (const [p, px, py] of marks) for (let t = -1; t <= 1; t += 0.25) taken.push([px + (t * c.measureText(p.name).width) / 2, py + radius + font * 0.75], [px, py + t * radius]);
      drawLabels(c, font, at, taken);
      for (const [p, px, py] of marks) {
        drawPlace(c, p, px, py, radius);
        c.font = `700 ${font}px 'Trebuchet MS', system-ui, sans-serif`;
        c.lineWidth = font / 3;
        c.strokeStyle = "#fff6e4";
        c.strokeText(p.name, px, py + radius + font * 0.75);
        c.fillStyle = "#b03a2c";
        c.fillText(p.name, px, py + radius + font * 0.75);
      }
    }
    last = [];
  }
  addEventListener("resize", layout);
  function toggle() {
    open = !open;
    big.hidden = !open;
    panel.hidden = open;
    layout();
  }
  addEventListener("keydown", (e) => {
    if (e.code === "KeyM" && !e.repeat) toggle();
  });
  panel.onclick = big.onclick = toggle;
  layout();
  panel.hidden = false;

  function aim(place) {
    goal = place;
    distance.hidden = !goal;
    last = [];
    if (open) layout();
  }
  /** Aufruf je Bild; gezeichnet wird höchstens 20-mal pro Sekunde und nur, wenn sich etwas bewegt hat. */
  function update(x, z, yaw) {
    if (Math.abs(x - last[0]) < 0.05 && Math.abs(z - last[1]) < 0.05 && Math.abs(yaw - last[2]) < 0.005) return;
    if (last.length && performance.now() - drawn < 50) return;
    last = [x, z, yaw];
    drawn = performance.now();
    if (goal) {
      const far = Math.hypot(goal.x - x, goal.z - z);
      if (far < THERE) aim(null);
      else distance.textContent = `${goal.name}: ${Math.round(far / 10) * 10} m`;
    }
    if (open) {
      const c = big.getContext("2d");
      c.drawImage(still, 0, 0);
      drawPlayer(c, (x - minX) * scale, (z - minZ) * scale, yaw, 11 * Math.min(devicePixelRatio, 2));
      return;
    }
    const c = mini.getContext("2d"), size = mini.width, ratio = Math.min(devicePixelRatio, 2), s = MINI * ratio;
    c.fillStyle = "#b9cc92";
    c.fillRect(0, 0, size, size);
    c.drawImage(base, size / 2 + (minX - x) * s, size / 2 + (minZ - z) * s, width * s, height * s);
    const radius = 9 * ratio, room = size / 2 - radius * 1.4;
    const marks = places.map((p) => {
      const dx = (p.x - x) * s, dz = (p.z - z) * s, k = Math.min(1, room / Math.max(Math.abs(dx), Math.abs(dz), 1));
      return [p, size / 2 + dx * k, size / 2 + dz * k];
    });
    drawLabels(c, 11 * ratio, (lx, lz) => [size / 2 + (lx - x) * s, size / 2 + (lz - z) * s], marks.map(([, px, py]) => [px, py]));
    for (const [p, px, py] of marks) if (p !== goal) drawPlace(c, p, px, py, radius);
    for (const [p, px, py] of marks) if (p === goal) drawPlace(c, p, px, py, radius); // das Ziel liegt obenauf
    drawPlayer(c, size / 2, size / 2, yaw, 9 * ratio);
    caption.textContent = streetAt(x, z) || "außerhalb der Straßen";
  }
  return { update, aim };
}
