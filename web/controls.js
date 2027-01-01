// Steuerung: Maus und Tastatur oder zwei Daumen auf dem Touchscreen.
import { PointerLockControls } from "three/addons/controls/PointerLockControls.js";

const WALK = 3.2, RUN = 9; // Meter pro Sekunde
const STICK = 56; // Radius des Daumensticks in Bildpunkten
const TURN = 0.0048; // Drehung je Bildpunkt beim Wischen
const CALM = 0.4; // so viel langsamer dreht sich der Blick beim Zielen
const SWIPE = 26; // ab so vielen Bildpunkten zählt eine Bewegung als Wischer
const MOVES = { KeyA: "left", ArrowLeft: "left", KeyD: "right", ArrowRight: "right", KeyW: "up", ArrowUp: "up", Space: "up", KeyS: "down", ArrowDown: "down" };

const DESKTOP_HELP = `<p>Klicken zum Loslaufen</p>
  <p class="keys"><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> laufen <kbd>Shift</kbd> rennen<br><kbd>Maus</kbd> umsehen <kbd>M</kbd> Karte <kbd>E</kbd> einsteigen, ansprechen <kbd>Esc</kbd> Pause</p>`;
const TOUCH_HELP = `<p>Tippen zum Loslaufen</p>
  <p class="keys"><kbd>Links ziehen</kbd> laufen, weiter: rennen<br><kbd>Rechts wischen</kbd> umsehen<br><kbd>Karte antippen</kbd> ganze Karte<br>An Autos kannst du einsteigen, Leute ansprechen.</p>`;

/**
 * Verbindet Startbild und Eingaben mit der Kamera. Liefert active() (nicht in Pause), walk() {forward, side, speed} in
 * Metern pro Sekunde, drive() {gas, steer} von -1 bis 1, pressed() (E oder Knopf seit dem letzten Aufruf),
 * offer(Text) für den Hinweis unten im Bild, aim(an, Tempo) für ruhiges Zielen ohne Laufen, held() (Maustaste, E, Leertaste
 * oder Knopf ist gedrückt, mit held(false) ohne Leertaste) und in Minispielen moves(): Tastendrücke und Wischer seit dem letzten Aufruf als left, right, up, down.
 */
