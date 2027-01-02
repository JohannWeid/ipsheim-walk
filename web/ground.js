// Gemalter Boden. Kanten kommen aus Abstandsfeldern und bleiben deshalb auch aus der Nähe scharf.
import * as THREE from "three";
import { withImage } from "./data.js";
import { painted, splitTriangles } from "./style.js";

/** Rechteckpflaster im Läuferverband, ausgerichtet an der Waldstraße. size: Länge und Breite eines Steins, tone: seine Farbe. */
export const PAVERS = /* glsl */ `
  vec3 pavers(vec2 p, vec2 size, vec3 tone, float aa) {
    vec2 q = vec2(dot(p, vec2(0.844, 0.537)), dot(p, vec2(-0.537, 0.844))) / size;
    float row = floor(q.y);
    q.x += 0.5 * mod(row, 2.0);
    float stone = fract(sin(dot(vec2(floor(q.x), row), vec2(12.9, 78.2))) * 43758.5), sharp = 1.0 - smoothstep(0.025, 0.09, aa);
    vec2 edge = (0.5 - abs(fract(q) - 0.5)) * size;
    vec3 col = tone * mix(0.95, 0.86 + 0.17 * stone, sharp);
    return mix(col, tone * 0.62, (1.0 - smoothstep(0.004, 0.012 + aa, min(edge.x, edge.y))) * sharp * 0.7);
  }
  const vec3 PAVER_TONE = vec3(0.61, 0.57, 0.50);
`;

const FIELD_HEAD = /* glsl */ `
  ${PAVERS}
  uniform sampler2D uBase, uA, uB, uC, uD;
  uniform vec4 uExtent;
  vec3 meters(sampler2D map, vec2 uv) { return (texture2D(map, uv).rgb * 255.0 - 128.0) / 30.0; }
  // Kleines Granitpflaster in Segmentbögen: Bahnen von W Metern, darin Reihen von Steinen auf Kreisbögen
  vec3 arcs(vec2 p, float aa) {
    const float W = 1.3, R = 0.92, S = 0.105;
    float lane = floor(p.x / W), f = p.x - (lane + 0.5) * W, v = (p.y + sqrt(R * R - f * f)) / S, row = floor(v);
    float u = asin(f / R) * R / S + 0.5 * mod(row, 2.0), stone = fract(sin(dot(vec3(floor(u), row, lane), vec3(12.9, 78.2, 37.7))) * 43758.5);
    vec2 edge = abs(fract(vec2(u, v)) - 0.5) * S;
    float sharp = 1.0 - smoothstep(0.02, 0.07, aa), joint = smoothstep(S * 0.5 - 0.013 - aa, S * 0.5 - 0.006, max(edge.x, edge.y));
    float band = smoothstep(0.55, 0.95, abs(fract(v / 7.0) - 0.5) * 2.0) * (1.0 - smoothstep(0.05, 0.3, aa)); // die Bögen sieht man auch von weitem
    vec3 col = rgb(224.0, 214.0, 194.0) * mix(0.93, 0.84 + 0.22 * stone, sharp);
    return mix(col, rgb(150.0, 142.0, 124.0), max(joint * sharp * 0.75, band * 0.16));
  }
`;

