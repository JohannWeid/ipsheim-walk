// Alle Kartendaten kommen über dieses Modul: beim Entwickeln einzeln aus data/, in der veröffentlichten Fassung (tools/publish.mjs)
// aus einem verschlüsselten Paket, das erst das Passwort öffnet. Ob es das Paket gibt, steht in <script id="lock">.
const lock = JSON.parse(document.getElementById("lock")?.textContent ?? "null");
const STORE = "ipsheim-schluessel";
const files = new Map(); // Inhalt des Pakets, was abgeholt ist, wird vergessen

const decode = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));

/** Aus dem Passwort wird absichtlich langsam ein Schlüssel, damit Durchprobieren sich nicht lohnt. */
async function derive(password) {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(password.trim().normalize("NFC")), "PBKDF2", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: decode(lock.salt), iterations: lock.iterations }, base, 256));
}

/** Prüft den Schlüssel an einer kleinen Probe, bevor das große Paket geladen wird. */
async function tryKey(raw) {
  try {
    const key = await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["decrypt"]);
    await crypto.subtle.decrypt({ name: "AES-GCM", iv: decode(lock.checkIv) }, key, decode(lock.check));
    return key;
  } catch {
    return null;
  }
}

// Der Schlüssel bleibt auf dem Gerät, damit man das Passwort nur einmal eintippt. Im privaten Modus kann das Speichern verboten sein.
function remembered() {
  try { return decode(localStorage.getItem(STORE) ?? ""); } catch { return new Uint8Array(); }
}
function remember(raw) {
  try { localStorage.setItem(STORE, btoa(String.fromCharCode(...raw))); } catch { /* dann eben beim nächsten Mal wieder eintippen */ }
}

function ask(overlay) {
  overlay.innerHTML = `<form class="card"><h1>IpsheimerSchabernack</h1><p><label for="password">Wie heißt das Passwort?</label></p>
    <p><input id="password" type="password" autocomplete="current-password" required> <button>Los</button></p><p id="password-note" role="status"></p></form>`;
  const form = overlay.querySelector("form"), input = form.querySelector("input"), button = form.querySelector("button"), note = form.querySelector("#password-note");
  input.focus();
  return new Promise((resolve) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (button.disabled) return;
      button.disabled = true;
      note.textContent = "Moment …";
      const raw = await derive(input.value), key = await tryKey(raw);
      button.disabled = false;
      if (key) {
        remember(raw);
        input.blur(); // schließt die Tastatur auf dem Handy
        resolve(key);
      } else {
        note.textContent = "Das stimmt leider nicht.";
        input.select();
      }
    });
  });
}

async function download(overlay) {
  const res = await fetch(lock.file);
  if (!res.ok) throw new Error(`${lock.file} fehlt auf dem Server.`);
  const sealed = new Uint8Array(lock.size), reader = res.body.getReader();
  for (let at = 0; ;) {
    const { done, value } = await reader.read();
    if (done) {
      if (at !== lock.size) throw new Error("Das Laden wurde unterbrochen. Bitte die Seite neu laden.");
      return sealed;
    }
    sealed.set(value, at);
    at += value.length;
    overlay.textContent = `Lade Ipsheim … ${Math.floor((at / lock.size) * 100)} %`;
  }
}

/** Fragt in der veröffentlichten Fassung nach dem Passwort und öffnet das Paket. Sonst ist nichts zu tun. */
export async function unlock(overlay) {
  if (!lock) return;
  if (!globalThis.crypto?.subtle) throw new Error("Bitte die Adresse mit https:// öffnen.");
  if (!globalThis.DecompressionStream) throw new Error("Dieser Browser ist zu alt für das Spiel. Bitte aktualisieren.");
  const key = (await tryKey(remembered())) ?? (await ask(overlay));
  overlay.textContent = "Lade Ipsheim …";
  const zipped = await crypto.subtle.decrypt({ name: "AES-GCM", iv: decode(lock.iv) }, key, await download(overlay));
  const pack = await new Response(new Blob([zipped]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const head = new DataView(pack).getUint32(0, true); // Aufbau: Länge des Verzeichnisses, Verzeichnis, Dateien
  let at = 4 + head;
  for (const [name, size] of JSON.parse(new TextDecoder().decode(new Uint8Array(pack, 4, head)))) {
    files.set(name, new Uint8Array(pack, at, size));
    at += size;
  }
  overlay.textContent = "Baue Ipsheim auf …";
}

async function open(name) {
  if (!lock) {
    const res = await fetch(`data/${name}`);
    if (!res.ok) throw new Error(`data/${name} fehlt. Erst "python tools/build.py" ausführen.`);
    return res;
  }
  const bytes = files.get(name);
  if (!bytes) throw new Error(`${name} fehlt im Paket. Erst "node tools/publish.mjs" ausführen.`);
  files.delete(name);
  return new Response(bytes);
}

/** Inhalt einer Datei aus data/: JSON als Objekt, alles andere als ArrayBuffer. */
export async function load(name) {
  const res = await open(name);
  return name.endsWith(".json") ? res.json() : res.arrayBuffer();
}

/** Ruft use(adresse) mit einer Adresse auf, unter der der Browser das Bild aus data/ findet. */
export async function withImage(name, use) {
  if (!lock) return use(`data/${name}`);
  const url = URL.createObjectURL(await (await open(name)).blob());
  try { return await use(url); } finally { URL.revokeObjectURL(url); }
}
