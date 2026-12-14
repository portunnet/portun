// Voz del técnico hacia el equipo: micrófono → AudioEncoder (Opus, WebCodecs) → tramas para la sesión.
// La voz del usuario del equipo llega por el mismo canal que el sonido remoto (AudioPlayer).
// Se envía en estéreo a 48 kHz, el mismo formato que manda el programa de escritorio.
const RATES = [8000, 12000, 16000, 24000, 48000];
const CHANNELS = 2;

export class VoiceSender {
  private stream: MediaStream | null = null;
  private ctx: AudioContext | null = null;
  private node: ScriptProcessorNode | null = null;
  private enc: AudioEncoder | null = null;
  private ts = 0;
  /** tramas enviadas (para el diagnóstico) */
  sent = 0;

  /** el navegador puede grabar el micrófono y codificar Opus */
  static supported() {
    return !!navigator.mediaDevices?.getUserMedia && typeof AudioEncoder !== 'undefined' && typeof AudioData !== 'undefined';
  }

  /** Llamar DENTRO del toque del técnico: en iPhone el audio solo arranca con un gesto.
   *  Abre el contexto de audio y pide el micrófono; aún no envía nada. */
  async prepare(): Promise<void> {
    this.stop();
    // el contexto se crea y se reanuda antes de cualquier await, todavía dentro del gesto
    let ctx: AudioContext;
    try { ctx = new AudioContext({ sampleRate: 48000, latencyHint: 'interactive' }); }
    catch { ctx = new AudioContext({ latencyHint: 'interactive' }); }
    this.ctx = ctx;
    const resumed = ctx.resume();
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    await resumed;
    if (!RATES.includes(ctx.sampleRate)) { this.stop(); throw new Error(`frecuencia de audio no compatible (${ctx.sampleRate} Hz)`); }
  }

  get ready() { return !!this.ctx && !!this.stream; }

  /** empieza a mandar la voz (cuando el usuario del equipo aceptó la llamada) */
  async start(format: (rate: number, ch: number) => void, send: (d: Uint8Array) => void): Promise<void> {
    const ctx = this.ctx, stream = this.stream;
    if (!ctx || !stream) throw new Error('el micrófono no está listo');
    if (ctx.state !== 'running') await ctx.resume().catch(() => {});
    const rate = ctx.sampleRate;
    const cfg: AudioEncoderConfig = { codec: 'opus', sampleRate: rate, numberOfChannels: CHANNELS, bitrate: 64000 };
    const ok = await AudioEncoder.isConfigSupported(cfg).then((r) => !!r.supported).catch(() => false);
    if (!ok) throw new Error('el navegador no puede codificar Opus');
    this.enc = new AudioEncoder({
      output: (chunk) => { const b = new Uint8Array(chunk.byteLength); chunk.copyTo(b); this.sent++; send(b); },
      error: (e) => console.error('voz', e),
    });
    this.enc.configure(cfg);
    format(rate, CHANNELS);
    const src = ctx.createMediaStreamSource(stream);
    // ScriptProcessor: anticuado pero disponible en todos los navegadores y sin cargar otro script (CSP)
    const node = ctx.createScriptProcessor(1024, 1, 1);
    node.onaudioprocess = (e) => {
      const enc = this.enc;
      if (!enc || enc.state !== 'configured') return;
      const mono = e.inputBuffer.getChannelData(0);
      const n = mono.length;
      // el mismo sonido en los dos canales (planar: primero el izquierdo, luego el derecho)
      const pcm = new Float32Array(n * CHANNELS);
      for (let i = 0; i < n; i++) { const v = Math.max(-1, Math.min(1, mono[i])); for (let c = 0; c < CHANNELS; c++) pcm[c * n + i] = v; }
      const data = new AudioData({ format: 'f32-planar', sampleRate: rate, numberOfFrames: n, numberOfChannels: CHANNELS, timestamp: this.ts, data: pcm });
      this.ts += Math.round((n / rate) * 1e6);
      enc.encode(data);
      data.close();
    };
    // la voz del celular llega baja por los altavoces del equipo: se comprime y se sube (sin saturar)
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -30; comp.knee.value = 10; comp.ratio.value = 6; comp.attack.value = 0.003; comp.release.value = 0.2;
    const gain = ctx.createGain(); gain.gain.value = 3;
    src.connect(comp).connect(gain).connect(node);
    // la salida va a un nodo mudo: sin conectarla, algunos navegadores no llaman a onaudioprocess
    const mute = ctx.createGain(); mute.gain.value = 0;
    node.connect(mute).connect(ctx.destination);
    this.node = node;
  }

  get active() { return !!this.enc; }

  stop() {
    if (this.node) { this.node.onaudioprocess = null; this.node.disconnect(); this.node = null; }
    try { if (this.enc && this.enc.state !== 'closed') this.enc.close(); } catch { /* ya cerrado */ }
    this.enc = null;
    this.stream?.getTracks().forEach((t) => t.stop()); this.stream = null;
    void this.ctx?.close(); this.ctx = null;
    this.ts = 0; this.sent = 0;
  }
}
