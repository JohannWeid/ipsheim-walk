// Baut aus web/ den Ordner dist/ zum Hochladen: node tools/publish.mjs
// Die Kartendaten stecken dort gepackt und verschlüsselt (AES-GCM) in einer Datei, web/data.js öffnet sie mit dem Passwort.
// Das Passwort wird nirgends gespeichert. Ein neues Passwort heißt: neu bauen und alles neu hochladen.
import { createHash, pbkdf2Sync, randomBytes, webcrypto } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline/promises";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const ITERATIONS = 600000, SHORTEST = 8;
const root = join(dirname(fileURLToPath(import.meta.url)), ".."), web = join(root, "web"), dist = join(root, "dist"), data = join(web, "data");

function fail(text) {
  console.error(text);
  process.exit(1);
}

if (!existsSync(join(data, "meta.json"))) fail('web/data fehlt. Erst "python tools/build.py" ausführen.');
const prompt = createInterface({ input: process.stdin, output: process.stdout });
const password = (await prompt.question(`Passwort für deine Freunde (mindestens ${SHORTEST} Zeichen): `)).trim().normalize("NFC");
prompt.close();
if (password.length < SHORTEST) fail("Das ist zu kurz, es wurde nichts gebaut.");

// Paket: Länge des Verzeichnisses, Verzeichnis [Name, Größe], dann die Dateien am Stück
const names = readdirSync(data).sort(), contents = names.map((name) => readFileSync(join(data, name)));
const list = Buffer.from(JSON.stringify(names.map((name, i) => [name, contents[i].length]))), head = Buffer.alloc(4);
head.writeUInt32LE(list.length);
const zipped = gzipSync(Buffer.concat([head, list, ...contents]), { level: 9 });

const salt = randomBytes(16), iv = randomBytes(12), checkIv = randomBytes(12);
const key = await webcrypto.subtle.importKey("raw", pbkdf2Sync(password, salt, ITERATIONS, 32, "sha256"), "AES-GCM", false, ["encrypt"]);
const seal = async (nonce, plain) => Buffer.from(await webcrypto.subtle.encrypt({ name: "AES-GCM", iv: nonce }, key, plain));
const sealed = await seal(iv, zipped), check = await seal(checkIv, Buffer.from("ipsheim"));
// Der Name hängt vom Inhalt ab, sonst nimmt der Browser nach dem nächsten Hochladen noch die alte Datei
const file = `daten-${createHash("sha256").update(sealed).digest("hex").slice(0, 12)}.bin`;
const lock = { file, size: sealed.length, iterations: ITERATIONS, salt, iv, checkIv, check };
for (const name of ["salt", "iv", "checkIv", "check"]) lock[name] = lock[name].toString("base64");

const START = '<script type="module" src="main.js"></script>', HEAD = '<meta charset="utf-8">';
let page = readFileSync(join(web, "index.html"), "utf8");
for (const part of [START, HEAD]) if (page.split(part).length !== 2) fail(`web/index.html: ${part} nicht gefunden.`);
page = page.replace(HEAD, `${HEAD}\n<meta name="robots" content="noindex">`).replace(START, `<script type="application/json" id="lock">${JSON.stringify(lock)}</script>\n${START}`);

mkdirSync(dist, { recursive: true });
for (const name of readdirSync(dist)) if (/^daten-[0-9a-f]{12}\.bin$/.test(name)) rmSync(join(dist, name));
for (const name of readdirSync(web)) if (name.endsWith(".js") || name === "vendor") cpSync(join(web, name), join(dist, name), { recursive: true });
writeFileSync(join(dist, "index.html"), page);
writeFileSync(join(dist, file), sealed);
console.log(`Fertig: Den Inhalt von ${dist} hochladen (Datenpaket ${(sealed.length / 1048576).toFixed(1)} MB). Die Seite braucht https.`);
