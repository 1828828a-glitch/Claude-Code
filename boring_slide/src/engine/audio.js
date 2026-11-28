/* ---- engine/audio.js ----
   音はすべて WebAudio でその場で合成する。音声ファイルは持たない。
     mood(name)        シーンの持続音（和音と空気の音）を入れ替える
     note(midi, o)     ベルのような単音。o.deg を渡すと今の調の音階から選ぶ
     hit(kind, o)      効果音: 'key' 'click' 'tick' 'pop' 'whoosh' 'boom' 'rise' 'chime' 'erase'
     motif(seed)       拍が始まるときの2〜3音
   ブラウザの決まりで、利用者が一度クリックかキーを押すまで鳴らない（unlock）。鳴らせないときは何もしない。 */
(function () {
  'use strict';
  const BS = window.BS;
  const A = (BS.audio = { muted: !!BS.params.mute, unlocked: false, level: 0.8 });
  let ac = null, master, dry, wet, bedBus, fxBus, noiseBuf, bed = null;
  const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
  const now = () => (ac ? ac.currentTime : 0);

  // root は MIDI 番号、chord は root からの半音。cutoff は音のこもり具合、air は風のような雑音の量
  const MOODS = {
    silence: { root: 48, chord: [], cutoff: 300, level: 0, air: 0 },
    office: { root: 48, chord: [], cutoff: 300, level: 0, air: 0.01 },                         // 会議室の空調だけ
    dawn: { root: 50, chord: [0, 7, 14, 16, 21], cutoff: 900, level: 0.16, air: 0.02 },        // 明け方の道
    white: { root: 53, chord: [0, 7, 12, 16, 23], cutoff: 1300, level: 0.15, air: 0.015 },     // 白い並び
    hall: { root: 45, chord: [0, 7, 15, 22], cutoff: 520, level: 0.16, air: 0.03 },            // 青白い廊下
    night: { root: 44, chord: [0, 7, 15, 19], cutoff: 600, level: 0.15, air: 0.02 },           // 夜の工房
    city: { root: 52, chord: [0, 7, 10, 15, 19], cutoff: 1000, level: 0.15, air: 0.02 },       // 夜の街
    neon: { root: 47, chord: [0, 7, 10, 14, 17], cutoff: 1500, level: 0.14, air: 0.012 },      // 青い光の作業場
    sea: { root: 48, chord: [0, 7, 12, 16, 23], cutoff: 760, level: 0.16, air: 0.045 },        // 夕暮れの水辺
    wide: { root: 53, chord: [0, 7, 12, 16, 19, 23], cutoff: 1400, level: 0.17, air: 0.025 },  // 明るい空
  };
  A.MOODS = MOODS;
  let scale = [0, 2, 4, 7, 9], scaleRoot = 62, curMood = 'silence';

  function ensure() {
    if (ac) return true;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return false;
    try { ac = new AC(); } catch (e) { return false; }
    master = ac.createGain(); master.gain.value = 0;
    const comp = ac.createDynamicsCompressor(); comp.threshold.value = -18; comp.ratio.value = 3;
    master.connect(comp); comp.connect(ac.destination);
    dry = ac.createGain(); dry.connect(master);
    // 残響は、減衰する雑音から作ったインパルス応答で
    const conv = ac.createConvolver(), len = Math.floor(ac.sampleRate * 3.2), ir = ac.createBuffer(2, len, ac.sampleRate), rnd = BS.rng(11);
    for (let ch = 0; ch < 2; ch++) {
      const d = ir.getChannelData(ch); let lp = 0;
      for (let i = 0; i < len; i++) { const t = i / len; lp += ((rnd() * 2 - 1) - lp) * (0.2 + 0.7 * (1 - t)); d[i] = lp * Math.pow(1 - t, 2.8); }
    }
    conv.buffer = ir;
    wet = ac.createGain(); wet.gain.value = 0.8; wet.connect(conv); conv.connect(master);
    bedBus = ac.createGain(); bedBus.connect(dry); bedBus.connect(wet);
    fxBus = ac.createGain(); fxBus.connect(dry);
    const send = ac.createGain(); send.gain.value = 0.3; fxBus.connect(send); send.connect(wet);
    noiseBuf = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate);
    const nd = noiseBuf.getChannelData(0); for (let i = 0; i < nd.length; i++) nd[i] = rnd() * 2 - 1;
    return true;
  }
  A.unlock = function () {
    if (BS.params.still || !ensure()) return;
    if (ac.state === 'suspended') ac.resume().catch(() => {});
    if (!A.unlocked) { A.unlocked = true; setMaster(1); A.mood(curMood, 0.1); }
  };
  function setMaster(sec) { if (master) { master.gain.cancelScheduledValues(now()); master.gain.setTargetAtTime(A.muted ? 0 : A.level, now(), Math.max(0.01, sec / 3)); } }
  A.toggle = function () { A.muted = !A.muted; if (!A.muted) A.unlock(); setMaster(0.25); return A.muted; };
  const live = () => ac && A.unlocked && !A.muted;

  A.mood = function (name, fade = 3) {
    const m = MOODS[name]; if (!m) return;
    curMood = name; scaleRoot = m.root + 12;
    scale = m.chord.indexOf(15) >= 0 ? [0, 3, 5, 7, 10] : [0, 2, 4, 7, 9];
    if (!ac || !A.unlocked) return;
    const old = bed, t = now(), out = ac.createGain(), nodes = [];
    out.gain.value = 0; out.connect(bedBus);
    if (m.level > 0) {
      const lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = m.cutoff; lp.connect(out); nodes.push(lp);
      m.chord.forEach((iv, i) => {
        for (const side of [-1, 1]) {
          const o = ac.createOscillator(), g = ac.createGain(), pan = ac.createStereoPanner();
          o.type = i === 0 ? 'triangle' : 'sawtooth'; o.frequency.value = mtof(m.root + iv); o.detune.value = side * (4 + i * 1.5);
          g.gain.value = (m.level / (m.chord.length * 1.4)) * (i === 0 ? 1.5 : 1);
          // 声部ごとにゆっくり膨らんでしぼむ。和音が呼吸しているように聞こえる
          const lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = 0.04 + i * 0.011 + (side > 0 ? 0.006 : 0); lg.gain.value = g.gain.value * 0.45;
          lfo.connect(lg); lg.connect(g.gain); pan.pan.value = side * (0.2 + 0.1 * i);
          o.connect(g); g.connect(pan); pan.connect(lp); o.start(); lfo.start(); nodes.push(o, g, pan, lfo, lg);
        }
      });
    }
    if (m.air > 0) {
      const src = ac.createBufferSource(), bp = ac.createBiquadFilter(), g = ac.createGain();
      src.buffer = noiseBuf; src.loop = true; bp.type = 'bandpass'; bp.frequency.value = 700; bp.Q.value = 0.5; g.gain.value = m.air;
      src.connect(bp); bp.connect(g); g.connect(out); src.start(); nodes.push(src, bp, g);
    }
    out.gain.setTargetAtTime(1, t, fade / 3);
    bed = { out, nodes };
    if (old) {
      old.out.gain.cancelScheduledValues(t); old.out.gain.setTargetAtTime(0, t, fade / 3);
      setTimeout(() => { try { old.nodes.forEach((n) => { if (n.stop) n.stop(); n.disconnect(); }); old.out.disconnect(); } catch (e) {} }, fade * 1000 + 1500);
    }
  };

  A.pitch = (deg, oct = 0) => scaleRoot + scale[((deg % scale.length) + scale.length) % scale.length] + 12 * (Math.floor(deg / scale.length) + oct);
  // FM 合成のベル。{ deg, oct, dur, gain, pan, delay }
  A.note = function (midi, o = {}) {
    if (!live()) return;
    try {
      if (o.deg != null) midi = A.pitch(o.deg, o.oct || 0);
      const t = now() + (o.delay || 0), f = mtof(midi), dur = o.dur || 2.4, gain = o.gain == null ? 0.15 : o.gain;
      const car = ac.createOscillator(), mod = ac.createOscillator(), mg = ac.createGain(), g = ac.createGain(), pan = ac.createStereoPanner();
      car.frequency.value = f; mod.frequency.value = f * 2;
      mg.gain.setValueAtTime(f * 1.4, t); mg.gain.exponentialRampToValueAtTime(1, t + dur * 0.5);
      mod.connect(mg); mg.connect(car.frequency);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      pan.pan.value = o.pan || 0; car.connect(g); g.connect(pan); pan.connect(dry); pan.connect(wet);
      car.start(t); mod.start(t); car.stop(t + dur + 0.1); mod.stop(t + dur + 0.1);
    } catch (e) {}
  };
  A.motif = function (seed) {
    if (!live()) return;
    const r = BS.rng(seed * 7907 + 3), base = r.int(0, 3);
    A.note(0, { deg: base, gain: 0.1, dur: 3, pan: -0.2 });
    A.note(0, { deg: base + r.int(1, 3), gain: 0.07, dur: 3.2, delay: 0.17 + r() * 0.08, pan: 0.2 });
  };
  function noise(t, dur, o) {
    const src = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain();
    src.buffer = noiseBuf; src.loop = true; f.type = o.type || 'bandpass'; f.Q.value = o.q == null ? 1 : o.q;
    f.frequency.setValueAtTime(o.f0, t); if (o.f1) f.frequency.exponentialRampToValueAtTime(o.f1, t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(o.gain, t + (o.attack || 0.008)); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f); f.connect(g); g.connect(o.bus || fxBus); src.start(t, Math.random() * 1.5); src.stop(t + dur + 0.05);
  }
  function tone(t, f0, f1, dur, gain, type, bus) {
    const o = ac.createOscillator(), g = ac.createGain();
    o.type = type || 'sine'; o.frequency.setValueAtTime(f0, t); if (f1) o.frequency.exponentialRampToValueAtTime(f1, t + dur * 0.6);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(bus || fxBus); o.start(t); o.stop(t + dur + 0.05);
  }
  A.hit = function (kind, o = {}) {
    if (!live()) return;
    try {
      const t = now() + (o.delay || 0), k = o.gain == null ? 1 : o.gain;
      if (kind === 'key') { noise(t, 0.035, { f0: 2400 + Math.random() * 1600, q: 2, gain: 0.05 * k }); tone(t, 190 + Math.random() * 50, 0, 0.03, 0.025 * k, 'square'); }
      else if (kind === 'click') { noise(t, 0.02, { f0: 3600, q: 1.2, gain: 0.07 * k }); noise(t + 0.05, 0.02, { f0: 2500, q: 1.2, gain: 0.04 * k }); }
      else if (kind === 'tick') noise(t, 0.025, { f0: 5000, q: 3, gain: 0.04 * k });
      else if (kind === 'pop') tone(t, o.f || 520, (o.f || 520) * 1.6, 0.16, 0.09 * k);
      else if (kind === 'erase') noise(t, 0.18, { f0: 1800, f1: 600, q: 0.8, gain: 0.06 * k });
      else if (kind === 'whoosh') { const d = o.dur || 1.2; noise(t, d, { f0: 260, f1: 3400, q: 0.8, gain: 0.14 * k, attack: d * 0.55, bus: bedBus }); }
      else if (kind === 'boom') { tone(t, o.f || 90, 34, 2.2, 0.45 * k, 'sine', dry); noise(t, 1.3, { type: 'lowpass', f0: 900, f1: 90, q: 0.4, gain: 0.18 * k, bus: bedBus }); }
      else if (kind === 'rise') { const d = o.dur || 2.4; noise(t, d, { f0: 300, f1: 6000, q: 2.4, gain: 0.09 * k, attack: d * 0.9, bus: bedBus }); }
      else if (kind === 'chime') for (let i = 0; i < 5; i++) A.note(0, { deg: i * 2 + (o.deg || 0), oct: 1, gain: 0.04 * k, dur: 2.6, delay: (o.delay || 0) + i * 0.07, pan: i % 2 ? 0.4 : -0.4 });
    } catch (e) {}
  };
  A.typing = function (n, dur, delay = 0) { if (live()) for (let i = 0; i < n; i++) A.hit('key', { delay: delay + (i / n) * dur + Math.random() * 0.02 }); };
  document.addEventListener('visibilitychange', () => { if (!ac) return; if (document.hidden) ac.suspend().catch(() => {}); else if (A.unlocked) ac.resume().catch(() => {}); });
})();
