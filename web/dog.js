// Hund aus einfachen Teilen mit Gelenken: Weimaraner mit Schlappohren und langer Rute. Er sitzt, steht, rennt und springt an.
import * as THREE from "three";
import { Model } from "./props.js";
import { blob } from "./style.js";

const RANGE = 90; // Sichtweite
const COAT = 0x7990ae, DARK = 0x566b87, PALE = 0x9db1c8; // "Blau" heißt beim Weimaraner blaugrau
const COLLAR = 0xe2673c, AMBER = 0xf0b83e, INK = 0x2f2f3a, TONGUE = 0xe8808a;
const FRONT = { y: -0.06, z: 0.26, upper: 0.22, lower: 0.28 }, HIND = { y: -0.02, z: -0.3, upper: 0.22, lower: 0.32 }; // Gelenke am Rumpf, Beinlängen
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

/** Verformte Kugel. */
const lump = (m, size, at, hex, detail = 1, options = {}) => m.add(new THREE.IcosahedronGeometry(1, detail).scale(...size), hex, { at, ...options });

const torsoModel = () => {
  const m = new Model();
  lump(m, [0.13, 0.19, 0.23], [0, -0.005, 0.19], COAT, 2, { shade: 0.1 });
  lump(m, [0.112, 0.135, 0.3], [0, 0.04, -0.06], COAT, 2, { shade: 0.1 });
  lump(m, [0.12, 0.145, 0.17], [0, 0.03, -0.29], COAT, 2, { shade: 0.1 });
  return lump(m, [0.045, 0.06, 0.03], [0, -0.03, 0.395], 0xe9eef2).build(); // weißer Brustfleck
};
const neckModel = () => new Model().rod(0.098, 0.32, [0, 0.13, 0], COAT, { top: 0.068, sides: 8 })
  .add(new THREE.CylinderGeometry(0.086, 0.092, 0.045, 10), COLLAR, { at: [0, 0.12, 0] }).ball(0.024, [0, 0.085, 0.092], 0xffd23e, { detail: 1 }).build();
const headModel = () => {
  const m = new Model();
  lump(m, [0.08, 0.076, 0.105], [0, 0.045, 0.03], COAT, 2);
  m.add(new THREE.CylinderGeometry(0.036, 0.054, 0.17, 7).rotateX(Math.PI / 2), COAT, { at: [0, 0.03, 0.17] });
  lump(m, [0.042, 0.032, 0.035], [0, 0.026, 0.245], PALE, 1); // Lefzen
  lump(m, [0.022, 0.017, 0.016], [0, 0.052, 0.27], INK, 1);
  for (const s of [-1, 1]) {
    lump(m, [0.0165, 0.015, 0.01], [s * 0.044, 0.074, 0.111], AMBER, 1, { turn: [0, s * 0.45, 0] });
    lump(m, [0.0105, 0.0125, 0.008], [s * 0.046, 0.074, 0.117], INK, 1);
    m.box([0.04, 0.012, 0.022], [s * 0.044, 0.093, 0.106], COAT, { turn: [0.2, s * 0.4, s * -0.22] }); // Lid, macht den Blick sanft
  }
  return m.build();
};
const jawModel = () => lump(new Model().box([0.052, 0.018, 0.14], [0, -0.012, 0.075], DARK), [0.022, 0.007, 0.07], [0, 0.002, 0.1], TONGUE).build();
const earModel = () => lump(lump(new Model(), [0.02, 0.105, 0.06], [0, -0.085, 0.005], DARK), [0.022, 0.03, 0.045], [0, -0.01, 0], DARK).build();
const tailModel = (thick, thin, length) => new Model().add(new THREE.CylinderGeometry(thin, thick, length, 6).rotateX(-Math.PI / 2), COAT, { at: [0, 0, -length / 2] }).build();
const forelegModel = () => new Model().rod(0.036, 0.25, [0, -0.1, 0], COAT, { top: 0.056, sides: 7 }).build();
const forefootModel = () => lump(new Model().rod(0.027, 0.27, [0, -0.13, 0], COAT, { top: 0.035, sides: 7 }), [0.04, 0.027, 0.06], [0, -0.255, 0.02], DARK).build();
const thighModel = () => lump(new Model().rod(0.042, 0.2, [0, -0.13, 0], COAT, { top: 0.066, sides: 7 }), [0.062, 0.12, 0.092], [0, -0.05, -0.005], COAT).build();
const hockModel = () => lump(new Model().rod(0.028, 0.2, [0, -0.085, -0.045], COAT, { top: 0.042, sides: 7, turn: [0.5, 0, 0] }) // Sprunggelenk nach hinten
  .rod(0.026, 0.16, [0, -0.235, -0.075], COAT, { top: 0.029, sides: 7, turn: [-0.18, 0, 0] }), [0.038, 0.027, 0.06], [0, -0.295, -0.04], DARK).build();

