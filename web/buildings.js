// Häuser: verputzte Wände mit Sockel, Ziegeldächer, Solarmodule und Rauch.
import * as THREE from "three";
import { painted, splitTriangles, time } from "./style.js";

const WALL = /* glsl */ `
  vec3 col = pow(vColor.rgb, vec3(2.2));
  vec3 nrm = inverseTransformDirection(normalize(vNormal), viewMatrix);
  vec2 q = vec2(dot(vWorld.xz, normalize(vec2(-nrm.z, nrm.x) + 1e-4)), vWorld.y);
  vec4 n = texture2D(uNoise, q / 11.0), fine = texture2D(uNoise, q / 3.1);
  float far = length(vWorld - cameraPosition), near = 1.0 - smoothstep(30.0, 80.0, far);
  if (vLift > -5.0) {
    // Putz mit Pinselflecken, abgesetzter Sockel, nach unten und oben leicht dunkler
    col *= mix(0.965, 1.02, smoothstep(0.35, 0.6, n.g * 0.6 + n.b * 0.4));
    col *= mix(1.0, 0.985 + 0.035 * smoothstep(0.6, 0.68, fine.b), near);
    float base = 0.55 + (n.b - 0.5) * 0.06;
    float aa = clamp(fwidth(vLift), 0.01, 0.5);
    vec3 plinth = mix(col, rgb(176.0, 162.0, 148.0), 0.62);
    col = mix(col, plinth, 1.0 - smoothstep(base - aa, base + aa, vLift));
    col *= mix(0.72, 1.0, smoothstep(-0.2, 1.4, vLift));
  } else {
    col *= mix(0.92, 1.05, smoothstep(0.4, 0.6, fine.g));
  }
  diffuseColor.rgb = col;
`;

const ROOF = /* glsl */ `
  vec3 col = pow(vColor.rgb, vec3(2.2));
  vec3 nrm = vFace;
  float steep = length(nrm.xz), far = length(vWorld - cameraPosition);
  vec2 dir = steep > 0.05 ? nrm.xz / steep : vec2(0.8, 0.6);
  float down = dot(vWorld.xz, dir) / max(nrm.y, 0.25), across = dot(vWorld.xz, vec2(-dir.y, dir.x));
  vec4 n = texture2D(uNoise, vWorld.xz / 13.0);
  col *= mix(0.9, 1.05, smoothstep(0.42, 0.52, n.g * 0.5 + n.b * 0.5));
  if (steep > 0.12) {
    float row = down / 0.38, line = floor(row), f = fract(row);
    vec2 tile = vec2(floor(across / 0.3 + 0.5 * mod(line, 2.0)), line);
    float own = fract(sin(dot(tile, vec2(12.9898, 78.233))) * 43758.5453);
    float near = 1.0 - smoothstep(22.0, 60.0, far), mid = 1.0 - smoothstep(60.0, 170.0, far);
    float g = abs(fract(across / 0.3 + 0.5 * mod(line, 2.0)) - 0.5);
    col *= mix(1.0, 0.86 + 0.26 * own, near);
    col *= mix(1.0, mix(1.08, 0.72, smoothstep(0.72, 0.98, f)), mid);
    col *= mix(1.0, mix(1.0, 0.8, smoothstep(0.4, 0.49, g)), near);
  }
  // Solarmodule: Die Mitte entscheidet, ob ein Modul da ist, so gibt es nur ganze
  vec2 module = vec2(across / 1.05, down / 1.7), middle = (floor(module) + 0.5) * vec2(1.05, 1.7 * max(nrm.y, 0.25));
  vec2 spot = vec2(-dir.y, dir.x) * middle.x + dir * middle.y;
  vec2 uv = vec2((spot.x - uExtent.x) / (uExtent.z - uExtent.x), 1.0 - (spot.y - uExtent.y) / (uExtent.w - uExtent.y));
  if (textureLod(uC, uv, 0.0).b * 255.0 < 128.0) {
    vec2 m = abs(fract(module) - 0.5);
    float edge = clamp(far * 0.0012, 0.01, 0.2);
    float grid = max(smoothstep(0.47 - edge, 0.47 + edge, m.x), smoothstep(0.48 - edge, 0.48 + edge, m.y));
    vec3 cell = mix(rgb(52.0, 72.0, 112.0), rgb(78.0, 106.0, 150.0), smoothstep(0.4, 0.6, fract((across + down) * 0.18)));
    col = mix(cell, rgb(196.0, 206.0, 216.0), grid * 0.7);
  }
  diffuseColor.rgb = col;
`;

