// Musik der Party: ein kleiner Synthesizer im Browser, keine Tondateien. Stück selbst ausgedacht, nur der Anlauf vor dem Drop zitiert
// die Toccata von Bach. Läuft nur, solange update() aufgerufen wird, und gibt den Takt für Licht und Tanz vor.
const BPM = 124, STEP = 60 / BPM / 4; // Sekunden je Sechzehntel
const AHEAD = 0.13; // so weit im Voraus werden Töne bestellt
const LOUD = 0.3;
const BASS = [33, 29, 26, 28], CHORDS = [[57, 60, 64], [57, 60, 65], [57, 62, 65], [56, 59, 64]]; // a-Moll, F, d-Moll, E: je ein Takt
const TUNE = [
  76, 0, 0, 72, 0, 0, 71, 0, 69, 0, 0, 71, 0, 0, 72, 0, 77, 0, 0, 72, 0, 0, 69, 0, 72, 0, 0, 0, 71, 0, 69, 0,
  74, 0, 0, 77, 0, 0, 76, 0, 74, 0, 0, 72, 0, 0, 71, 0, 71, 0, 0, 68, 0, 0, 71, 0, 76, 0, 74, 0, 72, 0, 71, 0,
];
const TOCCATA = [88, 86, 88, 0, 0, 0, 0, 0, 86, 84, 83, 81, 80, 0, 81, 0];
const hertz = (note) => 440 * 2 ** ((note - 69) / 12);

/**
 * update(dt, on, mode) in jedem Bild: on = Ton an oder Pause, mode: groove, rise (Anlauf, ein Takt), drop oder stop (Stille). Danach steht in
 * beat die Zeit in Schlägen. Ohne Ton (stumm, nicht erlaubt) läuft der Takt trotzdem. pour(0 bis 1) lässt es plätschern, ohne Wert ist es
 * still, ding(gut) meldet Erfolg oder Fehler.
 */
