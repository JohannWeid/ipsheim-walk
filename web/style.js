// Gemeinsamer Look: Farben, Licht, Himmel, gemalte Muster und kleine Shader-Bausteine.
import * as THREE from "three";

export const SUN = new THREE.Vector3(-0.58, 0.66, 0.5).normalize(); // später Nachmittag, Sonne im Südwesten
export const HORIZON = new THREE.Color(0xf3e2c6);
export const time = { value: 0 }; // Sekunden, für Wasser, Wolken und Wind

/** Zufall mit festem Startwert, damit jedes Laden gleich aussieht. */
export function randomizer(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Kachelbares Wertrauschen, je Kanal feiner: 8, 16, 32 und 64 Stützstellen. */
function makeNoise(size = 256) {
  const data = new Uint8Array(size * size * 4), random = randomizer(7);
  [8, 16, 32, 64].forEach((cells, channel) => {
    const grid = Float32Array.from({ length: cells * cells }, random), step = size / cells;
    const at = (i, j) => grid[((j + cells) % cells) * cells + ((i + cells) % cells)];
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const i = Math.floor(x / step), j = Math.floor(y / step);
      let fx = x / step - i, fy = y / step - j;
      fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
      const v = (at(i, j) * (1 - fx) + at(i + 1, j) * fx) * (1 - fy) + (at(i, j + 1) * (1 - fx) + at(i + 1, j + 1) * fx) * fy;
      data[(y * size + x) * 4 + channel] = v * 255;
    }
  });
  const texture = new THREE.DataTexture(data, size, size);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

/** Belagsmuster auf 4 x 4 m: rot = Pflaster, grün = Gehwegplatten, blau = Körnung für Asphalt und Kies. */
function makePattern(size = 1024) {
  const random = randomizer(21), layers = [];
  const layer = (draw) => {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = size;
    const c = canvas.getContext("2d", { willReadFrequently: true });
    draw(c);
    layers.push(c.getImageData(0, 0, size, size).data);
  };
  const stones = (rows, longest, shortest, gap, round) => (c) => {
    c.fillStyle = "rgb(120,120,120)";
    c.fillRect(0, 0, size, size);
    const h = size / rows;
    for (let r = 0; r < rows; r++) {
      const shift = random() * size;
      for (let x = 0; x < size;) {
        let w = h * (shortest + random() * (longest - shortest));
        if (size - x - w < h * shortest) w = size - x;
        const tone = 188 + random() * 67;
        c.fillStyle = `rgb(${tone},${tone},${tone})`;
        for (const wrap of [0, -size]) {
          c.beginPath();
          c.roundRect(((x + shift) % size) + wrap + gap / 2, r * h + gap / 2, w - gap, h - gap, round);
          c.fill();
        }
        x += w;
      }
    }
  };
  layer(stones(18, 1.6, 0.9, 7, 12));
  layer(stones(9, 1.9, 1.1, 5, 4));
  layer((c) => {
    c.fillStyle = "rgb(200,200,200)";
    c.fillRect(0, 0, size, size);
    for (let i = 0; i < 9000; i++) {
      const tone = random() < 0.5 ? 150 + random() * 40 : 220 + random() * 35, r = 1 + random() * 2.6;
      c.fillStyle = `rgb(${tone},${tone},${tone})`;
      c.fillRect(random() * size, random() * size, r * 1.6, r);
    }
  });
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const c = canvas.getContext("2d"), image = c.createImageData(size, size);
  for (let i = 0; i < size * size * 4; i += 4) {
    for (let k = 0; k < 3; k++) image.data[i + k] = layers[k][i];
    image.data[i + 3] = 255;
  }
  c.putImageData(image, 0, 0);
  const texture = new THREE.CanvasTexture(canvas);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.anisotropy = 4;
  return texture;
}

export const noise = makeNoise(), pattern = makePattern();

/** Hilfsfunktionen für alle Shader. */
export const GLSL = /* glsl */ `
  uniform sampler2D uNoise, uPattern;
  uniform float uTime;
  varying vec3 vWorld;
  vec3 rgb(float r, float g, float b) { return pow(vec3(r, g, b) / 255.0, vec3(2.2)); }
  float cover(float d, float aa) { return 1.0 - smoothstep(-aa, aa, d); }
`;

/** Lambert-Material, dessen Farbe ein eigenes Shader-Stück bestimmt (setzt diffuseColor.rgb, kennt vWorld). */
export function painted(options, { uniforms = {}, vertexHead = "", vertex = "", head = "", color }) {
  const material = new THREE.MeshLambertMaterial(options);
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uNoise: { value: noise }, uPattern: { value: pattern }, uTime: time }, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>\nvarying vec3 vWorld;\n${vertexHead}`)
      .replace("#include <begin_vertex>", `#include <begin_vertex>\n${vertex}`)
      .replace("#include <project_vertex>", `#include <project_vertex>
        vec4 paintedWorld = vec4(transformed, 1.0);
        #ifdef USE_INSTANCING
          paintedWorld = instanceMatrix * paintedWorld;
        #endif
        vWorld = (modelMatrix * paintedWorld).xyz;`);
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", `#include <common>\n${GLSL}\n${head}`)
      .replace("#include <color_fragment>", `#include <color_fragment>\n${color}`);
  };
  material.customProgramCacheKey = () => color + vertex + head;
  return material;
}

