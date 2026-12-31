// Schwips: Wer beim Bierpong einen Becher trinken muss, dem ist ein paar Minuten lang schwindelig. Das Bild schwankt und ist leicht doppelt,
// beim Laufen zieht es einen zur Seite. Geschwankt wird nur beim Zeichnen, die Kamera selbst bleibt für Steuerung und Spiele unverändert.
import * as THREE from "three";

const FIRST = 120, MORE = 75, MOST = 300; // so viele Sekunden wirkt der erste Becher, jeder weitere und alles zusammen
const ROLL = 0.075, DRIFT = 0.03; // wie weit das Bild kippt und wandert, in Bogenmaß
const APART = 0.012, GHOST = 0.45; // Abstand des zweiten Bilds in Bildbreiten und wie deutlich es ist

/** Wie betrunken jemand ist: level von 0 bis 1, dizzy solange man etwas davon merkt. */
export function createTipsy() {
  let left = 0, level = 0, clock = 0;
  return {
    get level() { return level; },
    get dizzy() { return level > 0.02; },
    drink() { left = Math.min(MOST, Math.max(left, FIRST - MORE) + MORE); },
    /** Unruhiges Pendeln zwischen -level und level aus zwei Wellen mit eigenem Tempo. */
    sway: (fast, slow) => (Math.sin(clock * fast) + Math.sin(clock * slow + 1.3)) * 0.5 * level,
    update(dt) {
      clock += dt;
      left = Math.max(0, left - dt);
      level += (Math.sqrt(left / MOST) - level) * (1 - Math.exp(-dt * 0.6)); // steigt langsam zu Kopf
    },
  };
}

/** Liefert draw(scene, steady) statt renderer.render. steady: Das Bild kippt nur, damit ein Fadenkreuz weiter stimmt. */
export function addHaze(renderer, camera, tipsy) {
  const size = new THREE.Vector2(), pane = new THREE.Scene(), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const ghost = new THREE.ShaderMaterial({
    uniforms: { map: { value: null }, shift: { value: new THREE.Vector2() }, strength: { value: 0 } }, transparent: true, depthTest: false, depthWrite: false,
    vertexShader: "varying vec2 at; uniform vec2 shift; void main() { at = uv + shift; gl_Position = vec4(position.xy, 0.0, 1.0); }",
    fragmentShader: "varying vec2 at; uniform sampler2D map; uniform float strength; void main() { gl_FragColor = vec4(texture2D(map, at).rgb, strength); }",
  }), { map, shift, strength } = ghost.uniforms;
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), ghost);
  quad.frustumCulled = false;
  pane.add(quad);

  return (scene, steady) => {
    const { level, sway } = tipsy;
    if (!tipsy.dizzy) {
      map.value?.dispose();
      map.value = null;
      return renderer.render(scene, camera);
    }
    const { x, y, z } = camera.rotation, drift = steady ? 0 : DRIFT;
    camera.rotation.set(x + sway(0.9, 0.53) * drift * 0.6, y + sway(0.61, 1.07) * drift, z + sway(0.83, 0.47) * ROLL);
    renderer.render(scene, camera);
    camera.rotation.set(x, y, z);
    camera.updateMatrixWorld();
    // Das fertige Bild noch einmal halb durchsichtig und versetzt darüberlegen
    renderer.getDrawingBufferSize(size);
    if (map.value?.image.width !== size.x || map.value.image.height !== size.y) {
      map.value?.dispose();
      map.value = new THREE.FramebufferTexture(size.x, size.y);
    }
    renderer.copyFramebufferToTexture(map.value);
    shift.value.set(sway(0.7, 1.13) * APART, sway(0.57, 0.91) * APART * 0.5);
    strength.value = GHOST * Math.min(1, level * 1.6);
    renderer.autoClear = false;
    renderer.render(pane, flat);
    renderer.autoClear = true;
  };
}
