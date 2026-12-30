import { streetFinder } from "./streets.js";

const BASE = 1.5; // Pixel pro Meter im vorbereiteten Kartenbild
const MINI = 0.9; // Bildschirmpixel pro Meter in der Minikarte

/** Minikarte oben rechts (Norden oben) mit Straßenname, Taste M öffnet die ganze Karte. */
export function createMap({ image, extent: [minX, minZ, maxX, maxZ], footprints, streets }) {
  const panel = document.getElementById("map"), caption = document.getElementById("street");
  const mini = panel.querySelector("canvas"), big = document.getElementById("bigmap");
  const width = maxX - minX, height = maxZ - minZ;
  const streetAt = streetFinder(streets);

  // Kartenbild: aufgehelltes Luftbild mit Gebäuden
  const base = document.createElement("canvas");
  base.width = Math.round(width * BASE);
  base.height = Math.round(height * BASE);
  const b = base.getContext("2d");
  b.drawImage(image, 0, 0, base.width, base.height);
  b.fillStyle = "rgba(255,255,255,.35)";
  b.fillRect(0, 0, base.width, base.height);
  b.beginPath();
  for (const poly of footprints) {
    poly.forEach(([x, z], i) => b[i ? "lineTo" : "moveTo"]((x - minX) * BASE, (z - minZ) * BASE));
    b.closePath();
  }
  b.fillStyle = "#b4654c";
  b.fill();
  b.strokeStyle = "#7a3d2c";
  b.stroke();

  // erst je Straße eine Beschriftung, große Straßen zuerst, dann die Wiederholungen
  const labels = streets.flatMap(({ name, houses, labels }) => labels.map(([x, z, angle], n) => ({ name, x, z, angle, n, size: houses.length })))
    .sort((a, b) => a.n - b.n || b.size - a.size);

  /** Schreibt die Namen; place liefert den Bildpunkt. Am Rand rücken sie ins Bild, was andere verdecken würde, entfällt. */
  function drawLabels(c, font, place) {
    c.font = `600 ${font}px system-ui, sans-serif`;
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.lineJoin = "round";
    const taken = [];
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
      c.strokeStyle = "rgba(255,255,255,.9)";
      c.lineWidth = font / 3.5;
      c.strokeText(name, 0, 0);
      c.fillStyle = "#1c2733";
      c.fillText(name, 0, 0);
      c.restore();
    }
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
    c.fillStyle = "#1f5fd0";
    c.fill();
    c.lineWidth = size / 5;
    c.strokeStyle = "#fff";
    c.stroke();
    c.restore();
  }

  let open = false, still, scale; // still: ganze Karte ohne Standort
  let last = [], drawn = 0;
  function layout() {
    const ratio = Math.min(devicePixelRatio, 2);
    const side = Math.round(Math.min(210, innerWidth * 0.36));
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
      drawLabels(c, Math.max(11, Math.min(15, 22 * fit)) * ratio, (x, z) => [(x - minX) * scale, (z - minZ) * scale]);
    }
    last = [];
  }
  addEventListener("resize", layout);
  addEventListener("keydown", (e) => {
    if (e.code !== "KeyM" || e.repeat) return;
    open = !open;
    big.hidden = !open;
    panel.hidden = open;
    layout();
  });
  layout();
  panel.hidden = false;

  /** Aufruf je Bild; gezeichnet wird höchstens 20-mal pro Sekunde und nur, wenn sich etwas bewegt hat. */
  return function update(x, z, yaw) {
    if (Math.abs(x - last[0]) < 0.05 && Math.abs(z - last[1]) < 0.05 && Math.abs(yaw - last[2]) < 0.005) return;
    if (last.length && performance.now() - drawn < 50) return;
    last = [x, z, yaw];
    drawn = performance.now();
    if (open) {
      const c = big.getContext("2d");
      c.drawImage(still, 0, 0);
      drawPlayer(c, (x - minX) * scale, (z - minZ) * scale, yaw, 11 * Math.min(devicePixelRatio, 2));
      return;
    }
    const c = mini.getContext("2d"), size = mini.width, ratio = Math.min(devicePixelRatio, 2), s = MINI * ratio;
    c.fillStyle = "#cdd3c8";
    c.fillRect(0, 0, size, size);
    c.drawImage(base, size / 2 + (minX - x) * s, size / 2 + (minZ - z) * s, width * s, height * s);
    drawLabels(c, 11 * ratio, (lx, lz) => [size / 2 + (lx - x) * s, size / 2 + (lz - z) * s]);
    drawPlayer(c, size / 2, size / 2, yaw, 9 * ratio);
    caption.textContent = streetAt(x, z) || "außerhalb der Straßen";
  };
}
