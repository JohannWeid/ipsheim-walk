// Büsche, Zäune, Bänke, Laternen, Autos und andere Kleinteile. Wo sie stehen, bestimmt tools/props.py.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { leafBall } from "./trees.js";
import { paint } from "./facades.js";
import { Swarm, grow, painted, randomizer, sway } from "./style.js";

const FIELDS = 9; // x, y, z, Art, Drehung, Länge, Höhe, Anstieg über die Länge, Ton
const WOOD = 0xa9774f, DARK = 0x5d4a4a, STEEL = 0x6b7078, LEAF = 0x6da24c, SOIL = 0x8a624a, CREAM = 0xf6ead2;

/** Baut ein Modell aus Grundkörpern mit Eckfarben. Teile mit own übernehmen die Farbe der Instanz. */
export class Model {
  constructor() { this.parts = []; }
  add(geometry, hex, { at = [0, 0, 0], turn = [0, 0, 0], own = false, shade = 0 } = {}) {
    const g = geometry.index ? geometry.toNonIndexed() : geometry, count = g.attributes.position.count;
    g.deleteAttribute("uv");
    g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...turn)).setPosition(...at));
    const base = new THREE.Color(hex), color = new Float32Array(count * 3), pos = g.attributes.position;
    g.computeBoundingBox();
    const { min, max } = g.boundingBox;
    for (let i = 0; i < count; i++) {
      const k = 1 - shade + shade * ((pos.getY(i) - min.y) / Math.max(max.y - min.y, 1e-6)) * 1.3; // unten dunkler
      color.set([base.r * k, base.g * k, base.b * k], i * 3);
    }
    g.setAttribute("color", new THREE.BufferAttribute(color, 3));
    g.setAttribute("own", new THREE.BufferAttribute(new Float32Array(count).fill(own ? 1 : 0), 1));
    g.computeVertexNormals();
    this.parts.push(g);
    return this;
  }
  box(size, at, hex, options = {}) { return this.add(new THREE.BoxGeometry(...size), hex, { at, ...options }); }
  rod(radius, height, at, hex, { top = radius, sides = 6, ...options } = {}) {
    return this.add(new THREE.CylinderGeometry(top, radius, height, sides), hex, { at, ...options });
  }
  ball(radius, at, hex, options = {}) { return this.add(new THREE.IcosahedronGeometry(radius, options.detail ?? 0), hex, { at, ...options }); }
  /** Büschel aus Laub mit Blüten in Instanzfarbe. */
  bloom(at, radius, count, seed) {
    const random = randomizer(seed);
    this.add(leafBall(seed, 0, [0, 0, 0], [radius, radius * 0.8, radius]), LEAF, { at, shade: 0.3 });
    for (let i = 0; i < count; i++) {
      const a = random() * 6.28, r = radius * (0.35 + random() * 0.65);
      this.add(new THREE.OctahedronGeometry(radius * 0.26), 0xffffff, { at: [at[0] + Math.cos(a) * r, at[1] + radius * (0.35 + random() * 0.55), at[2] + Math.sin(a) * r], own: true });
    }
    return this;
  }
  build() { return mergeGeometries(this.parts); }
}

const wheel = (m, x, z, r = 0.31) => m.rod(r, 0.2, [x, r, z], 0x3d3a44, { sides: 10, turn: [0, 0, Math.PI / 2] }).rod(r * 0.5, 0.22, [x, r, z], 0xd8d4d0, { sides: 6, turn: [0, 0, Math.PI / 2] });

/** Trapezkörper: unten a x b, oben kleiner und verschoben. */
function hull(bottom, top, height, shift = 0) {
  const g = new THREE.BoxGeometry(1, 1, 1), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const up = p.getY(i) > 0, [w, d] = up ? top : bottom;
    p.setXYZ(i, p.getX(i) * w, p.getY(i) * height, p.getZ(i) * d + (up ? shift : 0));
  }
  return g;
}

/** Tor mit Netz: halbe Breite, Höhe. Mit Streifen (Farbe) wie beim Handball. */
function goal(half, high, stripe) {
  const m = new Model().box([half * 2 + 0.1, 0.1, 0.1], [0, high, 0], 0xffffff), cords = Math.round(half * 4.8), rows = Math.round(high * 3), slope = high * 1.15;
  for (const x of [-half, half]) m.box([0.1, high, 0.1], [x, high / 2, 0], 0xffffff).box([0.04, slope, 0.04], [x, high / 2, -high * 0.3], 0xe4e0dc, { turn: [0.5, 0, 0] });
  for (let i = 1; i < cords; i++) m.box([0.015, slope, 0.015], [-half + (i * half * 2) / cords, high / 2, -high * 0.3], 0xe4e0dc, { turn: [0.5, 0, 0] });
  for (let i = 1; i < rows; i++) m.box([half * 2, 0.015, 0.015], [0, high - (i * high * 0.95) / (rows - 1), (-i * high * 0.52) / (rows - 1)], 0xe4e0dc);
  if (stripe) {
    for (let y = 0.1; y < high; y += 0.4) for (const x of [-half, half]) m.box([0.104, 0.2, 0.104], [x, y, 0], stripe);
    for (let x = -half + 0.3; x < half; x += 0.4) m.box([0.2, 0.104, 0.104], [x, high, 0], stripe);
  }
  return m;
}