export function createMusic() {
  let ctx = null, out = null, band = null, hiss = null, flow = null, step = 0, due = 0, last = "groove", wanted = false, muted = false;

  function build() {
    const Audio = window.AudioContext ?? window.webkitAudioContext;
    if (!Audio) return;
    ctx = new Audio();
    out = ctx.createGain();
    out.gain.value = muted ? 0 : LOUD;
    out.connect(ctx.createDynamicsCompressor()).connect(ctx.destination);
    band = ctx.createGain(); // alles, was der DJ spielt
    band.connect(out);
    hiss = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const data = hiss.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    const water = ctx.createBufferSource(), tone = ctx.createBiquadFilter();
    flow = { gain: ctx.createGain(), tone };
    flow.gain.gain.value = 0;
    Object.assign(tone, { type: "bandpass" }).Q.value = 2.5;
    Object.assign(water, { buffer: hiss, loop: true }).connect(tone).connect(flow.gain).connect(out);
    water.start();
  }
  /** Ton mit weichem Ende. cut: Tiefpass, slide: Endfrequenz. */
  function tone(at, frequency, length, { type = "sawtooth", gain = 0.2, cut = 0, slide = 0, to = band } = {}) {
    const source = ctx.createOscillator(), volume = ctx.createGain();
    source.type = type;
    source.frequency.setValueAtTime(frequency, at);
    if (slide) source.frequency.exponentialRampToValueAtTime(slide, at + length);
    volume.gain.setValueAtTime(gain, at);
    volume.gain.exponentialRampToValueAtTime(0.001, at + length);
    if (cut) {
      const filter = ctx.createBiquadFilter();
      filter.frequency.value = cut;
      source.connect(filter).connect(volume);
    } else source.connect(volume);
    volume.connect(to);
    source.start(at);
    source.stop(at + length + 0.02);
  }
  function noise(at, length, frequency, gain, type = "highpass") {
    const source = ctx.createBufferSource(), filter = ctx.createBiquadFilter(), volume = ctx.createGain();
    source.buffer = hiss;
    Object.assign(filter, { type }).frequency.value = frequency;
    volume.gain.setValueAtTime(gain, at);
    volume.gain.exponentialRampToValueAtTime(0.001, at + length);
    source.connect(filter).connect(volume).connect(band);
    source.start(at, Math.random() * 0.5, length + 0.02);
  }
  function play(i, at, mode) {
    const bar = Math.floor(i / 16) % 4, s = i % 16, drop = mode === "drop";
    if (mode === "stop") return;
    if (mode === "rise") { // Trommelwirbel, immer dichter, darüber die Orgel
      if (s % (s < 8 ? 2 : 1) === 0) noise(at, 0.09, 1400, 0.12 + s * 0.02, "bandpass");
      if (TOCCATA[s]) for (const down of [0, 12, 24]) tone(at, hertz(TOCCATA[s] - down), s === 2 ? 0.7 : 0.22, { type: "square", gain: 0.07, cut: 3200 });
      return;
    }
    if (s % 4 === 0) {
      tone(at, 165, 0.2, { type: "sine", gain: drop ? 1 : 0.85, slide: 42 });
      noise(at, 0.02, 2500, 0.12);
    }
    if (s % 4 === 2) noise(at, 0.06, 8000, 0.16);
    if (s % 8 === 4) noise(at, 0.14, 1700, 0.34, "bandpass");
    if (s % 4 !== 0) tone(at, hertz(BASS[bar] + (s % 8 === 6 ? 12 : 0)), 0.13, { gain: 0.34, cut: drop ? 900 : 420 });
    if (s % 8 === 3 || s % 8 === 6) for (const note of CHORDS[bar]) tone(at, hertz(note), 0.16, { type: "square", gain: drop ? 0.07 : 0.04, cut: 1500 });
    const note = TUNE[i % 64];
    if (note && (drop || Math.floor(i / 64) % 2)) for (const cents of [0.997, 1.003]) tone(at, hertz(note) * cents, 0.24, { type: drop ? "sawtooth" : "triangle", gain: drop ? 0.13 : 0.12, cut: drop ? 3800 : 0 });
  }

  const wake = () => wanted && ctx?.state === "suspended" && ctx.resume(); // iPhone: Ton nur nach Berührung
  for (const type of ["pointerup", "keydown"]) addEventListener(type, wake);

  return {
    beat: 0,
    get muted() { return muted; },
    toggle() {
      muted = !muted;
      if (ctx) out.gain.setTargetAtTime(muted ? 0 : LOUD, ctx.currentTime, 0.03);
    },
    update(dt, on, mode) {
      if (on && !ctx) build();
      if (ctx && on !== wanted) ctx[on ? "resume" : "suspend"]();
      wanted = on;
      if (!on) return;
      if (mode !== last) {
        if (mode !== "groove" || last === "stop") step = Math.ceil(step / 64) * 64; // neuer Abschnitt, neuer Takt
        if (mode === "stop" && ctx?.state === "running") { // der Plattenteller bleibt stehen
          band.gain.setTargetAtTime(0, ctx.currentTime, 0.05);
          tone(ctx.currentTime, 520, 0.8, { gain: 0.25, cut: 1200, slide: 28, to: out });
        } else if (ctx) band.gain.setTargetAtTime(1, ctx.currentTime, 0.02);
        this.beat = step / 4;
        last = mode;
      }
      if (ctx?.state !== "running") {
        this.beat += dt / (4 * STEP);
        step = Math.ceil(this.beat * 4);
        due = 0;
        return;
      }
      const now = ctx.currentTime;
      if (due < now) due = now + 0.02;
      for (; due < now + AHEAD; due += STEP) play(step++, due, mode);
      this.beat = Math.max(0, (step - (due - now) / STEP) / 4);
    },
    pour(full) {
      if (!ctx) return;
      flow.gain.gain.setTargetAtTime(full === undefined ? 0 : 0.5, ctx.currentTime, 0.03);
      if (full !== undefined) flow.tone.frequency.setTargetAtTime(500 + full * full * 1900, ctx.currentTime, 0.03); // je voller, desto heller
    },
    ding(good) {
      if (ctx?.state !== "running") return;
      const at = ctx.currentTime;
      if (good) [88, 95].forEach((note, i) => tone(at + i * 0.07, hertz(note), 0.3, { type: "sine", gain: 0.35, to: out }));
      else [50, 45].forEach((note, i) => tone(at + i * 0.12, hertz(note), 0.2, { type: "square", gain: 0.16, cut: 900, to: out }));
    },
  };
}