/**
 * Haltung in Bogenmaß, Winkel gegen die Senkrechte der Welt: pitch = Rumpf (minus = vorn hoch), neck und nod = Hals und Kopf nach vorn geneigt,
 * yaw und tilt = Kopf drehen und schief halten, jaw = Maul, tail = Rute heben, wag = wedeln, ears = Ohren abstehen lassen,
 * f und h = Vorder- und Hinterbeine (t = Oberschenkel nach hinten, k = Knie).
 */
const REST = { pitch: 0, neck: 0.62, nod: 0.08, yaw: 0, tilt: 0, jaw: 0, tail: -0.35, wag: 0.1, ears: 0, ft: 0, fk: 0, ht: -0.2, hk: 0.2 };
export const SIT = { pitch: -0.72, neck: 0.3, nod: 0.05, tail: -0.62, ft: 0, fk: 0, ht: -1.47, hk: 2.59 };
export const HUG = { pitch: -1.12, neck: 0.35, nod: 0.1, ft: -1.3, fk: 0.35, ht: 0.05, hk: 0, tail: 0.9 }; // Pfoten auf der Brust

/** Stellt den Hund auf. move() setzt ihn um, pose sind Abweichungen vom Stehen, stride ist die Laufphase (null = steht). */
export function addDog(scene, size = 1) {
  const coat = new THREE.MeshLambertMaterial({ vertexColors: true }), root = new THREE.Group(), shade = blob(0.95 * size, 1.65 * size, true);
  const mesh = (geometry, parent) => {
    const part = new THREE.Mesh(geometry, coat);
    part.receiveShadow = true;
    parent.add(part);
  };
  const joint = (parent, ...at) => {
    const group = new THREE.Group();
    group.position.set(...at);
    parent.add(group);
    return group;
  };
  root.scale.setScalar(size);
  const body = joint(root, 0, 0.5, 0), neck = joint(body, 0, 0.06, 0.3), head = joint(neck, 0, 0.27, 0), jaw = joint(head, 0, 0.004, 0.08);
  mesh(torsoModel(), body);
  mesh(neckModel(), neck);
  mesh(headModel(), head);
  mesh(jawModel(), jaw);
  const ear = earModel(), ears = [-1, 1].map((s) => {
    const base = joint(head, s * 0.074, 0.088, 0.015);
    mesh(ear, base);
    return base;
  });
  const tail = joint(body, 0, 0.09, -0.42), tip = joint(tail, 0, 0, -0.2);
  mesh(tailModel(0.027, 0.02, 0.21), tail);
  mesh(tailModel(0.02, 0.009, 0.2), tip);
  const leg = ({ y, z, upper }, x, high, low) => {
    const thigh = joint(body, x, y, z), knee = joint(thigh, 0, -upper, 0);
    mesh(high, thigh);
    mesh(low, knee);
    return { thigh, knee };
  };
  const foreleg = forelegModel(), forefoot = forefootModel(), thigh = thighModel(), hock = hockModel();
  const legs = [-1, 1].flatMap((s) => [{ ...leg(FRONT, s * 0.082, foreleg, forefoot), form: FRONT, s }, { ...leg(HIND, s * 0.085, thigh, hock), form: HIND, s }]);
  shade.frustumCulled = true;
  scene.add(root, shade);

  let x = 0, y = 0, z = 0, yaw = 0, clock = 0;
  const now = { ...REST, ...SIT }, goal = {};
  return {
    head,
    pose: SIT,
    pace: 9, // wie schnell er in die Pose geht
    stride: null,
    lift: 0, // Sprunghöhe
    move(...to) { [x, y, z, yaw] = to; },
    /** eye ist der Punkt, den er anschaut, wenn die Pose nichts anderes sagt. */
    update(dt, eye) {
      const away = Math.hypot(eye.x - x, eye.z - z);
      root.visible = shade.visible = away < RANGE;
      if (!root.visible) return;
      clock += dt;
      Object.assign(goal, REST);
      if (this.stride !== null) Object.assign(goal, { neck: 0.95, nod: 0.02, tail: 0.25, wag: 0.25, jaw: 0.35, ears: 0.55 + Math.sin(this.stride) * 0.35 });
      else if (away < 12) {
        // schaut den Spieler an, freut sich und legt ab und zu den Kopf schief
        goal.yaw = Math.max(-1.2, Math.min(1.2, wrap(Math.atan2(eye.x - x, eye.z - z) - yaw)));
        goal.nod = Math.max(-0.7, Math.min(0.2, -Math.atan2(eye.y - y - 0.85, away)));
        goal.tilt = Math.max(0, Math.sin(clock * 0.8)) ** 6 * 0.4;
        goal.jaw = 0.22 + Math.sin(clock * 9) * 0.06; // hechelt
        goal.wag = 0.65;
      }
      const look = goal.nod;
      Object.assign(goal, this.pose);
      if (this.stride === null && away < 12 && this.pose === SIT) goal.nod = look;
      const k = 1 - Math.exp(-dt * this.pace);
      for (const key in REST) now[key] += (goal[key] - now[key]) * k;

      // Beine: im Galopp schwingen Vorder- und Hinterbeine paarweise gegeneinander
      const pitch = now.pitch + (this.stride === null ? 0 : Math.sin(this.stride + 0.9) * 0.15);
      let high = 0;
      for (const { thigh: hip, knee, form, s } of legs) {
        let t = form === FRONT ? now.ft : now.ht, bent = form === FRONT ? now.fk : now.hk;
        if (this.stride !== null) {
          const beat = this.stride + s * 0.28 + (form === FRONT ? 2.7 : 0);
          t += 0.05 + Math.sin(beat) * 0.88;
          bent += 0.15 + Math.max(0, -Math.cos(beat)) * 1.25;
        }
        hip.rotation.x = t - pitch;
        knee.rotation.x = bent;
        // so hoch muss der Rumpf stehen, damit dieser Fuß am Boden ist
        high = Math.max(high, Math.cos(t) * form.upper + Math.cos(t + bent) * form.lower - form.y * Math.cos(pitch) + form.z * Math.sin(pitch));
      }
      body.position.y = high;
      body.rotation.x = pitch;
      neck.rotation.x = now.neck - pitch;
      head.rotation.set(now.nod - now.neck, now.yaw, now.tilt, "YXZ");
      jaw.rotation.x = now.jaw;
      ears.forEach((e, i) => e.rotation.set(-now.ears * 0.6, 0, (i ? 1 : -1) * (0.12 + now.ears)));
      const swing = Math.sin(clock * 13) * now.wag;
      tail.rotation.set(now.tail - pitch * 0.4, swing, 0);
      tip.rotation.set(0.25, swing * 0.7, 0);
      root.position.set(x, y + this.lift, z);
      root.rotation.y = yaw;
      root.updateMatrixWorld();
      shade.position.set(x, y, z);
      shade.rotation.y = yaw;
      shade.updateMatrixWorld();
    },
  };
}