/** Je Art: Modell, Sichtweite, Farben der Instanz und runde Hindernisse [entlang, davor, Radius]. */
const MODELS = {
  bush: { range: 130, tints: [0x7fae50, 0x6f9f4c, 0x8fb458, 0x5f9450, 0x9bb75c], wind: 0.05, scale: "round", make: () => new Model()
    .add(leafBall(11, 0, [0.12, 0.42, -0.05], [0.88, 0.54, 0.88]), 0xffffff, { own: true, shade: 0.4 })
    .add(leafBall(12, 0, [-0.4, 0.5, 0.3], [0.66, 0.46, 0.66]), 0xffffff, { own: true, shade: 0.34 })
    .add(leafBall(13, 0, [0.3, 0.74, 0.32], [0.46, 0.3, 0.46]), 0xffffff, { own: true, shade: 0.22 }) },
  hedge: { range: 150, tints: [0x5f8f48, 0x6c9a4a, 0x557f4a], solid: "line", make: () => {
    const g = new THREE.BoxGeometry(1.02, 1, 0.7, 4, 3, 2).toNonIndexed(), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) { // gleiche Ecken gleich verbeulen
      const n = Math.sin(p.getX(i) * 91 + p.getY(i) * 47 + p.getZ(i) * 67) * 0.045;
      p.setXYZ(i, Math.abs(p.getX(i)) > 0.5 ? p.getX(i) : p.getX(i) + n * 0.6, p.getY(i) + 0.5 + (p.getY(i) > 0.4 ? n : 0), p.getZ(i) + n);
    }
    return new Model().add(g, 0xffffff, { own: true, shade: 0.4 });
  } },
  picket: { range: 95, tints: [0xfffaf0, 0xfffaf0, 0xc08a5c, 0xb07a52, 0xa9c0c4], solid: "line", make: () => {
    const m = new Model(), slat = new THREE.Shape([[-0.022, 0], [0.022, 0], [0.022, 0.86], [0, 0.96], [-0.022, 0.86]].map(([x, y]) => new THREE.Vector2(x, y)));
    for (let i = 0; i < 9; i++) m.add(new THREE.ExtrudeGeometry(slat, { depth: 0.03, bevelEnabled: false }), 0xffffff, { at: [-0.445 + i * 0.111, 0.06, 0.02], own: true, shade: 0.15 });
    for (const y of [0.3, 0.72]) m.box([1.01, 0.07, 0.04], [0, y, 0], 0xe8e2dc, { own: true });
    return m;
  } },
  lattice: { range: 95, tints: [0xa8754c, 0x94663f, 0xb98659], solid: "line", make: () => { // Jägerzaun
    const m = new Model();
    for (let i = 0; i < 6; i++) for (const s of [-1, 1]) m.box([0.03, 1.06, 0.035], [-0.42 + i * 0.167, 0.46, s * 0.02 + 0.03], s > 0 ? 0xffffff : 0xdcd2ca, { turn: [0, 0, s * 0.42], own: true });
    for (const y of [0.24, 0.72]) m.box([1.01, 0.07, 0.05], [0, y, -0.02], 0xcfc4bc, { own: true });
    return m.box([0.05, 1.0, 0.09], [-0.5, 0.48, -0.03], 0xb8aca4, { own: true });
  } },
  wall: { range: 130, tints: [0xdccaa8, 0xcdbfae, 0xe6d6ba, 0xc9ab8a], solid: "line", make: () => new Model()
    .box([1.01, 1.1, 0.24], [0, 0.42, 0], 0xffffff, { own: true, shade: 0.2 }).box([1.02, 0.1, 0.34], [0, 0.97, 0], 0xf4ece4, { own: true }) },
  bench: { range: 120, tints: [0xb5714a, 0x7d9a62, 0xc98a56, 0xa65a48], solid: [[-0.6, 0, 0.3], [0, 0, 0.3], [0.6, 0, 0.3]], shadow: true, make: () => {
    const m = new Model();
    for (const z of [-0.12, 0.04, 0.2]) m.box([1.7, 0.05, 0.13], [0, 0.46, z], 0xffffff, { own: true });
    for (const y of [0.68, 0.86]) m.box([1.7, 0.13, 0.05], [0, y, -0.24 - (y - 0.6) * 0.2], 0xffffff, { own: true });
    for (const x of [-0.68, 0.68]) m.box([0.07, 0.44, 0.42], [x, 0.22, 0.02], STEEL).box([0.07, 0.5, 0.06], [x, 0.68, -0.23], STEEL, { turn: [-0.18, 0, 0] });
    return m;
  } },
  lamp: { range: 230, tints: [0xffffff], solid: [[0, 0, 0.12]], shadow: true, make: () => new Model()
    .rod(0.13, 0.5, [0, 0.25, 0], DARK, { top: 0.09 }).rod(0.05, 3.7, [0, 2.2, 0], DARK).box([0.06, 0.06, 0.7], [0, 3.95, 0.3], DARK)
    .box([0.05, 0.5, 0.05], [0, 3.75, 0.14], DARK, { turn: [-0.8, 0, 0] })
    .add(new THREE.CylinderGeometry(0.2, 0.12, 0.36, 6), 0xffe7a6, { at: [0, 3.66, 0.62] }).add(new THREE.ConeGeometry(0.28, 0.18, 6), DARK, { at: [0, 3.92, 0.62] })
    .rod(0.13, 0.05, [0, 3.46, 0.62], DARK) },
  bin: { range: 80, tints: [0x5f8f6a, 0xc9764e], solid: [[0, 0, 0.25]], make: () => new Model()
    .rod(0.2, 0.7, [0, 0.45, 0], 0xffffff, { top: 0.24, sides: 8, own: true, shade: 0.2 }).rod(0.26, 0.07, [0, 0.82, 0], STEEL, { sides: 8 }) },
  planter: { range: 110, tints: [0xe2503f, 0xf08aa0, 0xffd15c, 0xfff0d8], solid: [[-0.4, 0, 0.35], [0.4, 0, 0.35]], shadow: true, make: () => new Model()
    .add(hull([1.15, 0.6], [1.3, 0.72], 0.55), 0xc9b79c, { at: [0, 0.27, 0], shade: 0.15 }).box([1.18, 0.04, 0.6], [0, 0.54, 0], SOIL)
    .bloom([-0.38, 0.68, 0], 0.3, 7, 31).bloom([0.05, 0.74, 0.04], 0.34, 8, 32).bloom([0.44, 0.67, -0.02], 0.28, 6, 33) },
  pot: { range: 70, tints: [0xe2503f, 0xf08aa0, 0xffd15c, 0xfff0d8, 0xb487d8], make: () => new Model()
    .rod(0.13, 0.3, [0, 0.15, 0], 0xc8714e, { top: 0.19, sides: 8 }).rod(0.21, 0.06, [0, 0.31, 0], 0xd8825c, { sides: 8 }).bloom([0, 0.46, 0], 0.24, 7, 41) },
  car: { range: 200, tints: [0xd9574a, 0x5b8fb8, 0xf2e6cf, 0xe8b04f, 0x7fae96, 0x8a8f9c, 0xf6f2ea, 0x4d6a8a], shadow: true, make: (rolling = true) => {
    const m = new Model().add(hull([1.66, 3.9], [1.6, 3.7], 0.5), 0xffffff, { at: [0, 0.58, 0], own: true, shade: 0.18 })
      .add(hull([1.56, 2.35], [1.28, 1.55], 0.56, -0.08), 0x5d7f96, { at: [0, 1.1, -0.2] }) // Scheiben
      .add(hull([1.3, 1.6], [1.18, 1.4], 0.09), 0xffffff, { at: [0, 1.42, -0.28], own: true })
      .box([1.68, 0.16, 3.94], [0, 0.4, 0], 0x5a5560).box([0.5, 0.12, 0.03], [0, 0.5, 1.98], CREAM).box([0.5, 0.12, 0.03], [0, 0.58, -1.98], CREAM);
    for (const x of [-0.6, 0.6]) {
      m.box([0.3, 0.16, 0.06], [x, 0.68, 1.9], 0xfff2c4).box([0.24, 0.16, 0.06], [x, 0.68, -1.9], 0xd9463e);
      m.box([0.06, 0.52, 0.08], [x * 1.13, 1.12, -0.32], 0xffffff, { own: true, turn: [0, 0, x > 0 ? 0.24 : -0.24] });
      if (rolling) wheel(wheel(m, x * 1.25, 1.2), x * 1.25, -1.2);
    }
    return m;
  } },
  fountain: { range: 400, tints: [0xffffff], solid: [[0, 0, 1.75]], shadow: true, make: () => new Model()
    .rod(1.75, 0.18, [0, 0.09, 0], 0xcdbb9e, { sides: 8 }).add(new THREE.CylinderGeometry(1.5, 1.42, 0.62, 8, 1, true), 0xdccbac, { at: [0, 0.42, 0], shade: 0.15 })
    .add(new THREE.TorusGeometry(1.42, 0.13, 4, 8).rotateX(Math.PI / 2).rotateY(Math.PI / 8), 0xeadcc2, { at: [0, 0.74, 0] }).rod(1.36, 0.04, [0, 0.6, 0], 0x7cc4cc, { sides: 8 })
    .rod(0.3, 1.5, [0, 0.8, 0], 0xd6c4a4, { top: 0.2, sides: 6 }).rod(0.3, 0.12, [0, 1.6, 0], 0xeadcc2, { top: 0.36, sides: 6 }).ball(0.26, [0, 1.86, 0], 0xe0a44c, { detail: 1 })
    .box([0.04, 0.5, 0.04], [0, 1.05, 0.62], 0xc4ecec, { turn: [0.3, 0, 0] }).box([0.04, 0.5, 0.04], [0, 1.05, -0.62], 0xc4ecec, { turn: [-0.3, 0, 0] })
    .box([0.05, 0.05, 0.5], [0, 1.3, 0.4], STEEL).box([0.05, 0.05, 0.5], [0, 1.3, -0.4], STEEL) },
  shelter: { range: 300, tints: [0xffffff], solid: [[-1.4, -0.6, 0.3], [-0.7, -0.6, 0.35], [0, -0.6, 0.35], [0.7, -0.6, 0.35], [1.4, -0.6, 0.3], [2.1, 0.3, 0.1]], shadow: true, make: () => {
    const m = new Model().box([3.3, 0.12, 1.75], [0, 2.4, 0.05], 0xc65a3e).box([3.1, 1.9, 0.06], [0, 1.25, -0.72], 0xa9d2d4).box([2.4, 0.06, 0.4], [0, 0.5, -0.45], WOOD);
    for (const x of [-1.5, 1.5]) m.box([0.09, 2.4, 0.09], [x, 1.2, -0.72], WOOD).box([0.09, 2.4, 0.09], [x, 1.2, 0.72], WOOD).box([0.05, 1.5, 1.2], [x, 1.25, -0.08], 0xb9dcdc);
    m.rod(0.04, 2.7, [2.1, 1.35, 0.3], STEEL).rod(0.27, 0.05, [2.1, 2.75, 0.3], 0x4f9a5a, { sides: 16, turn: [Math.PI / 2, 0, 0] }).rod(0.23, 0.07, [2.1, 2.75, 0.3], 0xffd54a, { sides: 16, turn: [Math.PI / 2, 0, 0] });
    return m.box([0.045, 0.24, 0.1], [2.03, 2.75, 0.3], 0x3f8a4e).box([0.045, 0.24, 0.1], [2.17, 2.75, 0.3], 0x3f8a4e).box([0.14, 0.045, 0.1], [2.1, 2.75, 0.3], 0x3f8a4e);
  } },
  swing: { range: 200, tints: [0xffffff], solid: [[-1.5, 0, 0.3], [1.5, 0, 0.3]], shadow: true, make: () => {
    const m = new Model().box([3.3, 0.11, 0.11], [0, 2.25, 0], 0xd9574a);
    for (const x of [-1.55, 1.55]) for (const s of [-1, 1]) m.box([0.1, 2.4, 0.1], [x, 1.12, s * 0.45], 0xe8b04f, { turn: [-s * 0.38, 0, 0] });
    for (const x of [-0.7, 0.7]) {
      for (const d of [-0.2, 0.2]) m.box([0.025, 1.7, 0.025], [x + d, 1.4, 0], STEEL);
      m.box([0.5, 0.05, 0.22], [x, 0.55, 0], 0x5b8fb8);
    }
    return m;
  } },
  slide: { range: 200, tints: [0xffffff], solid: [[0, -1.2, 0.5], [0, 0, 0.45], [0, 1.0, 0.45]], shadow: true, make: () => {
    const m = new Model().box([0.7, 0.06, 0.8], [0, 1.5, -1.3], WOOD).box([0.6, 0.05, 2.9], [0, 0.82, 0.3], 0xf2c14f, { turn: [0.5, 0, 0] });
    for (const x of [-0.33, 0.33]) m.box([0.06, 0.16, 2.9], [x, 0.9, 0.3], 0xd9574a, { turn: [0.5, 0, 0] }).box([0.08, 2.3, 0.08], [x, 1.15, -1.66], WOOD).box([0.08, 2.3, 0.08], [x, 1.15, -0.94], WOOD);
    for (let i = 0; i < 5; i++) m.box([0.6, 0.05, 0.07], [0, 0.25 + i * 0.27, -1.72], WOOD);
    return m.add(new THREE.ConeGeometry(0.72, 0.5, 4).rotateY(Math.PI / 4), 0x5b8fb8, { at: [0, 2.5, -1.3] });
  } },
  sandbox: { range: 150, tints: [0xffffff], make: () => {
    const m = new Model().box([2.5, 0.12, 2.5], [0, 0.08, 0], 0xf0d9a4);
    for (const s of [-1, 1]) m.box([2.8, 0.26, 0.2], [0, 0.13, s * 1.3], WOOD).box([0.2, 0.26, 2.8], [s * 1.3, 0.13, 0], WOOD);
    return m.add(new THREE.ConeGeometry(0.35, 0.35, 7), 0xe6c98e, { at: [0.4, 0.28, 0.3] }).rod(0.1, 0.18, [-0.5, 0.22, -0.2], 0xd9574a, { top: 0.13 });
  } },
  grave: { range: 100, tints: [0xb9b4b8, 0x9a949e, 0xd2c8bc, 0x8a8a92, 0xc4b09c], make: () => {
    const m = new Model(), slab = new THREE.Shape();
    slab.moveTo(-0.36, 0).lineTo(0.36, 0).lineTo(0.36, 0.62).absarc(0, 0.62, 0.36, 0, Math.PI, false);
    return m.add(new THREE.ExtrudeGeometry(slab, { depth: 0.16, bevelEnabled: false, curveSegments: 5 }), 0xffffff, { at: [0, 0, -0.72], own: true, shade: 0.15 })
      .box([0.9, 0.14, 1.5], [0, 0.05, 0.1], 0xcfc4b6).box([0.72, 0.16, 1.3], [0, 0.07, 0.1], SOIL)
      .ball(0.16, [-0.18, 0.2, 0.1], LEAF).ball(0.14, [0.2, 0.19, 0.35], LEAF).ball(0.07, [-0.16, 0.36, 0.14], 0xf08aa0).ball(0.07, [0.22, 0.33, 0.38], 0xffd15c).ball(0.06, [0.05, 0.2, -0.3], 0xe2503f);
  } },
  vine: { range: 120, tints: [0x86ab4c, 0x79a04a, 0x97b552], wind: 0.02, solid: "line", make: () => {
    const m = new Model().box([0.022, 1.7, 0.07], [-0.48, 0.8, 0], WOOD);
    for (const y of [0.75, 1.25]) m.box([1, 0.012, 0.012], [0, y, 0], STEEL);
    for (let i = 0; i < 4; i++) m.box([0.016, 0.6, 0.04], [-0.36 + i * 0.25, 0.3, 0], 0x7a5a48).add(leafBall(50 + i, 0, [0, 0, 0], [0.15, 0.48, 0.24]), 0xffffff, { at: [-0.36 + i * 0.25, 1.08, 0], own: true, shade: 0.35 });
    return m;
  } },
  goal: { range: 400, tints: [0xffffff], solid: [[-2.5, 0, 0.12], [2.5, 0, 0.12]], shadow: true, make: () => goal(2.5, 2) },
  bale: { range: 320, tints: [0xe6c476, 0xdcb868, 0xeed08c], solid: [[0, 0, 0.85]], shadow: true, make: () => new Model()
    .rod(0.75, 1.25, [0, 0.72, 0], 0xffffff, { sides: 12, turn: [0, 0, Math.PI / 2], own: true, shade: 0.22 })
    .rod(0.5, 1.27, [0, 0.72, 0], 0xe4d6c0, { sides: 10, turn: [0, 0, Math.PI / 2], own: true }).rod(0.22, 1.29, [0, 0.72, 0], 0xc8b69c, { sides: 8, turn: [0, 0, Math.PI / 2], own: true }) },
  sleeper: { range: 110, tints: [0x8a6a58, 0x7c6156, 0x94745e], make: () => new Model().box([2.4, 0.16, 0.24], [0, 0.02, 0], 0xffffff, { own: true }) },
  bed: { range: 90, tints: [0xe2503f, 0xf0963e, 0xb487d8, 0x9acb5a], make: () => {
    const m = new Model().box([2.2, 0.26, 1.0], [0, 0.12, 0], SOIL);
    for (const s of [-1, 1]) m.box([2.36, 0.34, 0.08], [0, 0.15, s * 0.54], WOOD).box([0.08, 0.34, 1.1], [s * 1.14, 0.15, 0], WOOD);
    for (let i = 0; i < 5; i++) m.ball(0.15, [-0.85 + i * 0.42, 0.34, -0.24], i % 2 ? 0x8cbf56 : 0x74ac50).box([0.03, 0.5, 0.03], [-0.85 + i * 0.42, 0.5, 0.22], WOOD)
      .ball(0.13, [-0.85 + i * 0.42, 0.52, 0.22], LEAF).ball(0.05, [-0.78 + i * 0.42, 0.56, 0.32], 0xffffff, { own: true }).ball(0.05, [-0.92 + i * 0.42, 0.44, 0.31], 0xffffff, { own: true });
    return m;
  } },
  parasol: { range: 130, tints: [0xe2604c, 0xf2c14f, 0x6fa9b8, 0xf6ead2, 0x8fb86a], solid: [[0, 0, 0.5]], shadow: true, make: () => {
    const m = new Model().rod(0.035, 2.3, [0, 1.15, 0], CREAM).add(new THREE.ConeGeometry(1.35, 0.55, 8), 0xffffff, { at: [0, 2.2, 0], own: true, shade: 0.12 }).rod(0.55, 0.05, [0, 0.7, 0], CREAM, { sides: 10 });
    for (const [x, z, a] of [[0.85, 0.1, -1.6], [-0.6, 0.65, 2.4], [-0.35, -0.8, 0.4]]) m.box([0.42, 0.05, 0.42], [x, 0.42, z], WOOD, { turn: [0, a, 0] }).box([0.36, 0.4, 0.36], [x, 0.2, z], 0x8a6248, { turn: [0, a, 0] })
      .box([0.42, 0.42, 0.05], [x * 1.24, 0.66, z * 1.24], WOOD, { turn: [0, Math.atan2(x, z), 0] });
    return m;
  } },
  gnome: { range: 45, tints: [0xd9463e, 0x4f86c0, 0x5f9a48], make: () => new Model()
    .rod(0.12, 0.2, [0, 0.14, 0], 0x4f6fa8, { top: 0.09, sides: 7 }).box([0.08, 0.05, 0.14], [-0.05, 0.03, 0.03], DARK).box([0.08, 0.05, 0.14], [0.05, 0.03, 0.03], DARK)
    .ball(0.09, [0, 0.29, 0], 0xf0c4a0).add(new THREE.ConeGeometry(0.075, 0.16, 6).rotateX(Math.PI), 0xfffaf0, { at: [0, 0.21, 0.06] }).ball(0.025, [0, 0.29, 0.09], 0xe89a80)
    .add(new THREE.ConeGeometry(0.1, 0.26, 7), 0xffffff, { at: [0, 0.45, -0.01], own: true }) },
  woodpile: { range: 110, tints: [0xffffff], solid: [[-0.8, 0, 0.3], [0, 0, 0.3], [0.8, 0, 0.3]], shadow: true, make: () => {
    const m = new Model().box([2.3, 0.08, 0.6], [0, 1.42, 0], 0x8f8a92, { turn: [0.1, 0, 0] }), random = randomizer(4);
    for (const x of [-1.12, 1.12]) m.box([0.09, 1.4, 0.5], [x, 0.7, 0], 0x8a6248);
    for (let r = 0; r < 6; r++) for (let i = 0; i < 9; i++) m.rod(0.115, 0.46 + random() * 0.05, [-0.96 + i * 0.236 + (r % 2) * 0.06, 0.13 + r * 0.205, 0], [0xe0b884, 0xd4a470, 0xc8965f][Math.floor(random() * 3)], { sides: 6, turn: [Math.PI / 2, 0, 0] });
    return m;
  } },
  flowers: { range: 65, tints: [0xe2503f, 0xf08aa0, 0xffd15c, 0xfff6e2, 0xb487d8, 0xf0963e], wind: 0.06, make: () => new Model().bloom([-0.16, 0.2, 0], 0.24, 6, 61).bloom([0.2, 0.17, 0.08], 0.2, 5, 62) },
  laundry: { range: 110, tints: [0xffffff], shadow: true, make: () => {
    const m = new Model().rod(0.03, 1.9, [0, 0.95, 0], STEEL);
    for (let i = 0; i < 4; i++) m.box([1.5, 0.03, 0.03], [Math.cos(i * 1.571) * 0.7, 1.85, Math.sin(i * 1.571) * 0.7], STEEL, { turn: [0, -i * 1.571, 0.12] });
    [0xf6f2ea, 0xe2604c, 0x6fa9b8, 0xf2c14f, 0xf6f2ea, 0xf08aa0].forEach((hex, i) => {
      const a = i * 1.047 + 0.3;
      m.box([0.5, 0.62, 0.025], [Math.cos(a) * 0.72, 1.52, Math.sin(a) * 0.72], hex, { turn: [0, -a + 1.571, 0] });
    });
    return m;
  } },
  biggoal: { range: 400, tints: [0xffffff], solid: [[-3.66, 0, 0.12], [3.66, 0, 0.12]], shadow: true, make: () => goal(3.66, 2.44) },
  handgoal: { range: 300, tints: [0xffffff], solid: [[-1.5, 0, 0.12], [1.5, 0, 0.12]], shadow: true, make: () => goal(1.5, 2, 0xd9463e) },
  railing: { range: 170, tints: [0xc9ccd2], solid: "line", make: () => new Model() // Barriere aus Rohren
    .box([1.01, 0.06, 0.06], [0, 1.02, 0], 0xffffff, { own: true }).box([1.01, 0.04, 0.04], [0, 0.55, 0], 0xf0f0f0, { own: true }).box([0.024, 1.04, 0.06], [-0.49, 0.5, 0], 0xe6e6e6, { own: true }) },
  net: { range: 230, tints: [0xb8bcc2, 0x5f9f78], solid: "line", make: () => { // Ballfangzaun, 4 m hoch
    const m = new Model().box([0.03, 4.1, 0.08], [-0.49, 2, 0], 0xe0e0e0, { own: true }).box([1.01, 0.05, 0.05], [0, 4, 0], 0xe0e0e0, { own: true });
    for (let i = 1; i < 6; i++) m.box([0.005, 4, 0.012], [-0.5 + i / 6, 2, 0], 0xffffff, { own: true });
    for (let i = 0; i < 9; i++) m.box([1, 0.012, 0.012], [0, 0.08 + i * 0.44, 0], 0xffffff, { own: true });
    return m;
  } },
  mast: { range: 700, tints: [0xffffff], solid: [[0, 0, 0.2]], shadow: true, make: () => new Model() // Flutlicht, 10 m hoch
    .rod(0.22, 0.5, [0, 0.2, 0], 0xb9b4b0, { sides: 8 }).rod(0.13, 10, [0, 5, 0], 0x9aa0a8, { top: 0.07, sides: 7 }).box([1.7, 0.1, 0.1], [0, 9.9, 0.06], 0x9aa0a8)
    .box([0.62, 0.42, 0.26], [-0.55, 9.85, 0.26], 0x5a5f68, { turn: [0.6, 0, 0] }).box([0.62, 0.42, 0.26], [0.55, 9.85, 0.26], 0x5a5f68, { turn: [0.6, 0, 0] })
    .box([0.54, 0.34, 0.04], [-0.55, 9.77, 0.38], 0xfff4d0, { turn: [0.6, 0, 0] }).box([0.54, 0.34, 0.04], [0.55, 9.77, 0.38], 0xfff4d0, { turn: [0.6, 0, 0] }) },
  dugout: { range: 260, tints: [0xffffff], solid: [-2.5, -1.7, -0.85, 0, 0.85, 1.7, 2.5].map((x) => [x, -0.2, 0.55]), shadow: true, make: () => { // Trainerbank mit Dach
    const m = new Model().box([5.6, 1.9, 0.06], [0, 0.98, -0.62], 0xa9d2d4).box([5.8, 0.08, 1.5], [0, 1.98, -0.02], 0x3f8a5a, { turn: [-0.1, 0, 0] }).box([5.2, 0.07, 0.42], [0, 0.46, -0.32], WOOD);
    for (const x of [-2.8, 2.8]) m.box([0.06, 1.85, 1.2], [x, 0.96, -0.05], 0xb9dcdc).box([0.08, 2, 0.08], [x, 1, 0.55], STEEL).box([0.08, 2, 0.08], [x, 1, -0.62], STEEL);
    for (const x of [-1.8, 0, 1.8]) m.box([0.08, 0.44, 0.36], [x, 0.22, -0.32], STEEL);
    return m;
  } },
  stand: { range: 220, tints: [0xc08a5c], solid: "line", wide: 0.5, shadow: true, make: () => { // zwei niedrige Sitzstufen
    const m = new Model();
    for (let i = 0; i < 2; i++) m.box([1, 0.06, 0.36], [0, 0.36 + i * 0.28, 0.28 - i * 0.5], 0xffffff, { own: true }).box([0.985, 0.33 + i * 0.28, 0.3], [0, (0.33 + i * 0.28) / 2, 0.27 - i * 0.5], 0xd8cfc2, { shade: 0.2 });
    return m;
  } },
  flag: { range: 200, tints: [0xffffff], make: () => new Model().rod(0.025, 1.5, [0, 0.75, 0], 0xfff6e4).box([0.42, 0.3, 0.02], [0.23, 1.33, 0], 0xe2503f).box([0.2, 0.15, 0.024], [0.12, 1.4, 0], 0xffd15c) },
  hoop: { range: 260, tints: [0xffffff], solid: [[0, 0, 0.3]], shadow: true, make: () => new Model() // Basketballkorb
    .box([0.8, 0.3, 0.9], [0, 0.15, -0.1], 0x5a5f68).rod(0.09, 3.3, [0, 1.75, 0], 0x4d6a8a, { sides: 8 }).box([0.12, 0.12, 1.3], [0, 3.35, 0.55], 0x4d6a8a)
    .box([1.8, 1.05, 0.05], [0, 3.4, 1.2], 0xf6f2ea).box([0.6, 0.05, 0.06], [0, 3.6, 1.22], 0xd9463e).box([0.6, 0.05, 0.06], [0, 3.2, 1.22], 0xd9463e)
    .box([0.05, 0.45, 0.06], [-0.28, 3.4, 1.22], 0xd9463e).box([0.05, 0.45, 0.06], [0.28, 3.4, 1.22], 0xd9463e)
    .add(new THREE.TorusGeometry(0.23, 0.02, 4, 12).rotateX(Math.PI / 2), 0xe2703f, { at: [0, 3.05, 1.5] })
    .add(new THREE.CylinderGeometry(0.22, 0.14, 0.4, 8, 1, true), 0xf0ece4, { at: [0, 2.84, 1.5] }) },
  beachnet: { range: 220, tints: [0xffffff], solid: [[0, -4.8, 0.12], [0, 4.8, 0.12]], shadow: true, make: () => { // Netz quer über das Feld
    const m = new Model().box([0.03, 0.07, 9.4], [0, 2.4, 0], 0xffd15c).box([0.03, 0.05, 9.4], [0, 1.45, 0], 0xf6f2ea);
    for (const z of [-4.8, 4.8]) m.rod(0.07, 2.55, [0, 1.27, z], 0x4f86c0, { sides: 8 });
    for (let i = 0; i < 24; i++) m.box([0.012, 0.95, 0.012], [0, 1.92, -4.6 + i * 0.4], 0xe4e0dc);
    for (let i = 1; i < 4; i++) m.box([0.012, 0.012, 9.4], [0, 1.45 + i * 0.24, 0], 0xe4e0dc);
    return m;
  } },
  rock: { range: 200, tints: [0xf2e8d8, 0xe4d6c2, 0xd6cabc], solid: [[0, 0, 0.3]], shadow: true, make: () => new Model() // heller Bruchstein
    .ball(0.42, [0, 0.16, 0], 0xffffff, { own: true, shade: 0.3 }).ball(0.24, [0.42, 0.08, 0.16], 0xffffff, { own: true, shade: 0.3 }) },
};
// Reihenfolge wie KINDS in tools/props.py
const KINDS = ["bush", "hedge", "picket", "lattice", "wall", "bench", "lamp", "bin", "planter", "pot", "car", "fountain", "shelter", "swing", "slide",
  "sandbox", "grave", "vine", "goal", "bale", "sleeper", "bed", "parasol", "gnome", "woodpile", "townsign", "flowers", "laundry",
  "biggoal", "handgoal", "railing", "net", "mast", "dugout", "stand", "flag", "hoop", "beachnet", "rock"];