export function createControls(camera, canvas, overlay) {
  const layer = document.getElementById("touch"), stick = document.getElementById("stick"), knob = document.getElementById("knob");
  const mouse = new PointerLockControls(camera, canvas), keys = new Set();
  const push = { x: 0, y: 0 }; // Auslenkung des Sticks, 1 = Rand
  let walkId = null, lookId = null, centerX = 0, centerY = 0, lastX = 0, lastY = 0;
  const button = document.getElementById("action");
  let touching = false, pointer = "mouse", asked = false, offered = "", aiming = false, holding = false;
  let moves = [], swipe = null, pace = 1; // swipe: Ausgangspunkt und letzte Richtung, pace: wie schnell sich der Blick dreht
  const active = () => touching || mouse.isLocked;

  overlay.innerHTML = `<div class="card"><h1>IpsheimerSchabernack</h1>${matchMedia("(pointer: coarse)").matches ? TOUCH_HELP : DESKTOP_HELP}</div>`;

  function release() {
    keys.clear();
    walkId = lookId = null;
    holding = false;
    moves = [];
    push.x = push.y = 0;
    stick.className = stick.style.left = stick.style.top = knob.style.translate = "";
  }
  function setTouching(on) {
    release();
    touching = on;
    layer.hidden = !on;
    button.classList.toggle("thumb", on);
    overlay.style.display = on ? "none" : "grid";
  }

  // Geräte mit Maus und Touchscreen: Es zählt, womit gestartet wird
  addEventListener("pointerdown", (e) => (pointer = e.pointerType), true);
  overlay.onclick = () => {
    if (pointer === "mouse" && canvas.requestPointerLock) return mouse.lock();
    setTouching(true);
    document.documentElement.requestFullscreen?.({ navigationUI: "hide" })?.catch(() => {}); // auf dem iPhone nicht möglich
  };
  mouse.addEventListener("lock", () => (overlay.style.display = "none"));
  mouse.addEventListener("unlock", () => {
    release();
    overlay.style.display = "grid";
  });
  document.getElementById("pause").onclick = () => setTouching(false);
  document.addEventListener("fullscreenchange", () => {
    if (touching && !document.fullscreenElement) setTouching(false); // Zurück-Geste
  });

  button.onclick = () => (asked = true);
  // Gedrückt halten: Maustaste oder Knopf
  button.addEventListener("pointerdown", () => (holding = true));
  addEventListener("mousedown", (e) => {
    if (mouse.isLocked && e.button === 0) holding = true;
  });
  for (const type of ["mouseup", "pointerup", "pointercancel"]) addEventListener(type, (e) => {
    if (e.pointerId === undefined || e.pointerId !== lookId) holding = false;
  });
  addEventListener("keydown", (e) => {
    keys.add(e.code);
    if (e.code === "KeyE" && !e.repeat) asked = true;
    if (aiming && MOVES[e.code] && !e.repeat) moves.push(MOVES[e.code]);
  });
  addEventListener("keyup", (e) => keys.delete(e.code));
  addEventListener("blur", release);
  document.addEventListener("visibilitychange", release);

  // Linke Hälfte: Der Stick erscheint unter dem Daumen. Rechte Hälfte: umsehen.
  layer.addEventListener("pointerdown", (e) => {
    if (e.target.id === "pause") return;
    if (!aiming && e.clientX < innerWidth / 2 && walkId === null) {
      walkId = e.pointerId;
      centerX = e.clientX;
      centerY = e.clientY;
      stick.style.left = `${centerX}px`;
      stick.style.top = `${centerY}px`;
      stick.className = "held";
    } else if (lookId === null) {
      lookId = e.pointerId;
      lastX = e.clientX;
      lastY = e.clientY;
      swipe = { x: lastX, y: lastY, way: "" };
    }
  });
  layer.addEventListener("pointermove", (e) => {
    if (e.pointerId === walkId) {
      push.x = (e.clientX - centerX) / STICK;
      push.y = (e.clientY - centerY) / STICK;
      const far = Math.hypot(push.x, push.y), shown = STICK / Math.max(1, far);
      knob.style.translate = `${push.x * shown}px ${push.y * shown}px`;
      stick.className = far > 1.25 ? "held running" : "held";
    } else if (e.pointerId === lookId) {
      const turn = TURN * pace;
      camera.rotation.y -= (e.clientX - lastX) * turn;
      camera.rotation.x = Math.max(-1.5, Math.min(1.5, camera.rotation.x - (e.clientY - lastY) * turn));
      lastX = e.clientX;
      lastY = e.clientY;
      const dx = lastX - swipe.x, dy = lastY - swipe.y;
      if (!aiming || Math.max(Math.abs(dx), Math.abs(dy)) < SWIPE) return;
      const way = Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? "left" : "right") : dy < 0 ? "up" : "down";
      if (way !== swipe.way) moves.push(way); // langes Wischen zählt einmal, eine neue Richtung sofort
      swipe = { x: lastX, y: lastY, way };
    }
  });
  const lift = (e) => {
    if (e.pointerId === lookId) lookId = null;
    if (e.pointerId !== walkId) return;
    walkId = null;
    push.x = push.y = 0;
    stick.className = stick.style.left = stick.style.top = knob.style.translate = "";
  };
  layer.addEventListener("pointerup", lift);
  layer.addEventListener("pointercancel", lift);
  layer.addEventListener("contextmenu", (e) => e.preventDefault()); // langes Drücken

  const axis = (plus, minus) => keys.has(plus) - keys.has(minus);
  function walk() {
    const still = { forward: 0, side: 0, speed: 0 };
    if (!active()) return still;
    const far = Math.hypot(push.x, push.y);
    if (far > 0.15) {
      // bis zum Rand gehen, darüber hinaus immer schneller bis zum Rennen
      const speed = WALK * Math.min(1, far / 0.8) + (RUN - WALK) * Math.max(0, Math.min(1, (far - 1.1) / 0.5));
      return { forward: -push.y / far, side: push.x / far, speed };
    }
    const forward = axis("KeyW", "KeyS"), side = axis("KeyD", "KeyA"), length = Math.hypot(forward, side);
    return length ? { forward: forward / length, side: side / length, speed: keys.has("ShiftLeft") ? RUN : WALK } : still;
  }
  function drive() {
    // Totbereich in der Mitte, damit man mit dem Daumen auch geradeaus fahren kann
    const ease = (v) => Math.sign(v) * Math.min(1, Math.max(0, Math.abs(v) - 0.18) / 0.72);
    return walkId === null ? { gas: axis("KeyW", "KeyS"), steer: axis("KeyD", "KeyA") } : { gas: ease(-push.y), steer: ease(push.x) };
  }
  function pressed() {
    const was = asked && active();
    asked = false;
    return was;
  }
  function offer(text) {
    const next = active() && text ? text : "";
    if (next === offered) return;
    offered = next;
    button.hidden = !next;
    button.innerHTML = touching ? next : `<kbd>E</kbd> ${next}`;
  }
  function aim(on, calm = CALM) {
    release();
    aiming = on;
    mouse.pointerSpeed = pace = on ? calm : 1;
    layer.classList.toggle("aiming", on);
  }
  function takeMoves() {
    const list = moves;
    moves = [];
    return list;
  }
  const held = (space = true) => active() && (holding || keys.has("KeyE") || (space && keys.has("Space")));
  return { active, walk, drive, pressed, offer, aim, held, moves: takeMoves, get touching() { return touching; } };
}