const PAINT = /* glsl */ `
  vec2 p = vWorld.xz;
  vec2 uv = vec2((p.x - uExtent.x) / (uExtent.z - uExtent.x), 1.0 - (p.y - uExtent.y) / (uExtent.w - uExtent.y));
  vec3 a = meters(uA, uv), b = meters(uB, uv), c3 = texture2D(uC, uv).rgb;
  float far = length(vWorld - cameraPosition);
  float aa = clamp(max(length(dFdx(p)), length(dFdy(p))) * 0.75, 0.015, 3.0);
  float near = 1.0 - smoothstep(25.0, 90.0, far), close = 1.0 - smoothstep(8.0, 30.0, far);
  vec4 n1 = texture2D(uNoise, p / 61.0), n2 = texture2D(uNoise, p / 17.0 + 0.37);
  vec3 stone = texture2D(uPattern, p / 4.0).rgb;
  float wobble = (n2.b - 0.5) * 0.5 + (n2.a - 0.5) * 0.22;

  // Wiese: große und kleine Farbflecken wie mit dem Pinsel gesetzt
  vec3 col = texture2D(uBase, uv).rgb;
  float patchy = n1.g * 0.5 + n1.b * 0.3 + n2.b * 0.2;
  col *= mix(0.86, 1.06, smoothstep(0.42, 0.47, patchy)) * mix(1.0, 1.1, smoothstep(0.6, 0.64, patchy));
  col *= 1.0 + near * 0.12 * (smoothstep(0.62, 0.68, n2.a) - smoothstep(0.36, 0.3, n2.a));

  // Wege, Schotter, Höfe
  float path = b.y + wobble * 0.7;
  col = mix(col, rgb(196.0, 168.0, 122.0) * (0.8 + 0.3 * stone.b), cover(path - 0.22, aa + 0.05));
  col = mix(col, rgb(216.0, 192.0, 148.0) * (0.72 + 0.36 * stone.b), cover(path, aa));
  // Beete: dunkle Erde mit Rand im Rasen
  vec3 lots = meters(uD, uv);
  float bed = lots.y + wobble * 0.3;
  col = mix(col, col * 0.8, cover(bed - 0.12, aa + 0.04));
  col = mix(col, rgb(134.0, 100.0, 72.0) * mix(0.95, 0.66 + 0.5 * stone.b, near), cover(bed, aa));
  // Pflaster auf Plätzen und am Straßenrand, auf den Höfen dahinter der Belag aus dem Luftbild
  float yard = a.z + wobble * 0.4;
  col = mix(col, col * 0.84, cover(yard - 0.3, aa + 0.08) * 0.8);
  float sett = mix(0.93, mix(0.74, 1.08, stone.r), near), slabs = mix(0.96, mix(0.8, 1.05, stone.g), near), grain = mix(0.93, 0.76 + 0.3 * stone.b, near);
  vec3 cobble = mix(rgb(222.0, 210.0, 186.0), rgb(230.0, 219.0, 197.0), smoothstep(0.45, 0.55, n1.b)) * sett;
  vec2 sway = (n2.ba - 0.5) * 2.4 / (uExtent.zw - uExtent.xy); // unruhige statt gestufter Übergänge
  vec2 cells = vec2(textureSize(uD, 0));
  int stuff = int(texelFetch(uD, ivec2((uv + sway) * cells), 0).b * 12.75 + 0.5) % 8;
  bool arched = texelFetch(uD, ivec2(uv * cells), 0).b > 0.6; // ab Nummer 8, siehe ARCHED in tools/surface.py
  // Graues Pflaster (5) und Asphalt (7) liegen auch auf dem Gehsteig und enden scharf: Anteil aus den vier Nachbarn statt Treppen
  vec2 cell = uv * cells - 0.5, f = fract(cell);
  ivec2 o = ivec2(floor(cell));
  vec4 four = floor(vec4(texelFetch(uD, o, 0).b, texelFetch(uD, o + ivec2(1, 0), 0).b, texelFetch(uD, o + ivec2(0, 1), 0).b, texelFetch(uD, o + 1, 0).b) * 12.75 + 0.5);
  vec4 grey = vec4(equal(four, vec4(5.0))), both = grey + vec4(equal(four, vec4(7.0))), part = vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
  bool paver = dot(part, grey) > 0.5, paved = !paver && dot(part, both) > 0.5;
  if (paver) stuff = 5;
  else if (paved) stuff = 7;
  else if (stuff == 5 || stuff == 7) { // verwackelt hineingeraten: der nächste andere Belag
    vec4 rest = part * (1.0 - both);
    float most = max(max(rest.x, rest.y), max(rest.z, rest.w));
    stuff = int(rest.x == most ? four.x : rest.y == most ? four.y : rest.z == most ? four.z : four.w) % 8;
  }
  vec3 court = stuff == 0 || stuff == 7 ? rgb(166.0, 160.0, 154.0) * grain : stuff == 1 ? rgb(196.0, 188.0, 176.0) * slabs
    : stuff == 2 ? rgb(208.0, 182.0, 142.0) * sett : stuff == 3 ? rgb(206.0, 164.0, 142.0) * sett : stuff == 4 ? rgb(200.0, 178.0, 146.0) * grain
    : stuff == 5 ? pavers(p, vec2(0.3, 0.2), PAVER_TONE, aa) : pavers(p, vec2(0.19, 0.17), rgb(178.0, 176.0, 172.0), aa);
  vec3 arc = arched ? arcs(p, aa) * mix(0.95, 1.03, smoothstep(0.42, 0.58, n1.b)) : cobble; // rund um den Marktplatz
  vec3 cobbled = paver ? pavers(p, vec2(0.3, 0.2), PAVER_TONE, aa) : any(equal(four, vec4(7.0))) ? rgb(150.0, 147.0, 147.0) * grain : arc; // Asphalt reicht bis an die Grenze, sonst bliebe ein heller Saum
  cobble = cobbled;
  court *= mix(0.94, 1.04, smoothstep(0.44, 0.56, n1.b));
  cobble = mix(cobble, court, cover(lots.x, aa));
  cobble = mix(cobble, rgb(172.0, 164.0, 154.0) * sett, cover(abs(lots.x) - 0.11, aa) * near); // Steinreihe an der Grundstücksgrenze
  col = mix(col, cobble, cover(yard, aa));
  col = mix(col, rgb(160.0, 154.0, 148.0) * (0.55 + 0.6 * stone.b), cover(b.z + wobble * 0.5, aa));

  // Gehsteig mit Bordstein
  vec3 slab = rgb(232.0, 220.0, 198.0) * mix(0.97, mix(0.8, 1.05, stone.g), near) * mix(0.94, 1.03, smoothstep(0.4, 0.6, n2.g));
  if (arched || paver || any(equal(four, vec4(7.0)))) slab = cobbled;
  col = mix(col, slab, cover(a.y, aa));

  // Fahrbahn mit Flicken, Spuren und heller Rinne
  vec3 tar = mix(rgb(126.0, 127.0, 138.0), rgb(133.0, 133.0, 143.0), smoothstep(0.44, 0.56, n1.b));
  tar = mix(tar, rgb(112.0, 114.0, 127.0), smoothstep(0.7, 0.71, n2.g) * 0.55);
  tar *= mix(0.95, 0.8 + 0.22 * stone.b, near);
  tar = mix(tar, rgb(186.0, 180.0, 170.0) * mix(0.95, mix(0.8, 1.05, stone.g), near), cover(-a.x - 0.3, aa) * cover(a.y - 0.4, 0.05));
  float road = cover(a.x, aa);
  col = mix(col, tar, road);
  float curb = cover(abs(a.x - 0.08) - 0.08, aa) * cover(a.y, 0.12);
  col = mix(col, rgb(246.0, 238.0, 222.0) * (0.9 + 0.1 * stone.b), curb);

  // Wasser mit hellem Ufersaum
  #ifndef DECK
  if (b.x < 0.8) {
    float wave = textureLod(uNoise, p / 9.0 + uTime * vec2(0.012, 0.007), 0.0).b * 0.6 + textureLod(uNoise, p / 5.0 - uTime * vec2(0.01, 0.013), 0.0).b * 0.4;
    vec3 wet = mix(rgb(126.0, 196.0, 198.0), rgb(74.0, 150.0, 178.0), smoothstep(0.0, 1.6, -b.x));
    wet = mix(wet, rgb(214.0, 240.0, 232.0), smoothstep(0.62, 0.64, wave) * 0.75);
    wet = mix(wet, rgb(236.0, 246.0, 234.0), smoothstep(-0.34, -0.26, b.x + (wave - 0.5) * 0.5));
    col = mix(col, col * 0.7, cover(b.x - 0.5, 0.25));
    col = mix(col, wet, cover(b.x, aa));
  }
  #endif

  // weiche Dunkelheit unter Bäumen und an Hauswänden, damit nichts schwebt
  float wall = (c3.r * 255.0 - 128.0) / 30.0;
  col *= mix(vec3(1.0), vec3(0.74, 0.76, 0.84), (1.0 - smoothstep(0.0, 1.1, wall)) * 0.8);
  col *= mix(vec3(1.0), vec3(0.8, 0.84, 0.86), c3.g);
  diffuseColor.rgb = col;
`;