const LONG = new Set(["hedge", "picket", "lattice", "wall", "vine", "railing", "net", "stand"]); // Länge streckt das Modell

/** Ortstafeln: gelbes Schild mit Schrift. */
function addTownSigns(scene, rows) {
  if (!rows.length) return;
  const board = paint(512, 340, (c, w, h) => {
    c.fillStyle = "#3d3a30";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#ffd23e";
    c.fillRect(8, 8, w - 16, h - 16);
    c.fillStyle = "#3d3a30";
    c.textAlign = "center";
    c.font = "700 74px 'Trebuchet MS', system-ui, sans-serif";
    c.fillText("Markt", w / 2, 92);
    c.fillText("Ipsheim", w / 2, 172);
    c.font = "600 32px 'Trebuchet MS', system-ui, sans-serif";
    c.fillText("Lkr. Neustadt a.d. Aisch-", w / 2, 242);
    c.fillText("Bad Windsheim", w / 2, 284);
  });
  const face = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.2, 0.8).translate(0, 1.75, 0.04), new THREE.MeshLambertMaterial({ map: board }), rows.length);
  const frame = new Model().box([0.06, 2.1, 0.06], [-0.5, 1.05, 0], STEEL).box([0.06, 2.1, 0.06], [0.5, 1.05, 0], STEEL).box([1.24, 0.84, 0.04], [0, 1.75, 0.01], 0xb9b4b0).build();
  const back = new THREE.InstancedMesh(frame, new THREE.MeshLambertMaterial({ vertexColors: true }), rows.length), m = new THREE.Matrix4();
  rows.forEach(([x, y, z, , angle], i) => {
    m.makeRotationY(angle).setPosition(x, y, z);
    face.setMatrixAt(i, m);
    back.setMatrixAt(i, m);
  });
  for (const mesh of [face, back]) {
    mesh.computeBoundingSphere();
    scene.add(mesh);
  }
}

