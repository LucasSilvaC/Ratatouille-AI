// Trilha do pitch: lofi com sotaque francês (acordeão musette, violão "pompe" de jazz manouche,
// Rhodes, contrabaixo e bateria com swing), sintetizada na hora com Web Audio. Sem arquivos.
// 120 BPM: um tempo = 0,5 s, então todo corte de cena (2,5; 5; 12; 15; 19; 24; 27; 36) cai no tempo.
(function () {
  const BPM = 120, T = 60 / BPM, DUR = 40, SR = 48000, SWING = 0.62;
  const CORTES = [2.5, 5, 12, 15, 19, 24, 27, 36];
  const FIM = 36; // fechamento: só acordeão e Rhodes
  const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);
  // Ré menor cigano: Dm6 · Dm6 · Gm6 · A7 (um compasso = 2 s)
  const ACORDES = [[50, 53, 57, 59], [50, 53, 57, 59], [55, 58, 62, 64], [57, 61, 64, 67]];
  const BAIXO = [[38, 45], [38, 45], [43, 50], [45, 40]];
  // Frase do acordeão em 4 compassos: [tempo, nota, duração em tempos]
  const FRASE = [[0, 69, 1.5], [1.5, 65, 0.5], [2, 64, 0.5], [2.5, 65, 0.5], [3, 69, 1],
    [4, 74, 1.5], [5.5, 73, 0.5], [6, 74, 0.5], [7, 76, 1],
    [8, 77, 1], [9, 76, 0.5], [9.5, 74, 0.5], [10, 70, 1], [11, 67, 1],
    [12, 69, 0.5], [12.5, 70, 0.5], [13, 73, 1], [14, 76, 1], [15, 79, 0.5], [15.5, 77, 0.5]];

  function ruido(ctx, seg) {
    const b = ctx.createBuffer(1, Math.ceil(seg * ctx.sampleRate), ctx.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return b;
  }
  function env(g, t, a, pico, dec, fim = 0.0001) {
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(pico, t + a);
    g.gain.exponentialRampToValueAtTime(fim, t + a + dec);
  }

  function compor(ctx) {
    const master = ctx.createGain(); master.gain.value = 0.75;
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -18; comp.ratio.value = 3;
    const lofi = ctx.createBiquadFilter(); lofi.type = "lowpass"; lofi.frequency.value = 5200; lofi.Q.value = 0.3;
    master.connect(lofi).connect(comp).connect(ctx.destination);
    // fade geral
    master.gain.setValueAtTime(0.0001, 0); master.gain.exponentialRampToValueAtTime(0.75, 0.6);
    master.gain.setValueAtTime(0.75, DUR - 1.2); master.gain.exponentialRampToValueAtTime(0.0001, DUR);
    const RUIDO = ruido(ctx, 2);

    const fonteRuido = (t, dur, tipo, freq, q, pico, a, dec, dest = master) => {
      const s = ctx.createBufferSource(); s.buffer = RUIDO;
      const f = ctx.createBiquadFilter(); f.type = tipo; f.frequency.value = freq; f.Q.value = q;
      const g = ctx.createGain(); env(g, t, a, pico, dec);
      s.connect(f).connect(g).connect(dest); s.start(t, Math.random()); s.stop(t + a + dec + 0.05);
      return f;
    };
    const kick = (t, v = 1) => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.setValueAtTime(115, t); o.frequency.exponentialRampToValueAtTime(42, t + 0.12);
      env(g, t, 0.004, 0.9 * v, 0.3); o.connect(g).connect(master); o.start(t); o.stop(t + 0.4);
    };
    const caixa = (t, v = 1) => {
      fonteRuido(t, 0, "bandpass", 1900, 0.7, 0.32 * v, 0.003, 0.17);
      const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = 185;
      env(g, t, 0.003, 0.18 * v, 0.08); o.connect(g).connect(master); o.start(t); o.stop(t + 0.15);
    };
    const chimbal = (t, v = 1) => fonteRuido(t, 0, "highpass", 7500, 0.5, 0.09 * v, 0.002, 0.045);
    const prato = (t) => fonteRuido(t, 0, "highpass", 5000, 0.4, 0.22, 0.005, 1.6);
    const subida = (t) => { // "whoosh" que antecede o corte
      const f = fonteRuido(t - 0.45, 0, "bandpass", 600, 1.2, 0.12, 0.42, 0.06);
      f.frequency.setValueAtTime(500, t - 0.45); f.frequency.exponentialRampToValueAtTime(6000, t);
    };
    const rhodes = (t, notas, dur, v = 1) => notas.forEach((m) => {
      [1, 2].forEach((mult, k) => {
        const o = ctx.createOscillator(), g = ctx.createGain(); o.type = "sine";
        o.frequency.value = hz(m) * mult; o.detune.value = (Math.random() - 0.5) * 8;
        env(g, t, 0.01, (k ? 0.025 : 0.07) * v, dur * (k ? 0.35 : 1));
        o.connect(g).connect(master); o.start(t); o.stop(t + dur + 0.1);
      });
    });
    const pompe = (t, notas, v = 1) => notas.forEach((m) => { // batida seca do violão manouche
      const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
      o.type = "sawtooth"; o.frequency.value = hz(m + 12); f.type = "bandpass"; f.frequency.value = 1400; f.Q.value = 1.4;
      env(g, t, 0.003, 0.05 * v, 0.11); o.connect(f).connect(g).connect(master); o.start(t); o.stop(t + 0.2);
    });
    const baixo = (t, m, dur) => {
      const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
      o.type = "triangle"; o.frequency.value = hz(m); f.type = "lowpass"; f.frequency.value = 700;
      env(g, t, 0.01, 0.38, dur); o.connect(f).connect(g).connect(master); o.start(t); o.stop(t + dur + 0.1);
    };
    const acordeao = (t, m, dur, v = 1) => { // musette: três palhetas levemente desafinadas + vibrato
      const f = ctx.createBiquadFilter(), g = ctx.createGain(); f.type = "lowpass"; f.frequency.value = 2600;
      const vib = ctx.createOscillator(), vg = ctx.createGain(); vib.frequency.value = 5.6; vg.gain.value = 9;
      vib.connect(vg); vib.start(t); vib.stop(t + dur + 0.2);
      [[-7, "sawtooth", 1], [7, "sawtooth", 1], [16, "square", 0.45]].forEach(([cents, tipo, nivel]) => {
        const o = ctx.createOscillator(), og = ctx.createGain(); o.type = tipo; o.frequency.value = hz(m);
        o.detune.value = cents; vg.connect(o.detune); og.gain.value = nivel;
        o.connect(og).connect(f); o.start(t); o.stop(t + dur + 0.2);
      });
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.06 * v, t + 0.035);
      g.gain.setValueAtTime(0.06 * v, t + Math.max(0.05, dur - 0.06)); g.gain.exponentialRampToValueAtTime(0.0001, t + dur + 0.12);
      f.connect(g).connect(master);
    };

    // chiado de vinil
    const vin = ctx.createBufferSource(); vin.buffer = RUIDO; vin.loop = true;
    const vf = ctx.createBiquadFilter(); vf.type = "bandpass"; vf.frequency.value = 3000; vf.Q.value = 0.4;
    const vg = ctx.createGain(); vg.gain.value = 0.012; vin.connect(vf).connect(vg).connect(master); vin.start(0); vin.stop(DUR);
    for (let t = 0; t < DUR; t += 0.05 + Math.random() * 0.35) fonteRuido(t, 0, "highpass", 3000, 0.5, 0.03 * Math.random(), 0.001, 0.008);

    const compassos = DUR / (4 * T);
    for (let c = 0; c < compassos; c++) {
      const t0 = c * 4 * T, ac = ACORDES[c % 4], bx = BAIXO[c % 4];
      const final = t0 >= FIM, intro = t0 < 2;
      if (!final) rhodes(t0, ac, 4 * T * 0.95, intro ? 1.3 : 1);
      for (let b = 0; b < 4; b++) {
        const tb = t0 + b * T;
        if (tb >= FIM || tb < 2.5) continue;
        baixo(tb, bx[b % 2 ? 1 : 0] + (b === 3 ? 2 : 0), T * 0.85);
        if (b % 2 === 0) kick(tb); else caixa(tb);
        if (b === 2 && c % 2) kick(tb + T * SWING, 0.6);
        pompe(tb, ac, b % 2 ? 1.2 : 0.7);
        chimbal(tb, 0.8); chimbal(tb + T * SWING, 0.55);
      }
    }
    // acordeão: frase no perfil e na equipe; uma oitava acima no catálogo, semana e refeição; de volta na troca
    const tocaFrase = (inicio, ate, oitava) => FRASE.forEach(([b, m, d]) => {
      const t = inicio + b * T; if (t < ate) acordeao(t, m + oitava, d * T * 0.95);
    });
    tocaFrase(6, 12, 0); tocaFrase(12, 15, 0); tocaFrase(16, 27, 12); tocaFrase(28, FIM, 0);
    // cortes: whoosh antes, prato no corte
    // o bumbo extra só entra se o corte não cair num tempo que já tem bumbo (evita pico acima de 1)
    CORTES.forEach((t) => { subida(t); prato(t); if (Math.round(t / T) % 2) kick(t, 1.1); });
    // final: acorde aberto de Ré menor no acordeão + Rhodes
    [62, 65, 69, 74].forEach((m, i) => acordeao(FIM + i * 0.12, m, 3.0 - i * 0.12, 0.8));
    rhodes(FIM, [38, 50, 53, 57, 59, 64], 3.4, 1.2);
  }

  async function renderizar() {
    const ctx = new OfflineAudioContext(2, DUR * SR, SR);
    compor(ctx);
    return ctx.startRendering();
  }

  // Player ao vivo: acompanha o relógio da página (play, pausa, R e setas).
  let ac = null, buf = null, fonte = null, desde = 0, offset = 0;
  const pronto = renderizar().then((b) => (buf = b));
  function parar() { if (fonte) { try { fonte.stop(); } catch (_) {} fonte = null; } }
  function sincronizar(t, tocando) {
    if (!buf) return;
    if (!ac) { ac = new AudioContext(); }
    if (!tocando || t >= DUR) { parar(); return; }
    if (ac.state !== "running") { ac.resume().catch(() => {}); return; }
    const atual = fonte ? offset + (ac.currentTime - desde) : -1;
    if (!fonte || Math.abs(atual - t) > 0.15) {
      parar(); fonte = ac.createBufferSource(); fonte.buffer = buf; fonte.connect(ac.destination);
      offset = t; desde = ac.currentTime; fonte.start(0, t);
    }
  }
  window.Musica = { renderizar, pronto, sincronizar, DUR };
})();
