// Gras und Wiesenblumen rund um den Spieler. Die Halme liegen in einem Quadrat, das der Shader mit der Kamera
// mitwandern lässt; Höhe, Farbe und Bewuchs liest er aus Texturen. Das kostet keine Rechenzeit auf dem Prozessor.
import * as THREE from "three";
import { painted, randomizer } from "./style.js";

const PLACE = /* glsl */ `
  attribute vec4 seed; // x, z, Zufall, Zufall
  uniform float uTime, uSize;
  uniform sampler2D uPlants, uHeights, uGround, uNoise;
  uniform vec4 uExtent, uTerrain; // Terrain: x0, z0, Spalten, Zeilen
  varying vec3 vTint;
  float plantHeight(vec2 at) { // dieselben zwei Dreiecke wie im Gelände
    vec2 g = clamp((at - uTerrain.xy) / 2.0, vec2(0.0), uTerrain.zw - 1.001);
    ivec2 i = ivec2(g);
    vec2 f = g - vec2(i);
    float a = texelFetch(uHeights, i, 0).r, b = texelFetch(uHeights, i + ivec2(1, 0), 0).r;
    float d = texelFetch(uHeights, i + ivec2(0, 1), 0).r, e = texelFetch(uHeights, i + ivec2(1, 1), 0).r;
    return f.x + f.y <= 1.0 ? a + f.x * (b - a) + f.y * (d - a) : e + (1.0 - f.x) * (d - e) + (1.0 - f.y) * (b - e);
  }
`;
const WANDER = /* glsl */ `
  vec2 spot = seed.xy + uSize * floor((cameraPosition.xz - seed.xy) / uSize + 0.5);
  vec2 uv = vec2((spot.x - uExtent.x) / (uExtent.z - uExtent.x), 1.0 - (spot.y - uExtent.y) / (uExtent.w - uExtent.y));
  int kind = int(textureLod(uPlants, uv, 0.0).r * 255.0 + 0.5);
  float away = distance(spot, cameraPosition.xz);
  float show = (1.0 - smoothstep(uSize * 0.36, uSize * 0.49, away)) * (kind > 0 ? 1.0 : 0.0);
`;

/** Blüte: Scheibe aus fünf Blättern, leicht zur Schale gewölbt, mit Mitte. */
function blossom() {
  const pos = [];
  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * Math.PI * 2, tip = (d, r, y) => [Math.cos(a + d) * r, 0.88 + y, Math.sin(a + d) * r];
    pos.push(0, 0.87, 0, ...tip(-0.5, 0.062, 0.012), ...tip(0, 0.075, 0.02), 0, 0.87, 0, ...tip(0, 0.075, 0.02), ...tip(0.5, 0.062, 0.012));
  }
  for (let i = 0; i < 4; i++) { // gelbe Mitte
    const a = (i / 4) * Math.PI * 2, b = a + Math.PI / 2;
    pos.push(0, 0.905, 0, Math.cos(a) * 0.024, 0.885, Math.sin(a) * 0.024, Math.cos(b) * 0.024, 0.885, Math.sin(b) * 0.024);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  return g;
}