/** Karosserie und einzelnes Rad (Mitte im Ursprung) für den fahrenden Wagen. */
export const carParts = () => ({ body: MODELS.car.make(false).build(), wheel: wheel(new Model(), 0, 0).build().translate(0, -0.31, 0) });

/** Stellt alle Kleinteile auf. Liefert Hindernisse [x, z, Radius], die Schwärme, die dem Spieler folgen, und die Autos. */
export function addProps(scene, data) {
  const solids = [], signs = [], cars = [], swarms = {}, m = new THREE.Matrix4(), lean = new THREE.Matrix4(), size = new THREE.Matrix4(), color = new THREE.Color();
  for (let i = 0; i < data.length; i += FIELDS) {
    const row = data.subarray(i, i + FIELDS), [x, y, z, kind, angle, length, high, rise, tone] = row, name = KINDS[kind];
    const cos = Math.cos(angle), sin = Math.sin(angle);
    if (name === "townsign") {
      signs.push(row);
      solids.push([x, z, 0.2]);
      continue;
    }
    const model = MODELS[name], long = LONG.has(name);
    const swarm = (swarms[name] ??= new Swarm(scene, model.make().build(), painted({ vertexColors: true }, {
      vertexHead: "attribute float own; uniform float uTime;",
      vertex: `vColor.xyz = mix(color.rgb, color.rgb * instanceColor.rgb, own);${model.wind ? sway(model.wind) : ""}${grow(model.range)}`,
      color: "",
    }), model.range, { shadow: !!model.shadow || long, tinted: true }));
    if (long) size.makeScale(length, high, 1);
    else if (model.scale === "round") size.makeScale(length, high, length);
    else size.makeScale(length, length * high, length);
    m.makeRotationY(angle);
    if (rise) m.multiply(lean.set(1, 0, 0, 0, rise / length, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)); // Zäune folgen dem Hang
    m.multiply(size).setPosition(x, y, z);
    color.setHex(model.tints[Math.floor(tone * 0.9999 * model.tints.length)]);
    if (name === "bush") color.multiplyScalar(0.96 + ((tone * 37) % 1) * 0.18);
    const id = swarm.add(m, color);
    if (name === "car") cars.push({ id, x, y, z, yaw: angle, color: color.clone() });
    const spots = model.solid === "line" ? Array.from({ length: Math.ceil(length / 0.35) + 1 }, (_, k, n = Math.ceil(length / 0.35)) => [(k / n - 0.5) * length, 0, model.wide ?? 0.12]) : model.solid ?? [];
    for (const [along, front, r] of spots) solids.push([x + along * cos + front * sin, z - along * sin + front * cos, r]);
  }
  addTownSigns(scene, signs);
  return { solids, swarms: Object.values(swarms), cars: { swarm: swarms.car, list: cars } };
}

/** Schienen als ein Netz. */
export function addRails(scene, data) {
  if (!data.length) return;
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(data, 3));
  g.computeVertexNormals();
  const mesh = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: 0x9a96a0, side: THREE.DoubleSide }));
  mesh.receiveShadow = true;
  scene.add(mesh);
}