export async function loadImage(name, color) {
  const texture = await withImage(name, (url) => new THREE.TextureLoader().loadAsync(url));
  texture.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  return texture;
}

/** Liest einen Farbkanal eines Abstandsbilds aus, für Laufhöhe und Bewuchs. */
export function readChannels(image, channels) {
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const c = canvas.getContext("2d", { willReadFrequently: true });
  c.drawImage(image, 0, 0);
  const out = channels.map(() => new Uint8Array(image.width * image.height)), rows = 256;
  for (let y = 0; y < image.height; y += rows) {
    const { data } = c.getImageData(0, y, image.width, Math.min(rows, image.height - y));
    channels.forEach((k, n) => { for (let i = k, o = y * image.width; i < data.length; i += 4) out[n][o++] = data[i]; });
  }
  return out;
}

/** Gelände in Kacheln (nah fein, fern grob), Gehsteige, Bordsteine, Striche und Brücken. */
export function addGround(scene, culling, { meta, heights, textures, walks, curbs, dashes, bridges }) {
  const { columns, rows, x0, z0, extent } = meta;
  const uniforms = {
    uBase: { value: textures.base }, uA: { value: textures.a }, uB: { value: textures.b }, uC: { value: textures.c }, uD: { value: textures.d },
    uExtent: { value: new THREE.Vector4(...extent) },
  };
  const soil = painted({}, { uniforms, head: FIELD_HEAD, color: PAINT });
  const deck = painted({ side: THREE.DoubleSide }, { uniforms, head: `#define DECK\n${FIELD_HEAD}`, color: PAINT });

  const normalAt = (r, c, out) => {
    const at = (i, j) => heights[Math.max(0, Math.min(rows - 1, i)) * columns + Math.max(0, Math.min(columns - 1, j))];
    return out.set(at(r, c - 1) - at(r, c + 1), 4, at(r - 1, c) - at(r + 1, c)).normalize();
  };
  const SPAN = 48, normal = new THREE.Vector3(); // Felder je Kachel, 96 m
  function tile(r0, c0, step) {
    const nr = Math.ceil((Math.min(rows - 1, r0 + SPAN) - r0) / step), nc = Math.ceil((Math.min(columns - 1, c0 + SPAN) - c0) / step);
    const pos = [], nor = [], index = [], stride = nc + 3;
    for (let i = -1; i <= nr + 1; i++) for (let j = -1; j <= nc + 1; j++) { // ein Rand hängt als Schürze nach unten
      const r = Math.min(rows - 1, r0 + Math.max(0, Math.min(nr, i)) * step), c = Math.min(columns - 1, c0 + Math.max(0, Math.min(nc, j)) * step);
      const rim = i < 0 || j < 0 || i > nr || j > nc;
      pos.push(x0 + c * 2, heights[r * columns + c] - (rim ? 1.5 : 0), z0 + r * 2);
      nor.push(...normalAt(r, c, normal));
    }
    for (let i = 0; i < nr + 2; i++) for (let j = 0; j < nc + 2; j++) {
      const a = i * stride + j, b = a + 1, d = a + stride, e = d + 1;
      index.push(a, d, b, b, d, e);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
    g.setIndex(index);
    const mesh = new THREE.Mesh(g, soil);
    mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  }
  for (let r = 0; r < rows - 1; r += SPAN) for (let c = 0; c < columns - 1; c += SPAN) {
    const x = x0 + (c + SPAN / 2) * 2, z = z0 + (r + SPAN / 2) * 2;
    culling.add(tile(r, c, 1), x, z, 210);
    culling.add(tile(r, c, 4), x, z, Infinity, 210);
  }

  const pieces = (data, material, size, far, cast) => {
    if (!data.length) return;
    for (const { geometry, x, z } of splitTriangles({ position: [data, 3] }, size)) {
      const mesh = culling.add(new THREE.Mesh(geometry, material), x, z, far);
      mesh.receiveShadow = true;
      mesh.castShadow = cast;
      scene.add(mesh);
    }
  };
  pieces(walks, soil, 80, 260, false);
  pieces(curbs, painted({ side: THREE.DoubleSide }, { color: `diffuseColor.rgb = rgb(222.0, 212.0, 196.0) * (0.85 + 0.15 * texture2D(uPattern, vec2(vWorld.x + vWorld.z, vWorld.y) / 4.0).b);` }), 80, 130, false);
  pieces(dashes, painted({ polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }, {
    color: `diffuseColor.rgb = rgb(244.0, 240.0, 230.0) * mix(0.82, 1.0, smoothstep(0.35, 0.45, texture2D(uNoise, vWorld.xz / 6.0).a));` }), 80, 320, false);
  pieces(bridges, deck, 200, 600, true);
}

/** Echte Hügel, Wälder und Felder rund um das begehbare Gebiet. */
export function addBackdrop(scene, { extent, cell, columns, rows }, heights, texture, inner, trees) {
  const [minX, minZ, maxX, maxZ] = extent, pos = new Float32Array(columns * rows * 3), uv = new Float32Array(columns * rows * 2), index = [];
  const inside = (x, z) => x > inner[0] + 1 && x < inner[2] - 1 && z > inner[1] + 1 && z < inner[3] - 1;
  for (let r = 0; r < rows; r++) for (let c = 0; c < columns; c++) {
    const i = r * columns + c, x = minX + c * cell, z = minZ + r * cell;
    pos.set([x, heights[i] - (inside(x, z) ? 1.2 : 0.02), z], i * 3);
    uv.set([(x - minX) / (maxX - minX), 1 - (z - minZ) / (maxZ - minZ)], i * 2);
    if (r < rows - 1 && c < columns - 1 && !(inside(x, z) && inside(x + cell, z + cell) && inside(x + cell, z) && inside(x, z + cell))) {
      index.push(i, i + columns, i + 1, i + 1, i + columns, i + columns + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  scene.add(new THREE.Mesh(g, painted({ map: texture }, {
    color: `float patchy = texture2D(uNoise, vWorld.xz / 61.0).g * 0.5 + texture2D(uNoise, vWorld.xz / 61.0).b * 0.5;
            diffuseColor.rgb *= mix(0.88, 1.06, smoothstep(0.42, 0.48, patchy));` })));

  // dahinter sanfte Hügelketten im Dunst
  for (const [radius, height, color, seed] of [[1900, 95, 0xa9b98c, 1], [2350, 165, 0xb9bfa6, 5]]) {
    const n = 180, p = [], idx = [];
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * Math.PI * 2;
      const h = height * (0.55 + 0.25 * Math.sin(a * 3 + seed) + 0.16 * Math.sin(a * 7 + seed * 2) + 0.08 * Math.sin(a * 17 + seed * 3));
      p.push(Math.cos(a) * radius, h, Math.sin(a) * radius, Math.cos(a) * (radius - 520), -30, Math.sin(a) * (radius - 520));
      if (i < n) idx.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
    }
    const hill = new THREE.BufferGeometry();
    hill.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
    hill.setIndex(idx);
    hill.computeVertexNormals();
    const mesh = new THREE.Mesh(hill, new THREE.MeshLambertMaterial({ color, side: THREE.DoubleSide }));
    mesh.position.set((minX + maxX) / 2, 0, (minZ + maxZ) / 2);
    scene.add(mesh);
  }

  const blob = new THREE.IcosahedronGeometry(1, 1), size = 500, cells = new Map();
  blob.computeVertexNormals();
  for (let i = 0; i < trees.length; i += 5) {
    const key = `${Math.floor(trees[i] / size)},${Math.floor(trees[i + 2] / size)}`;
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push(i);
  }
  const material = new THREE.MeshLambertMaterial({ flatShading: true }), m = new THREE.Matrix4(), tint = new THREE.Color();
  for (const list of cells.values()) {
    const mesh = new THREE.InstancedMesh(blob, material, list.length);
    list.forEach((i, n) => {
      const [x, y, z, h, r] = trees.subarray(i, i + 5), wild = Math.abs(Math.sin(x * 12.9 + z * 78.2)) % 1;
      mesh.setMatrixAt(n, m.makeScale(r, h * 0.52, r).setPosition(x, y + h * 0.5, z));
      mesh.setColorAt(n, tint.setHSL(0.22 + wild * 0.07, 0.34 + wild * 0.1, 0.33 + ((wild * 7) % 1) * 0.1));
    });
    mesh.computeBoundingSphere();
    scene.add(mesh);
  }
}