/** Wind: Pflanzen schwanken oben stärker als unten. amount in Metern je Meter Höhe. */
export const sway = (amount) => /* glsl */ `
  {
    vec3 root = vec3(0.0);
    #ifdef USE_INSTANCING
      root = instanceMatrix[3].xyz;
    #endif
    float bend = max(transformed.y, 0.0) * ${amount.toFixed(4)};
    transformed.x += sin(uTime * 1.3 + root.x * 0.35 + root.z * 0.21) * bend;
    transformed.z += sin(uTime * 1.7 + root.x * 0.17 + root.z * 0.4) * bend * 0.7;
  }
`;

// Weiche Schattenkante aus 3 x 3 gewichteten Abfragen (three.js nimmt sonst 17) und Auslaufen am Rand der Schattenkarte
THREE.ShaderChunk.shadowmap_pars_fragment = THREE.ShaderChunk.shadowmap_pars_fragment.replace(
  /#else[^\n]*\s+shadow = texture2DCompare\( shadowMap, shadowCoord\.xy, shadowCoord\.z \);/,
  `#else
    vec2 cell = shadowCoord.xy * shadowMapSize, corner = floor(cell), part = cell - corner, unit = 1.0 / shadowMapSize;
    vec2 at = (corner + 0.5) * unit;
    vec2 w0 = 0.5 * (1.0 - part) * (1.0 - part), w2 = 0.5 * part * part, w1 = 1.0 - w0 - w2;
    #define LIT(i, j) texture2DCompare(shadowMap, at + unit * vec2(i, j), shadowCoord.z)
    shadow = w0.y * (w0.x * LIT(-1.0, -1.0) + w1.x * LIT(0.0, -1.0) + w2.x * LIT(1.0, -1.0))
      + w1.y * (w0.x * LIT(-1.0, 0.0) + w1.x * LIT(0.0, 0.0) + w2.x * LIT(1.0, 0.0))
      + w2.y * (w0.x * LIT(-1.0, 1.0) + w1.x * LIT(0.0, 1.0) + w2.x * LIT(1.0, 1.0));
    vec2 rim = abs(shadowCoord.xy - 0.5) * 2.0;
    shadow = mix(shadow, 1.0, smoothstep(0.75, 0.96, max(rim.x, rim.y)));`,
);

// Streiflicht läuft aus: Auf Flächen, die die Sonne nur streift, würde die Schattenkarte sonst Streifen und Fransen zeigen
THREE.ShaderChunk.lights_lambert_pars_fragment = THREE.ShaderChunk.lights_lambert_pars_fragment.replace(
  /float dotNL = ([^;]+);/,
  "float dotNL = $1; dotNL *= smoothstep(0.05, 0.32, dotNL);",
);

/** Weicher dunkler Fleck unter etwas, das sich viel bewegt: Die Schattenkarte wird unterwegs nur selten neu gerechnet. */
export function blob(width, length, round = false) {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 128;
  const c = canvas.getContext("2d");
  c.fillRect(0, 0, 64, 128);
  c.fillStyle = c.shadowColor = "#fff";
  c.shadowBlur = 14;
  c.beginPath();
  if (round) c.ellipse(32, 64, 15, 40, 0, 0, 6.3);
  else c.rect(11, 12, 42, 104);
  c.fill();
  const material = new THREE.MeshBasicMaterial({
    color: 0x2c2646, alphaMap: new THREE.CanvasTexture(canvas), transparent: true, opacity: 0.5, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, length).rotateX(-Math.PI / 2).translate(0, 0.05, 0), material);
  mesh.frustumCulled = false;
  return mesh;
}

const REACH = 72; // Meter um den Spieler, in denen Schatten gerechnet werden

