// Gemeinsames Gerüst der Minispiele: Kamerafahrt zum Platz, Anzeige, Sprechblase, Kraftbalken und Aufhören.
import * as THREE from "three";

const element = (name) => document.getElementById(`game-${name}`);

/** eye ist die Augenhöhe beim Laufen, lens() stellt den normalen Blickwinkel wieder her. */
export function createStage({ camera, controls, heightAt, eye, lens }) {
  const panel = document.getElementById("game"), bubble = element("say"), help = element("help"), power = element("power"), [fill, mark] = power.children;
  const cross = element("cross"), quit = element("leave"), score = element("score");
  const from = new THREE.Vector3(), stand = new THREE.Vector3(), fromTurn = new THREE.Quaternion(), look = new THREE.Quaternion(), point = new THREE.Vector3();
  let view = null, glide = 0, armed = false, charging = false, charge = 0;

  function leave() {
    if (!view) return;
    const { leave: done } = view;
    view = null;
    panel.hidden = true;
    document.body.classList.remove("game");
    controls.aim(false);
    camera.position.set(stand.x, heightAt(stand.x, stand.z) + eye, stand.z);
    lens();
    done();
  }
  quit.onclick = leave;
  addEventListener("keydown", (e) => {
    if (e.code === "KeyQ" && controls.active()) leave();
  });

  return {
    /**
     * Beginnt ein Minispiel. x, z und up: Platz der Kamera und ihre Höhe über dem Boden, yaw und pitch: Blickrichtung, room: wie weit
     * man davon abweichen kann, fov: Blickwinkel quer und hochkant, charge: Sekunden bis zur vollen Kraft, help: Hilfe für Maus und Touch,
     * cross: Fadenkreuz zeigen, leave: wird beim Aufhören aufgerufen.
     */
    open(options) {
      view = options;
      glide = 0;
      from.copy(camera.position);
      fromTurn.copy(camera.quaternion);
      stand.set(view.x, heightAt(view.x, view.z) + (view.up ?? eye), view.z);
      look.setFromEuler(new THREE.Euler(view.pitch, view.yaw, 0, "YXZ"));
      controls.aim(true);
      quit.innerHTML = controls.touching ? "Aufhören" : "<kbd>Q</kbd> Aufhören";
      help.textContent = view.help[controls.touching ? 1 : 0];
      mark.hidden = true;
      document.body.classList.add("game");
      panel.hidden = false;
    },
    say(text) { bubble.textContent = text; },
    score(html) { score.innerHTML = html; },
    /** Kraftbalken, Hilfe und Fadenkreuz zeigen oder verstecken. */
    aiming(on, hint = on) {
      power.hidden = !on;
      help.hidden = !hint;
      cross.hidden = !on || !view?.cross;
      armed = charging = false;
    },
    forget() { mark.hidden = true; },

    /** Kamera zum Platz führen, danach den Blick in Grenzen halten. */
    watch(dt) {
      const fov = view.fov[camera.aspect < 1 ? 1 : 0];
      if (glide < 1) {
        glide = Math.min(1, glide + dt / 0.8);
        const k = glide * glide * (3 - 2 * glide);
        camera.position.lerpVectors(from, stand, k);
        camera.quaternion.slerpQuaternions(fromTurn, look, k);
        camera.fov += (fov - camera.fov) * k;
      } else {
        const near = (value, middle, r) => middle + Math.max(-r, Math.min(r, value - middle));
        camera.rotation.set(near(camera.rotation.x, view.pitch, view.room[1]), near(camera.rotation.y, view.yaw, view.room[0]), 0);
        camera.fov = fov;
      }
      camera.updateProjectionMatrix();
    },

    /** Kraft holen, solange held gedrückt ist. Liefert beim Loslassen die Kraft von 0 bis 1, sonst null. */
    charge(dt, held) {
      if (glide < 1) return null;
      if (!held) armed = true; // erst loslassen, sonst wirft das E vom Ansprechen gleich mit
      if (held && armed && !charging) [charging, charge] = [true, 0];
      if (!charging) {
        fill.style.width = "0";
        return null;
      }
      const sweep = charge % 2, strength = sweep < 1 ? sweep : 2 - sweep; // steigt und fällt wieder
      fill.style.width = `${strength * 100}%`;
      if (held) {
        charge += dt / view.charge;
        return null;
      }
      mark.hidden = false;
      mark.style.left = `${strength * 100}%`;
      return strength;
    },

    /** Sprechblase rechts neben einen Punkt in der Welt stellen, aside ist der Abstand in Bildhöhen. */
    speak(x, y, z, aside = 0.05) {
      camera.updateMatrixWorld();
      point.set(x, y, z).project(camera);
      bubble.style.left = `${Math.min(innerWidth - bubble.offsetWidth - 12, (point.x / 2 + 0.5) * innerWidth + 24 + innerHeight * aside)}px`;
      bubble.style.top = `${(0.5 - point.y / 2) * innerHeight}px`;
    },
  };
}