/** Dachneigung je Dreieck. Fast gleiche Flächen eines Hauses teilen sich eine, sonst verspringt das Ziegelmuster. */
function roofFaces(roofs, colors) {
  const faces = new Float32Array(roofs.length), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  let known = [], house = "";
  for (let i = 0; i < roofs.length; i += 9) {
    a.fromArray(roofs, i);
    b.fromArray(roofs, i + 3).sub(a);
    c.fromArray(roofs, i + 6).sub(a);
    const normal = new THREE.Vector3().crossVectors(b, c).normalize(), key = colors.subarray(i, i + 3).join();
    if (normal.y < 0) normal.negate();
    if (key !== house) [known, house] = [[], key];
    let face = known.find((k) => k.dot(normal) > 0.9992);
    if (!face) known.push((face = normal));
    for (let k = 0; k < 9; k += 3) face.toArray(faces, i + k);
  }
  return faces;
}

export function addBuildings(scene, { walls, wallColors, roofs, roofColors, layer, extent }) {
  const count = walls.length / 4, position = new Float32Array(count * 3), lift = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    position[i * 3] = walls[i * 4];
    position[i * 3 + 1] = walls[i * 4 + 1];
    position[i * 3 + 2] = walls[i * 4 + 2];
    lift[i] = walls[i * 4 + 3];
  }
  const show = (attributes, material) => {
    if (!attributes.position[0].length) return;
    for (const { geometry, x, z } of splitTriangles(attributes, 120)) {
      const mesh = new THREE.Mesh(geometry, material);
      mesh.castShadow = mesh.receiveShadow = true;
      scene.add(mesh);
    }
  };
  const both = { vertexColors: true, side: THREE.DoubleSide };
  show({ position: [position, 3], lift: [lift, 1], color: [wallColors, 3, true] }, painted(both, {
    vertexHead: "attribute float lift; varying float vLift;", vertex: "vLift = lift;", head: "varying float vLift;", color: WALL,
  }));
  show({ position: [roofs, 3], face: [roofFaces(roofs, roofColors), 3], color: [roofColors, 3, true] }, painted(both, {
    vertexHead: "attribute vec3 face; varying vec3 vFace;", vertex: "vFace = face;",
    uniforms: { uC: { value: layer }, uExtent: { value: new THREE.Vector4(...extent) } },
    head: "uniform sampler2D uC; uniform vec4 uExtent; varying vec3 vFace;", color: ROOF,
  }));
}

/** Rauch aus einigen Kaminen: Kugeln, die aufsteigen und sich auflösen. */
export function addSmoke(scene, spots) {
  if (!spots.length) return;
  const PUFFS = 7, geometry = new THREE.IcosahedronGeometry(1, 1);
  const material = new THREE.MeshLambertMaterial({ color: 0xf6efe6, transparent: true, opacity: 0.5, depthWrite: false, flatShading: true });
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = time;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nattribute float phase; uniform float uTime;")
      .replace("#include <begin_vertex>", `
        float age = fract(uTime * 0.09 + phase);
        vec3 transformed = position * (0.12 + age * 0.55) * smoothstep(0.0, 0.1, age) * (1.0 - smoothstep(0.7, 1.0, age));
        transformed += vec3(age * age * 2.6 + sin(age * 9.0 + phase * 20.0) * 0.16, age * 4.6, age * 0.9);`);
  };
  const mesh = new THREE.InstancedMesh(geometry, material, spots.length * PUFFS), phase = new Float32Array(mesh.count), m = new THREE.Matrix4();
  spots.forEach(([x, y, z], i) => {
    for (let k = 0; k < PUFFS; k++) {
      mesh.setMatrixAt(i * PUFFS + k, m.makeTranslation(x, y, z));
      phase[i * PUFFS + k] = (k + (i * 0.37) % 1) / PUFFS;
    }
  });
  geometry.setAttribute("phase", new THREE.InstancedBufferAttribute(phase, 1));
  mesh.frustumCulled = false;
  scene.add(mesh);
}