export function addGrass(scene, { meta, heights, plants, base }) {
  const { columns, rows, x0, z0, extent } = meta;
  plants.format = THREE.RedFormat;
  plants.magFilter = plants.minFilter = THREE.NearestFilter;
  plants.generateMipmaps = false;
  plants.unpackAlignment = 1;
  const relief = new THREE.DataTexture(heights, columns, rows, THREE.RedFormat, THREE.FloatType);
  relief.needsUpdate = true;

  const layer = (geometry, count, size, seedNumber, vertex) => {
    const random = randomizer(seedNumber), g = new THREE.InstancedBufferGeometry(), seed = new Float32Array(count * 4);
    g.setAttribute("position", geometry.attributes.position);
    g.setAttribute("normal", geometry.attributes.normal);
    if (geometry.attributes.color) g.setAttribute("color", geometry.attributes.color);
    for (let i = 0; i < count; i++) seed.set([random() * size, random() * size, random(), random()], i * 4);
    g.setAttribute("seed", new THREE.InstancedBufferAttribute(seed, 4));
    g.instanceCount = count;
    const material = painted({ side: THREE.DoubleSide }, {
      uniforms: {
        uSize: { value: size }, uPlants: { value: plants }, uHeights: { value: relief }, uGround: { value: base },
        uExtent: { value: new THREE.Vector4(...extent) }, uTerrain: { value: new THREE.Vector4(x0, z0, columns, rows) },
      },
      vertexHead: PLACE, vertex: WANDER + vertex, head: "varying vec3 vTint;", color: "diffuseColor.rgb = vTint;",
    });
    const compile = material.onBeforeCompile;
    material.onBeforeCompile = (shader, renderer) => {
      compile(shader, renderer);
      // Halme nehmen das Licht wie der Boden an, sonst flackern Vorder- und Rückseiten
      shader.fragmentShader = shader.fragmentShader.replace("#include <normal_fragment_begin>", "vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;");
    };
    const mesh = new THREE.Mesh(g, material);
    mesh.frustumCulled = false;
    mesh.receiveShadow = true;
    scene.add(mesh);
  };

  // Büschel aus vier breiten Halmen
  const blades = new THREE.BufferGeometry(), pos = [];
  for (const [a, x, z, h, bend] of [[0.2, -0.09, 0.02, 1, 0.16], [1.7, 0.08, -0.05, 0.85, -0.14], [2.9, 0.02, 0.1, 0.7, 0.2], [4.2, 0.12, 0.08, 0.92, 0.12]]) {
    const c = Math.cos(a) * 0.045, s = Math.sin(a) * 0.045;
    pos.push(x - c, 0, z - s, x + c, 0, z + s, x + Math.sin(a) * bend, h, z - Math.cos(a) * bend);
  }
  blades.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  blades.setAttribute("normal", new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  layer(blades, 9500, 76, 17, /* glsl */ `
    float tall = kind == 1 ? 0.13 : kind == 2 ? 0.34 : kind == 3 ? 0.44 : kind == 4 ? 0.36 : kind == 6 ? 0.24 : 0.07;
    tall *= (0.65 + 0.7 * seed.z) * show;
    float turn = seed.w * 6.28, wind = sin(uTime * 1.6 + spot.x * 0.3 + spot.y * 0.22) + 0.4 * sin(uTime * 3.7 + spot.x);
    vec3 paintIn = textureLod(uGround, uv, 1.0).rgb;
    show *= kind == 6 ? step(seed.w, 0.45) : 1.0; // in Beeten einzelne Stauden statt Rasen
    vTint = paintIn * mix(0.82, 1.24 + seed.w * 0.14, position.y);
    transformed.xz = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * position.xz * (kind == 1 || kind == 5 ? 1.0 : 1.45) * step(0.001, show);
    transformed.xz += vec2(wind, wind * 0.6) * position.y * tall * 0.13;
    transformed.y = position.y * tall;
    transformed += vec3(spot.x, plantHeight(spot) - 0.01, spot.y);
  `);

  // Blumen: Gänseblümchen im Rasen, Mohn, Butterblumen und Glockenblumen in Wiese und Ackerrand
  const stem = new THREE.PlaneGeometry(0.02, 0.86).translate(0, 0.43, 0).toNonIndexed(), head = blossom();
  const flower = new THREE.BufferGeometry(), join = (name) => new THREE.Float32BufferAttribute([...stem.attributes[name].array, ...head.attributes[name].array], 3);
  flower.setAttribute("position", join("position"));
  flower.setAttribute("normal", new THREE.Float32BufferAttribute(Array.from(flower.attributes.position.array, (_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  layer(flower, 3000, 64, 23, /* glsl */ `
    float patchy = textureLod(uNoise, spot / 47.0, 0.0).g;
    float some = kind == 1 ? 0.3 : kind == 2 ? 0.75 : kind == 3 ? 0.55 : kind == 4 ? 0.06 : kind == 6 ? 1.0 : 0.0;
    show *= step(seed.z, kind == 6 ? 1.0 : some * smoothstep(0.35, 0.7, patchy) * 1.4);
    float tall = kind == 1 ? 0.13 : 0.42 + 0.2 * seed.w, wind = sin(uTime * 1.5 + spot.x * 0.3 + spot.y * 0.22);
    float pick = fract(seed.w * 7.0);
    vec3 petal = kind == 1 ? (pick < 0.6 ? vec3(1.0, 0.97, 0.9) : vec3(1.0, 0.72, 0.1))
      : pick < 0.3 ? vec3(0.8, 0.09, 0.05) : pick < 0.6 ? vec3(1.0, 0.66, 0.08) : pick < 0.8 ? vec3(1.0, 0.95, 0.85) : vec3(0.36, 0.3, 0.78);
int corner = gl_VertexID - 6; // 6 Ecken Stiel, 30 Ecken Blüte, 12 Ecken Mitte
    vTint = corner < 0 ? vec3(0.2, 0.36, 0.09) : corner < 30 ? petal * (0.8 + 0.25 * step(0.03, length(position.xz))) : pick < 0.3 && kind != 1 ? vec3(0.1, 0.06, 0.08) : vec3(1.0, 0.62, 0.05);
    vec3 shape = position;
    shape.xz *= kind == 1 ? 0.62 : 1.0;
    shape.y = position.y > 0.8 ? tall + (position.y - 0.88) : position.y * tall;
    shape.xz += vec2(wind, wind * 0.6) * shape.y * 0.12;
    transformed = shape * show + vec3(spot.x, plantHeight(spot), spot.y);
  `);
}
