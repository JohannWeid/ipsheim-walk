// Autos: an jedes geparkte kann man herantreten, einsteigen, ganz einfach fahren und es woanders stehen lassen.
import * as THREE from "three";
import { carParts } from "./props.js";

const TOP = 17, REVERSE = 5; // Meter pro Sekunde
const AXLES = 2.4, TRACK = 1.5, WHEEL = 0.31; // Radstand, Spurweite, Radradius
const BODY = [-1.15, 0, 1.15], HALF = 0.88; // Umriss: drei Kreise entlang der Wagenachse
const FAR = 6.2; // Abstand der Kamera

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

/** Weicher dunkler Fleck unter dem fahrenden Wagen, denn die Schattenkarte wird unterwegs nur selten neu gerechnet. */
function makeShadow() {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 128;
  const c = canvas.getContext("2d");
  c.fillRect(0, 0, 64, 128);
  c.fillStyle = c.shadowColor = "#fff";
  c.shadowBlur = 14;
  c.fillRect(11, 12, 42, 104);
  const material = new THREE.MeshBasicMaterial({
    color: 0x2c2646, alphaMap: new THREE.CanvasTexture(canvas), transparent: true, opacity: 0.5, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 5).rotateX(-Math.PI / 2).translate(0, 0.05, 0), material);
  mesh.frustumCulled = false;
  return mesh;
}

/**
 * swarm und list kommen aus addProps. gap(x, z) ist der freie Abstand zu allen Hindernissen, wallGap nur zu Häusern,
 * heightAt die Bodenhöhe, changed() wird gerufen, wenn ein geparktes Auto verschwindet oder dazukommt.
 */