/** Himmel, Sonne und Dunst. Liefert update(position), das Schatten und Himmel mitführt. */
export function addAtmosphere(scene, renderer) {
  scene.background = HORIZON;
  scene.fog = new THREE.Fog(HORIZON, 90, 2300);
  scene.add(new THREE.HemisphereLight(0xcbcdf2, 0xdcb896, 1.95));
  const sun = new THREE.DirectionalLight(0xffdca4, 2.85);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -REACH, right: REACH, top: REACH, bottom: -REACH, near: 1, far: 420 });
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.12;
  scene.add(sun, sun.target);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.BasicShadowMap;
  renderer.shadowMap.autoUpdate = false; // die Sonne steht still, neu gerechnet wird nur beim Laufen

  const dome = new THREE.Mesh(new THREE.SphereGeometry(2800, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { uNoise: { value: noise }, uTime: time, uSun: { value: SUN }, uHorizon: { value: HORIZON } },
    vertexShader: `varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D uNoise; uniform float uTime; uniform vec3 uSun, uHorizon; varying vec3 vDir;
      vec3 rgb(float r, float g, float b) { return pow(vec3(r, g, b) / 255.0, vec3(2.2)); }
      void main() {
        vec3 d = normalize(vDir);
        float up = max(d.y, 0.0);
        vec3 sky = mix(uHorizon, rgb(168.0, 212.0, 222.0), smoothstep(0.0, 0.2, up));
        sky = mix(sky, rgb(92.0, 164.0, 208.0), smoothstep(0.15, 0.75, up));
        float s = max(dot(d, uSun), 0.0);
        sky += rgb(255.0, 206.0, 130.0) * (0.28 * pow(s, 10.0) + 0.5 * pow(s, 90.0));
        sky = mix(sky, vec3(1.0, 0.95, 0.8), smoothstep(0.9988, 0.9992, s));
        // flache Wolken aus zwei Tönen
        vec2 p = d.xz / (up + 0.16) * 0.055 + uTime * vec2(0.00045, 0.0002);
        float n = texture2D(uNoise, p).r * 0.55 + texture2D(uNoise, p * 2.3 + 0.3).g * 0.3 + texture2D(uNoise, p * 4.1).b * 0.15;
        float lit = texture2D(uNoise, p + uSun.xz * 0.012).r * 0.55 + texture2D(uNoise, (p + uSun.xz * 0.012) * 2.3 + 0.3).g * 0.3 + 0.075;
        float cloud = smoothstep(0.56, 0.585, n) * smoothstep(0.03, 0.16, up);
        vec3 tint = mix(rgb(255.0, 250.0, 238.0), rgb(222.0, 216.0, 222.0), smoothstep(0.55, 0.6, lit));
        gl_FragColor = vec4(mix(sky, tint, cloud * 0.92), 1.0);
        #include <colorspace_fragment>
      }`,
  }));
  dome.renderOrder = 1; // zuletzt, damit nur sichtbarer Himmel gerechnet wird
  dome.frustumCulled = false;
  scene.add(dome);

  const shadowAt = new THREE.Vector3(Infinity, 0, 0);
  return (position) => {
    dome.position.copy(position);
    dome.updateMatrixWorld();
    if (Math.hypot(position.x - shadowAt.x, position.z - shadowAt.z) < 10) return;
    shadowAt.copy(position);
    const texel = (2 * REACH) / 2048; // auf Schattenpunkte einrasten, sonst flimmern die Kanten
    sun.target.position.set(Math.round(position.x / texel) * texel, Math.round(position.y), Math.round(position.z / texel) * texel);
    sun.position.copy(sun.target.position).addScaledVector(SUN, 200);
    sun.updateMatrixWorld();
    sun.target.updateMatrixWorld();
    renderer.shadowMap.needsUpdate = true;
  };
}

/**
 * Viele gleiche Dinge, von denen nur die in der Nähe gezeichnet werden: ein einziger Zeichenauftrag je Sorte.
 * Das Material sollte mit grow(range) gebaut sein, dann wachsen die Dinge am Rand sanft aus dem Boden.
 */
