// Gemeinsames Gerüst der Minispiele: Kamerafahrt zum Platz, Anzeige, Sprechblase, Kraftbalken und Aufhören.
import * as THREE from "three";

const element = (name) => document.getElementById(`game-${name}`), spot = new THREE.Vector3();

/** Stellt eine Sprechblase rechts neben einen Punkt in der Welt, aside ist der Abstand in Bildhöhen. Hinter der Kamera ist sie unsichtbar. */
export function pin(bubble, camera, at, aside) {
  camera.updateMatrixWorld();
  spot.copy(at).project(camera);
  bubble.style.visibility = spot.z < 1 ? "" : "hidden";
  bubble.style.left = `${Math.max(20, Math.min(innerWidth - bubble.offsetWidth - 12, (spot.x / 2 + 0.5) * innerWidth + 24 + innerHeight * aside))}px`;
  bubble.style.top = `${Math.max(12, Math.min(innerHeight - bubble.offsetHeight - 12, (0.5 - spot.y / 2) * innerHeight))}px`;
}

/** eye ist die Augenhöhe beim Laufen, lens() stellt den normalen Blickwinkel wieder her. */
export function createStage({ camera, controls, heightAt, eye, lens }) {
  const panel = document.getElementById("game"), bubble = element("say"), help = element("help"), power = element("power"), [fill, mark] = power.children;
  const cross = element("cross"), curtain = element("curtain"), quit = element("leave"), score = element("score"), sound = element("sound"), choices = element("pick");
  const from = new THREE.Vector3(), stand = new THREE.Vector3(), fromTurn = new THREE.Quaternion(), look = new THREE.Quaternion(), point = new THREE.Vector3();
  let view = null, glide = 0, armed = false, charging = false, charge = 0;

  function leave() {
    if (!view) return;
    const { leave: done, back = stand } = view;
    view = null;
    panel.hidden = true;
    document.body.classList.remove("game", "driving");
    controls.aim(false);
    camera.position.set(back.x, heightAt(back.x, back.z) + eye, back.z);
    if (back.yaw !== undefined) camera.rotation.set(0, back.yaw, 0);
    lens();
    done();
  }
  const tone = (loud) => (sound.innerHTML = `${controls.touching ? "" : "<kbd>T</kbd> "}Musik ${loud ? "aus" : "an"}`);
  quit.onclick = leave;
  sound.onclick = () => tone(view.sound());
  addEventListener("keydown", (e) => {
    if (e.code === "KeyQ" && controls.active()) leave();
    if (e.code === "KeyT" && view?.sound && controls.active()) sound.onclick();
    if (view && !choices.hidden && controls.active()) choices.children[/^(?:Digit|Numpad)([1-9])$/.exec(e.code)?.[1] - 1]?.click();
  });

  return {
    leave,
    /** Kurz dunkel, für Türen und Szenenwechsel. */
    blink: () => curtain.animate([{ opacity: 1 }, { opacity: 1, offset: 0.25 }, { opacity: 0 }], 520),
    /**
     * Beginnt ein Minispiel. x, z und up: Platz der Kamera und ihre Höhe über dem Boden, yaw und pitch: Blickrichtung, room: wie weit
     * man davon abweichen kann, fov: Blickwinkel quer und hochkant, charge: Sekunden bis zur vollen Kraft, help: Hilfe für Maus und Touch,
     * cross: Fadenkreuz zeigen, calm: Tempo des Blicks (1 = wie beim Laufen), low: Hilfe oben und Knopf am unteren Rand, weil das Wichtige unten im Bild liegt, sound: schaltet die Musik um und liefert, ob sie zu hören ist (loud: ist sie es am Anfang), drive: gelenkt wird wie beim Auto (controls.drive) statt zu zielen, leave: wird beim Aufhören aufgerufen, back: wo der Spieler danach steht {x, z, yaw}, sonst dort, wo die Kamera war.
     */
    open(options) {
      view = options;
      glide = 0;
      from.copy(camera.position);
      fromTurn.copy(camera.quaternion);
      stand.set(view.x, heightAt(view.x, view.z) + (view.up ?? eye), view.z);
      look.setFromEuler(new THREE.Euler(view.pitch, view.yaw, 0, "YXZ"));
      controls.aim(!view.drive, view.calm);
      quit.innerHTML = controls.touching ? "Aufhören" : "<kbd>Q</kbd> Aufhören";
      panel.classList.toggle("low", Boolean(view.low));
      sound.hidden = !view.sound;
      if (view.sound) tone(view.loud);
      help.textContent = view.help[controls.touching ? 1 : 0];
      mark.hidden = choices.hidden = true;
      document.body.classList.add("game");
      document.body.classList.toggle("driving", Boolean(view.drive));
      panel.hidden = false;
    },
    /** Mit leerem Text verschwindet die Sprechblase. */
    say(text) {
      bubble.textContent = text;
      bubble.hidden = !text;
    },
    hint(on) { help.hidden = !on; },
    /** Knöpfe zur Auswahl, mit den Ziffern oder durch Antippen. options: [{ name, note }], done bekommt den gewählten Eintrag. */
    choose(options, done) {
      choices.replaceChildren(...options.map((option, i) => {
        const button = document.createElement("button");
        button.innerHTML = `${controls.touching ? "" : `<kbd>${i + 1}</kbd> `}${option.name}<small>${option.note}</small>`;
        button.onclick = () => {
          choices.hidden = true;
          done(option);
        };
        return button;
      }));
      choices.hidden = false;
    },
    /** Für Spiele, die sich vom Fleck bewegen: neuer Platz und neue Blickrichtung der Kamera. */
    carry(x, y, z, yaw, pitch) {
      stand.set(x, y, z);
      Object.assign(view, { yaw, pitch });
      look.setFromEuler(new THREE.Euler(pitch, yaw, 0, "YXZ"));
    },
    score(html) { score.innerHTML = html; },
    /** Kraftbalken, Hilfe und Fadenkreuz zeigen oder verstecken. */
    aiming(on, hint = on) {
      power.hidden = !on;
      help.hidden = !hint;
      cross.hidden = !on || !view?.cross;
      armed = charging = false;
    },
    forget() { mark.hidden = true; },
    /** Balken von Hand stellen (0 bis 1), limit ist der Strich. Ohne Wert verschwindet er. */
    gauge(value, limit) {
      power.hidden = value === undefined;
      fill.style.width = `${(value ?? 0) * 100}%`;
      mark.hidden = limit === undefined;
      if (limit !== undefined) mark.style.left = `${limit * 100}%`;
    },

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
        camera.position.copy(stand);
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
    speak(x, y, z, aside = 0.05) { pin(bubble, camera, point.set(x, y, z), aside); },
    /** Wie speak, für Spiele mit bewegter Kamera: Ist der Punkt nicht im Bild, steht die Sprechblase links oben. */
    call(at, aside = 0.03) {
      camera.updateMatrixWorld();
      point.copy(at).project(camera);
      if (point.z < 1 && Math.abs(point.x) < 0.9 && Math.abs(point.y) < 0.85) return this.speak(at.x, at.y, at.z, aside);
      const tall = Math.tan((camera.fov * Math.PI) / 360) * 4;
      camera.localToWorld(point.set(-0.95 * tall * camera.aspect, 0.55 * tall, -4));
      this.speak(point.x, point.y, point.z, 0);
    },
  };
}