export function addCars(scene, { swarm, list }, { camera, gap, wallGap, heightAt, changed }) {
  const parts = carParts(), shadow = makeShadow();
  const body = new THREE.InstancedMesh(parts.body, swarm?.material, 1), wheels = new THREE.InstancedMesh(parts.wheel, swarm?.material, 4);
  const white = new THREE.Color(1, 1, 1);
  for (let i = 0; i < 4; i++) wheels.setColorAt(i, white);
  body.setColorAt(0, white);
  body.frustumCulled = wheels.frustumCulled = false;
  body.visible = wheels.visible = shadow.visible = false;
  if (swarm) scene.add(body, wheels, shadow);

  const base = new THREE.Matrix4(), part = new THREE.Matrix4(), euler = new THREE.Euler(0, 0, 0, "YXZ");
  let car = null, speed = 0, steering = 0, spin = 0, pitch = 0, roll = 0, lean = 0;
  let distance = FAR, idle = 0, glide = 0, seenYaw = 0, seenPitch = 0;
  const from = new THREE.Vector3(), target = new THREE.Vector3();

  /** Freier Abstand rund um einen Wagen an dieser Stelle, negativ bei Berührung. */
  const room = (x, z, yaw) => Math.min(...BODY.map((d) => gap(x + Math.sin(yaw) * d, z + Math.cos(yaw) * d))) - HALF;

  function settle(k) {
    const sin = Math.sin(car.yaw), cos = Math.cos(car.yaw), a = AXLES / 2, b = TRACK / 2;
    const at = (ahead, left) => heightAt(car.x + sin * ahead + cos * left, car.z + cos * ahead - sin * left);
    const fl = at(a, b), fr = at(a, -b), rl = at(-a, b), rr = at(-a, -b);
    car.y += ((fl + fr + rl + rr) / 4 - car.y) * k;
    pitch += (Math.atan2((rl + rr - fl - fr) / 2, AXLES) - pitch) * k;
    roll += (Math.atan2((fl + rl - fr - rr) / 2, TRACK) - roll) * k;
    base.makeRotationFromEuler(euler.set(pitch, car.yaw, roll)).setPosition(car.x, car.y, car.z);
  }

  function draw() {
    body.setMatrixAt(0, part.makeRotationZ(lean).premultiply(base));
    [[1, 1], [-1, 1], [1, -1], [-1, -1]].forEach(([left, front], i) => {
      part.makeRotationFromEuler(euler.set(spin, front > 0 ? -steering : 0, 0)).setPosition((left * TRACK) / 2, WHEEL, (front * AXLES) / 2);
      wheels.setMatrixAt(i, part.premultiply(base));
    });
    body.instanceMatrix.needsUpdate = wheels.instanceMatrix.needsUpdate = true;
    shadow.matrixWorld.copy(base);
  }

  /** Bewegt den Wagen und gibt zurück, um wie viel er sich gedreht hat. */
  function move(dt, gas, steer) {
    if (gas * speed < 0) {
      const braked = speed + Math.sign(gas) * 14 * dt;
      speed = braked * speed < 0 ? 0 : braked;
    } else if (gas) {
      const limit = (gas > 0 ? TOP : REVERSE) * Math.abs(gas);
      speed += Math.sign(gas) * 7 * Math.max(-0.4, 1 - Math.abs(speed) / limit) * dt;
    } else speed -= Math.sign(speed) * Math.min(Math.abs(speed), 3 * dt);

    // je schneller, desto weniger Lenkeinschlag, sonst würde der Wagen schleudern
    const most = Math.min(0.6, Math.atan((AXLES * 8) / (speed * speed + 0.1)));
    steering += (steer * most - steering) * (1 - Math.exp(-dt * 8));
    lean += (-Math.tan(steering) * speed * speed * 0.0035 - lean) * (1 - Math.exp(-dt * 6));
    if (Math.abs(speed) < 0.02) return 0;

    // Die Hinterachse rollt geradeaus, die Vorderachse schwenkt
    const turn = (-speed * Math.tan(steering) * dt) / AXLES, now = room(car.x, car.z, car.yaw), a = AXLES / 2;
    const rearX = car.x - Math.sin(car.yaw) * a + Math.sin(car.yaw) * speed * dt, rearZ = car.z - Math.cos(car.yaw) * a + Math.cos(car.yaw) * speed * dt;
    for (const nudge of [0, 0.03, -0.03, 0.07, -0.07]) { // streift er etwas, dreht er sich daran entlang
      const yaw = car.yaw + turn + nudge, x = rearX + Math.sin(yaw) * a, z = rearZ + Math.cos(yaw) * a, free = room(x, z, yaw);
      if (free < 0 && free <= now) continue;
      Object.assign(car, { x, z, yaw });
      spin += (speed * dt) / WHEEL;
      if (nudge) speed *= 0.96;
      return turn + nudge;
    }
    speed = Math.abs(speed) > 3 ? -speed * 0.25 : 0; // Aufprall
    return 0;
  }

  /** Kamera hinter dem Wagen. Umsehen geht weiter, nach kurzer Zeit schwenkt sie beim Fahren zurück. */
  function follow(dt, turned) {
    let { x: tilt, y: yaw } = camera.rotation;
    idle = Math.abs(wrap(yaw - seenYaw)) + Math.abs(tilt - seenPitch) > 1e-3 ? 1.5 : idle - dt;
    yaw += turned;
    if (idle <= 0 && (Math.abs(speed) > 1 || glide > 0)) {
      const k = 1 - Math.exp(-dt * 3.5);
      yaw += wrap(car.yaw + Math.PI - yaw) * k;
      tilt += (-0.2 - tilt) * k;
    }
    tilt = Math.max(-1.2, Math.min(0.25, tilt));
    seenYaw = yaw;
    seenPitch = tilt;
    camera.rotation.set(tilt, yaw, 0);

    // vor Hauswänden rückt die Kamera näher heran
    const backX = Math.sin(yaw) * Math.cos(tilt), backZ = Math.cos(yaw) * Math.cos(tilt);
    let free = 0.3; // dann schaut sie von oben über das Dach
    while (free < FAR && wallGap(car.x + backX * (free + 0.3), car.z + backZ * (free + 0.3)) > 0.35) free += 0.3;
    free = Math.min(free, FAR);
    distance = free < distance ? free : distance + (free - distance) * (1 - Math.exp(-dt * 3));
    target.set(car.x + backX * distance, car.y + 1.4 - Math.sin(tilt) * distance + (FAR - distance) * 0.4, car.z + backZ * distance);
    target.y = Math.max(target.y, heightAt(target.x, target.z) + 0.4);
    glide = Math.max(0, glide - dt / 0.6);
    camera.position.lerpVectors(target, from, glide * glide * (3 - 2 * glide));
  }

  return {
    get driving() { return car; },
    get slow() { return Math.abs(speed) < 2.5; },

    /** Freier Abstand zum nächsten geparkten Auto. */
    gap(x, z) {
      let best = Infinity;
      for (const c of list) {
        if (c === car || Math.abs(c.x - x) > 5 || Math.abs(c.z - z) > 5) continue;
        for (const d of BODY) best = Math.min(best, Math.hypot(x - c.x - Math.sin(c.yaw) * d, z - c.z - Math.cos(c.yaw) * d) - HALF);
      }
      return best;
    },

    /** Geparktes Auto in Griffweite. */
    near(x, z) {
      let found = null, best = 1.5;
      for (const c of list) for (const d of BODY) {
        const away = Math.hypot(x - c.x - Math.sin(c.yaw) * d, z - c.z - Math.cos(c.yaw) * d) - HALF;
        if (away < best) [found, best] = [c, away];
      }
      return found;
    },

    enter(next) {
      car = next;
      speed = steering = spin = pitch = roll = lean = idle = 0;
      distance = FAR;
      glide = 1;
      from.copy(camera.position);
      seenYaw = camera.rotation.y;
      seenPitch = camera.rotation.x;
      swarm.remove(car.id);
      body.setColorAt(0, car.color);
      body.instanceColor.needsUpdate = true;
      body.visible = wheels.visible = shadow.visible = true;
      settle(1);
      draw();
      changed();
    },

    drive(dt, { gas, steer }) {
      const turned = move(dt, gas, steer);
      settle(1 - Math.exp(-dt * 12));
      draw();
      follow(dt, turned);
    },

    /** Stellt den Wagen ab. Liefert den Platz daneben {x, z, yaw} oder null, wenn dort nirgends Platz ist. */
    leave() {
      const parked = car, sin = Math.sin(car.yaw), cos = Math.cos(car.yaw);
      const spots = [[0, 1.6], [0, -1.6], [-2.8, 0], [2.8, 0]]; // links, rechts, hinten, vorn
      for (let i = 0; i < 36; i++) spots.push([Math.cos(i * 0.7) * (3 + i * 0.08), Math.sin(i * 0.7) * (3 + i * 0.08)]);
      car = null; // ab jetzt zählt der Wagen selbst als Hindernis
      for (const [ahead, left] of spots) {
        const x = parked.x + sin * ahead + cos * left, z = parked.z + cos * ahead - sin * left;
        if (gap(x, z) < 0.4 || wallGap((x + parked.x) / 2, (z + parked.z) / 2) < 0.1) continue;
        body.visible = wheels.visible = shadow.visible = false;
        speed = 0;
        swarm.place(parked.id, base);
        changed();
        return { x, z, yaw: parked.yaw + Math.PI };
      }
      car = parked;
      return null;
    },
  };
}