export class Swarm {
  constructor(scene, geometry, material, range, { shadow = false, tinted = false } = {}) {
    Object.assign(this, { scene, geometry, material, range, shadow, tinted, items: [], cells: new Map(), matrices: [], colors: [] });
  }
  add(matrix, color) {
    const e = matrix.elements, key = `${Math.floor(e[12] / 40)},${Math.floor(e[14] / 40)}`, id = this.matrices.length;
    if (!this.cells.has(key)) this.cells.set(key, []);
    this.cells.get(key).push(id);
    this.matrices.push(Float32Array.from(e));
    if (this.tinted) this.colors.push(color.toArray());
    return id;
  }
  /** Nimmt ein Ding heraus, place stellt es woanders wieder hin. */
  remove(id) {
    const e = this.matrices[id], cell = this.cells.get(`${Math.floor(e[12] / 40)},${Math.floor(e[14] / 40)}`);
    cell.splice(cell.indexOf(id), 1);
    this.x = undefined; // beim nächsten update neu zusammenstellen
  }
  place(id, matrix) {
    const e = this.matrices[id];
    e.set(matrix.elements); // erst runden, dann die Zelle bestimmen, sonst findet remove sie an der Grenze nicht wieder
    const key = `${Math.floor(e[12] / 40)},${Math.floor(e[14] / 40)}`;
    if (!this.cells.has(key)) this.cells.set(key, []);
    this.cells.get(key).push(id);
    this.x = undefined;
  }
  allocate(size) {
    if (this.mesh) {
      this.scene.remove(this.mesh);
      this.mesh.dispose();
    }
    this.mesh = new THREE.InstancedMesh(this.geometry, this.material, size);
    if (this.tinted) this.mesh.setColorAt(0, new THREE.Color());
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = this.shadow;
    this.mesh.receiveShadow = true;
    this.scene.add(this.mesh);
    this.mesh.updateMatrixWorld();
  }
  update(x, z) {
    const slack = Math.min(14, this.range * 0.15);
    if (!this.matrices.length || Math.hypot(x - this.x, z - this.z) < slack) return;
    this.x = x;
    this.z = z;
    const reach = this.range + slack, near = [];
    for (let i = Math.floor((x - reach) / 40); i <= Math.floor((x + reach) / 40); i++)
      for (let j = Math.floor((z - reach) / 40); j <= Math.floor((z + reach) / 40); j++)
        for (const id of this.cells.get(`${i},${j}`) ?? []) {
          const e = this.matrices[id];
          if (Math.hypot(e[12] - x, e[14] - z) < reach) near.push(id);
        }
    if (!this.mesh || near.length > this.mesh.instanceMatrix.count) this.allocate(Math.min(this.matrices.length, Math.max(16, Math.ceil(near.length * 1.4))));
    const { mesh } = this;
    near.forEach((id, n) => {
      mesh.instanceMatrix.array.set(this.matrices[id], n * 16);
      if (this.tinted) mesh.instanceColor.array.set(this.colors[id], n * 3);
    });
    mesh.count = near.length;
    mesh.visible = near.length > 0;
    for (const [buffer, width] of [[mesh.instanceMatrix, 16], [mesh.instanceColor, 3]]) {
      if (!buffer) continue;
      buffer.clearUpdateRanges();
      buffer.addUpdateRange(0, near.length * width);
      buffer.needsUpdate = true;
    }
  }
}

/** Shader-Stück: Instanzen wachsen am Rand der Sichtweite sanft auf. */
export const grow = (range) => /* glsl */ `
  #ifdef USE_INSTANCING
    transformed *= 1.0 - smoothstep(${(range * 0.8).toFixed(1)}, ${(range * 0.97).toFixed(1)}, distance(instanceMatrix[3].xz, cameraPosition.xz));
  #endif
`;

/** Schaltet Dinge je nach Entfernung an und aus. */
export class Culling {
  constructor() { this.items = []; }
  add(object, x, z, far, near = 0) {
    this.items.push({ object, x, z, far, near });
    return object;
  }
  update(x, z) {
    if (Math.hypot(x - this.x, z - this.z) < 4) return;
    this.x = x;
    this.z = z;
    for (const item of this.items) {
      const d = Math.hypot(x - item.x, z - item.z);
      item.object.visible = d < item.far && d >= item.near;
    }
  }
}

/** Zerlegt Dreiecke in Felder von size Metern, damit nur Sichtbares gezeichnet wird. attributes: {name: [Feld, Breite]}. */
export function splitTriangles(attributes, size) {
  const position = attributes.position[0], cells = new Map();
  for (let i = 0; i < position.length; i += 9) {
    const key = `${Math.floor((position[i] + position[i + 3] + position[i + 6]) / 3 / size)},${Math.floor((position[i + 2] + position[i + 5] + position[i + 8]) / 3 / size)}`;
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push(i / 9);
  }
  return [...cells].map(([key, list]) => {
    const geometry = new THREE.BufferGeometry();
    for (const [name, [data, width, normalized]] of Object.entries(attributes)) {
      const out = new data.constructor(list.length * 3 * width);
      list.forEach((t, n) => out.set(data.subarray(t * 3 * width, (t + 1) * 3 * width), n * 3 * width));
      geometry.setAttribute(name, new THREE.BufferAttribute(out, width, normalized));
    }
    geometry.computeVertexNormals();
    const [i, j] = key.split(",").map(Number);
    return { geometry, x: (i + 0.5) * size, z: (j + 0.5) * size };
  });
}
