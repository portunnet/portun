import { Session, type Credential, type Endpoints } from './session';
import { FileManager, type Entry, type Transfer } from './files';
import { AudioPlayer } from './audio';
import { VoiceSender } from './voice';
import { Recorder, recPolicy, type RecPolicy } from './recorder';
import { RemoteTerminal, allowNoncedStyles } from './terminal';

allowNoncedStyles();

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const form = $<HTMLFormElement>('connect');
const pwForm = $<HTMLFormElement>('pw');
const status = $<HTMLParagraphElement>('status');
const canvas = $<HTMLCanvasElement>('screen');
const ctx = canvas.getContext('2d')!;
const tools = $<HTMLElement>('tools');

// Parámetros: ?id=…&rs=…&relay=…&key=…&name=… (los pone la consola); si faltan, los últimos usados.
const q = new URLSearchParams(location.search);
const saved = JSON.parse(localStorage.getItem('portun-web') || '{}');
const field = (id: string) => $<HTMLInputElement>(id);
field('rid').value = q.get('id') ?? '';
field('rs').value = q.get('rs') ?? import.meta.env.VITE_DEV_RS ?? `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/id`;
field('relay').value = q.get('relay') ?? import.meta.env.VITE_DEV_RELAY ?? `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/relay`;
field('key').value = q.get('key') ?? saved.key ?? import.meta.env.VITE_DEV_KEY ?? '';
const myName = q.get('name') || 'Técnico (web)';
let autoOpened = false;

let session: Session | null = null;
let restarting = false;
let target: { ep: Endpoints; id: string } | null = null;
const player = new AudioPlayer();
const voice = new VoiceSender();

// ───── grabación de la sesión ─────
const recorder = new Recorder((m) => { toast(m); showRec(); });
let policy: RecPolicy = 'off';
const recBox = () => $<HTMLInputElement>('rec');
function showRec() { $('recdot').hidden = !recorder.active; }
async function startRec() {
  if (recorder.active || !session || !target) return;
  const ok = await recorder.start(canvas, target.id);
  if (ok) session?.send({ misc: { client_record_status: true } });
  showRec();
}
function stopRec() {
  if (!recorder.active) return;
  recorder.stop();
  session?.send({ misc: { client_record_status: false } });
  showRec();
}

function setStatus(t: string, error = false) {
  status.textContent = t;
  status.classList.toggle('error', error);
}

function reset() {
  stopRec();
  if (tsess || rterm) closeTerminal();
  session = null;
  stopRetry();
  wasConnected = false;
  restarting = false;
  $('chat').hidden = true;
  closeFiles();
  player.stop();
  $<HTMLInputElement>('sound').checked = false;
  $<HTMLInputElement>('viewonly').checked = false;
  $<HTMLInputElement>('block').checked = false;
  $('lat').textContent = '';
  canvas.hidden = true;
  resetSide();
  tools.hidden = true;
  pwForm.hidden = true;
  form.hidden = false;
  $('peer').textContent = '';
  if (document.fullscreenElement) void document.exitFullscreen();
  document.body.classList.remove('full', 'menu');
  $('full').setAttribute('aria-pressed', 'false');
  endCall(false);
  closeMenus();
}

// Reconexión: tras un corte (red, reinicio del equipo) se vuelve a entrar con la misma credencial.
let wasConnected = false;
let userHangup = false;
let retry: ReturnType<typeof setTimeout> | null = null;
let retryUntil = 0;

function stopRetry() { if (retry) clearTimeout(retry); retry = null; retryUntil = 0; }


let lastCred: Credential | null = null;
function scheduleReconnect(why: string, seconds: number) {
  const cred = (lastCred = session?.credential ?? lastCred);
  if (!target || !cred?.p1 || userHangup) return false;
  if (!retryUntil) retryUntil = Date.now() + seconds * 1000;
  if (Date.now() > retryUntil) return false;
  const left = Math.max(0, Math.round((retryUntil - Date.now()) / 1000));
  setStatus(`${why} Reconectando… (hasta ${left} s más)`);
  retry = setTimeout(() => startSession(cred), 3000);
  return true;
}

form.addEventListener('submit', (e) => {
  e.preventDefault();
  const id = field('rid').value.replace(/\s+/g, '');
  const ep = { rendezvous: field('rs').value.trim(), relay: field('relay').value.trim(), key: field('key').value.trim() };
  localStorage.setItem('portun-web', JSON.stringify({ rs: ep.rendezvous, relay: ep.relay, key: ep.key }));
  form.hidden = true;
  target = { ep, id };
  userHangup = false;
  wasConnected = false;
  lastCred = null;
  stopRetry();
  startSession(null);
});

function startSession(reuse: Credential | null) {
  if (!target) return;
  const { ep, id } = target;
  closeFiles();
  session = new Session(ep, id, myName, {
    // ya conectado, los avisos de la sesión no tapan la pantalla (salvo durante la reconexión)
    status: (t) => { if (canvas.hidden || retryUntil) setStatus(t); },
    error: (t) => {
      diag('main', 'error', t);
      // durante la reconexión, un intento fallido (equipo aún apagado) solo programa otro
      if (retryUntil && scheduleReconnect('El equipo aún no responde.', 0)) return;
      setStatus(t, true); if (!canvas.hidden || !pwForm.hidden) return; reset(); setStatus(t, true);
    },
    needPassword: (wrong) => {
      stopRetry();
      pwForm.hidden = false;
      $('pwmsg').textContent = wrong ? 'Contraseña incorrecta. Inténtelo de nuevo.' : `Escriba la contraseña del equipo ${id}.`;
      field('pwd').value = '';
      field('pwd').focus();
      setStatus('');
    },
    connected: (i) => {
      stopRetry();
      wasConnected = true;
      pwForm.hidden = true;
      canvas.hidden = false;
      tools.hidden = false;
      setStatus('');
      window.scrollTo(0, 0);   // por si el navegador movió la página al escribir la contraseña
      canvas.width = i.width; canvas.height = i.height;
      $('peer').textContent = `· ${i.hostname}${i.username ? ' (' + i.username + ')' : ' (sin usuario)'}`;
      const mon = $<HTMLSelectElement>('monitor');
      mon.replaceChildren(...i.displays.map((d, n) => new Option(`${n + 1}${d.width ? ` · ${d.width}×${d.height}` : ''}`, String(n))));
      mon.value = String(i.current);
      $('monwrap').hidden = i.displays.length < 2;
      showSide(i, id);
      session?.setQuality($<HTMLSelectElement>('quality').value as 'Best');
      if ($<HTMLInputElement>('sound').checked) session?.setAudio(true);
      if ($<HTMLInputElement>('lockend').checked) session?.lockAfter(true);
      if ($<HTMLInputElement>('block').checked) session?.blockInput(true);
      if (policy === 'always' || recBox().checked) void startRec();
      canvas.focus();
      // ?open=files|terminal (desde la consola): abre «Archivos» o la terminal una vez conectado
      if (!autoOpened) {
        autoOpened = true;
        if (q.get('open') === 'files') openFiles();
        else if (q.get('open') === 'terminal') openTerminal();
      }
    },
    frame: (f) => {
      if (canvas.width !== f.displayWidth || canvas.height !== f.displayHeight) {
        canvas.width = f.displayWidth; canvas.height = f.displayHeight;
        applyView();
      }
      ctx.drawImage(f, 0, 0);
      frames++;
      f.close();
      if (status.textContent) setStatus('');
    },
    clipboard: (t) => copyLocal(t),
    chat: (t) => addChat(t, false),
    audioFormat: (f) => player.format(f),
    audio: (d) => player.push(d),
    voiceCall: (on) => { if (on) void callAccepted(); else endCall(true); },
    display: (n) => { $<HTMLSelectElement>('monitor').value = String(n); markMon(n); },
    delay: (ms) => { $('lat').textContent = `${ms} ms`; $('st-lat').textContent = `${ms} ms`; },
    closed: (r) => {
      diag('main', 'cerrada', r);
      stopRec();   // cada conexión es una grabación: la reconexión empieza otra
      if (wasConnected && scheduleReconnect('Se perdió la conexión.', restarting ? 600 : 60)) return;
      reset(); setStatus('Conexión terminada: ' + r, true);
    },
  }, 'remote', reuse);
  void session.start();
}

pwForm.addEventListener('submit', (e) => {
  e.preventDefault();
  pwForm.hidden = true;
  session?.login(field('pwd').value);
});

$('hangup').addEventListener('click', () => {
  const rid = target?.id, ctxNow = caseCtx;
  userHangup = true; session?.stop(); reset(); setStatus('Desconectado.');
  if (rid && ctxNow) offerClose(rid, ctxNow);
});
$<HTMLInputElement>('lockend').addEventListener('change', (e) => { session?.lockAfter((e.target as HTMLInputElement).checked); });

// ───── reiniciar el equipo remoto ─────
const rdlg = $<HTMLDialogElement>('restartdlg');
$('restart').addEventListener('click', () => rdlg.showModal());
$('rcancel').addEventListener('click', () => rdlg.close());
$('rok').addEventListener('click', () => {
  rdlg.close();
  restarting = true;
  session?.restartRemote();
  setStatus('Reiniciando el equipo remoto… se reconectará solo cuando vuelva.');
});

// ───── chat con el usuario del equipo ─────
const chatBox = $('chat');
const chatLog = $('chatlog');
function addChat(text: string, mine: boolean) {
  const li = document.createElement('li');
  li.className = mine ? 'mine' : 'theirs';
  li.textContent = text;
  chatLog.append(li);
  chatLog.scrollTop = chatLog.scrollHeight;
  if (!mine && chatBox.hidden) { chatBox.hidden = false; toast('Nuevo mensaje del usuario del equipo.'); }
}
// al cerrar el chat se avisa al equipo para que cierre también su ventana de chat
function closeChat() {
  if (chatBox.hidden) return;
  chatBox.hidden = true;
  session?.send({ misc: { portun_chat_closed: true } });
}
$('chatbtn').addEventListener('click', () => {
  if (!chatBox.hidden) return closeChat();
  chatBox.hidden = false;
  $<HTMLInputElement>('chatmsg').focus();
});
$('chatclose').addEventListener('click', () => { closeChat(); canvas.focus(); });
$<HTMLFormElement>('chatform').addEventListener('submit', (e) => {
  e.preventDefault();
  const inp = $<HTMLInputElement>('chatmsg');
  const t = inp.value.trim();
  if (!t || !session) return;
  session.chat(t);
  addChat(t, true);
  inp.value = '';
});
$('cad').addEventListener('click', () => { session?.ctrlAltDel(); canvas.focus(); });
// ───── escribir texto (p. ej. la contraseña en la pantalla de inicio de Windows, donde el portapapeles no llega) ─────
const tdlg = $<HTMLDialogElement>('typedlg');
const ttext = $<HTMLInputElement>('typetext');
function closeType() { ttext.value = ''; ttext.type = 'password'; $<HTMLInputElement>('typeshow').checked = false; tdlg.close(); canvas.focus(); }
$('typebtn').addEventListener('click', () => { if (viewOnly()) return; tdlg.showModal(); ttext.focus(); });
$('tcancel').addEventListener('click', closeType);
tdlg.addEventListener('cancel', (e) => { e.preventDefault(); closeType(); });
$<HTMLInputElement>('typeshow').addEventListener('change', (e) => { ttext.type = (e.target as HTMLInputElement).checked ? 'text' : 'password'; });
$('typeform').addEventListener('submit', async (e) => {
  e.preventDefault();
  const chars = [...ttext.value.replace(/\r?\n/g, '')];
  const enter = $<HTMLInputElement>('typeenter').checked;
  closeType();
  const s = session;
  if (!s || viewOnly()) return;
  // una letra cada 15 ms: la pantalla de inicio de Windows pierde teclas si llegan todas juntas
  for (const ch of chars) { if (session !== s) return; s.key({ seq: ch }, []); await new Promise((r) => setTimeout(r, 15)); }
  if (enter && session === s) s.key({ control: 'Return' }, []);
});
$('refresh').addEventListener('click', () => { session?.refresh(); canvas.focus(); });
$<HTMLSelectElement>('monitor').addEventListener('change', (e) => { const n = Number((e.target as HTMLSelectElement).value); session?.switchDisplay(n); markMon(n); canvas.focus(); });
$<HTMLSelectElement>('quality').addEventListener('change', (e) => { session?.setQuality((e.target as HTMLSelectElement).value as 'Best'); canvas.focus(); });
$<HTMLInputElement>('sound').addEventListener('change', (e) => {
  const on = (e.target as HTMLInputElement).checked;
  if (on) player.unlock(); else player.stop();
  session?.setAudio(on);
  canvas.focus();
});
$<HTMLInputElement>('block').addEventListener('change', (e) => { session?.blockInput((e.target as HTMLInputElement).checked); canvas.focus(); });
const viewOnly = () => $<HTMLInputElement>('viewonly').checked;
const COMBOS: Record<string, () => void> = {
  win: () => session?.key({ control: 'Meta' }, []),
  alttab: () => session?.key({ control: 'Tab' }, ['Alt']),
  winr: () => session?.key({ chr: 'r' }, ['Meta']),
  taskmgr: () => session?.key({ control: 'Escape' }, ['Control', 'Shift']),
  wind: () => session?.key({ chr: 'd' }, ['Meta']),
  winl: () => session?.key({ chr: 'l' }, ['Meta']),
};
$('keys').addEventListener('click', (e) => {
  const k = (e.target as HTMLElement).closest('button')?.dataset.k;
  if (!k || viewOnly()) return;
  COMBOS[k]?.();
  ($('keys') as HTMLDetailsElement).open = false;
  canvas.focus();
});
// Pantalla completa: se oculta la barra y queda solo la pantalla remota. Si el navegador no la permite
// (iPhone), se hace igual dentro de la página.
// En pantalla completa la barra se oculta; el botón ⋯ de la esquina la muestra encima de la pantalla.
function setMenu(open: boolean) { document.body.classList.toggle('menu', open); if (!open) closeMenus(); }
canvas.addEventListener('pointerdown', () => { if (document.body.classList.contains('menu')) setMenu(false); closeMenus(); });
// menús desplegables (Teclas, Más, Acerca de): uno abierto a la vez; se cierran al elegir o al tocar fuera
const dds = [...document.querySelectorAll<HTMLDetailsElement>('details.dd')];
function closeMenus(except?: HTMLDetailsElement) { for (const d of dds) if (d !== except) d.open = false; }
for (const d of dds) d.addEventListener('toggle', () => { if (d.open) closeMenus(d); });
document.addEventListener('click', (e) => {
  const t = e.target as HTMLElement;
  const dd = t.closest('details.dd') as HTMLDetailsElement | null;
  if (!dd) closeMenus();
  else if (t.closest('.menu button')) dd.open = false;
});
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && dds.some((d) => d.open)) { closeMenus(); canvas.focus(); } });
// altura de la barra, para colocar debajo los menús en celulares
new ResizeObserver(() => document.documentElement.style.setProperty('--hh', `${document.querySelector('header')!.getBoundingClientRect().bottom + 4}px`))
  .observe(document.querySelector('header')!);

// ───── llamada de voz con el usuario del equipo ─────
const callbtn = $<HTMLButtonElement>('callbtn');
let callState: 'idle' | 'ringing' | 'on' = 'idle';
let ringTimer: ReturnType<typeof setTimeout> | null = null;
function showCall(st: typeof callState) {
  callState = st;
  callbtn.classList.toggle('ringing', st === 'ringing');
  callbtn.setAttribute('aria-pressed', String(st === 'on'));
  callbtn.title = st === 'on' ? 'Colgar la llamada' : st === 'ringing' ? 'Llamando… (toque para cancelar)' : 'Llamada de voz con el usuario';
  if (ringTimer) { clearTimeout(ringTimer); ringTimer = null; }
}
function endCall(notice: boolean) {
  const was = callState;
  voice.stop();
  showCall('idle');
  if (!$<HTMLInputElement>('sound').checked) player.stop();
  if (notice && was !== 'idle') toast(was === 'ringing' ? 'El usuario no aceptó la llamada.' : 'Llamada terminada.');
}
async function callAccepted() {
  if (!session) return;
  showCall('on');
  toast('Llamada en curso. Toque el teléfono para colgar.');
  if (!voice.ready) { toast('Su voz no se envía (sin micrófono en este navegador): solo oirá al usuario.'); return; }
  try {
    const s = session;
    await voice.start((rate, ch) => s.sendVoiceFormat(rate, ch), (d) => s.sendVoice(d));
    // si en 3 s no salió nada del micrófono, avisarlo en vez de quedarse en silencio
    setTimeout(() => { if (callState === 'on' && voice.active && voice.sent === 0) toast('El micrófono no está enviando sonido. Cuelgue y vuelva a llamar.'); }, 3000);
  } catch (e) {
    toast('No se pudo usar el micrófono: ' + (e instanceof Error ? e.message : String(e)) + '. Solo oirá al usuario.');
  }
}
callbtn.addEventListener('click', async () => {
  if (!session) return;
  if (callState !== 'idle') { const was = callState; session.voiceCall(false); endCall(false); toast(was === 'on' ? 'Llamada terminada.' : 'Llamada cancelada.'); canvas.focus(); return; }
  player.unlock();   // el sonido solo puede empezar tras un toque
  // el micrófono se prepara ya, dentro del toque (en iPhone el audio solo arranca con un gesto);
  // si se niega el permiso, igual se puede oír al usuario
  if (VoiceSender.supported()) {
    try { await voice.prepare(); }
    catch (e) { voice.stop(); toast('Sin micrófono: ' + (e instanceof Error ? e.message : String(e)) + '. Solo oirá al usuario.'); }
  }
  if (!session) { voice.stop(); return; }
  session.voiceCall(true);
  showCall('ringing');
  toast('Llamando… el usuario del equipo debe aceptar.');
  ringTimer = setTimeout(() => { if (callState === 'ringing') { session?.voiceCall(false); endCall(true); } }, 60_000);
});

// ───── captura de pantalla: la imagen actual del equipo, descargada como PNG ─────
$('shot').addEventListener('click', () => {
  if (canvas.hidden) return;
  canvas.toBlob((b) => {
    if (!b) { toast('No se pudo hacer la captura.'); return; }
    const a = document.createElement('a');
    const d = new Date(); const p2 = (n: number) => String(n).padStart(2, '0');
    a.download = `portun-${target?.id ?? 'equipo'}-${d.getFullYear()}${p2(d.getMonth() + 1)}${p2(d.getDate())}-${p2(d.getHours())}${p2(d.getMinutes())}${p2(d.getSeconds())}.png`;
    a.href = URL.createObjectURL(b);
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10_000);
    toast('Captura descargada.');
  }, 'image/png');
});
function setFull(on: boolean) {
  document.body.classList.toggle('full', on);
  $('full').setAttribute('aria-pressed', String(on));
  setMenu(false);
  const d = document as Document & { webkitFullscreenElement?: Element; webkitExitFullscreen?: () => void };
  const el = document.documentElement as HTMLElement & { webkitRequestFullscreen?: () => void };
  const active = document.fullscreenElement ?? d.webkitFullscreenElement;
  try {
    if (on && !active) {
      if (el.requestFullscreen) el.requestFullscreen().catch(() => {});
      else el.webkitRequestFullscreen?.();
    } else if (!on && active) {
      if (document.exitFullscreen) document.exitFullscreen().catch(() => {});
      else d.webkitExitFullscreen?.();
    }
  } catch { /* sin pantalla completa del navegador: queda la de la página */ }
  canvas.focus();
}
$('full').addEventListener('click', () => setFull(!document.body.classList.contains('full')));
$('fsexit').addEventListener('click', () => setFull(false));
$('fsmenu').addEventListener('click', () => setMenu(!document.body.classList.contains('menu')));
$('fskbd').addEventListener('click', () => $('kbd').click());
for (const ev of ['fullscreenchange', 'webkitfullscreenchange']) {
  document.addEventListener(ev, () => {
    const d = document as Document & { webkitFullscreenElement?: Element };
    if (!(document.fullscreenElement ?? d.webkitFullscreenElement) && document.body.classList.contains('full')) setFull(false);
  });
}

// ───── panel lateral: equipo, vista, monitores, acciones y conexión ─────
const side = $<HTMLElement>('side');
const viewport = $<HTMLDivElement>('viewport');
const ui = JSON.parse(localStorage.getItem('portun-web-ui') || '{}') as { side?: boolean; real?: boolean };
const narrow = () => matchMedia('(max-width: 900px), (max-height: 500px)').matches;
// en pantallas anchas el panel empieza abierto (o como lo dejó el técnico); en celulares, cerrado
let sideOpen = ui.side ?? !narrow();
let realSize = !!ui.real;
let frames = 0;
let lastRx = 0;
let statTimer: ReturnType<typeof setInterval> | null = null;
const saveUi = () => localStorage.setItem('portun-web-ui', JSON.stringify({ side: sideOpen, real: realSize }));

function setSide(open: boolean, remember = true) {
  sideOpen = open;
  const show = open && !canvas.hidden;
  side.hidden = !show;
  document.body.classList.toggle('side', show);
  $('sidebtn').setAttribute('aria-pressed', String(show));
  if (remember) saveUi();
}
// «Tamaño real»: un punto remoto por cada punto físico de esta pantalla; «Ajustar»: la imagen entera
function applyView() {
  viewport.classList.toggle('real', realSize);
  $('vfit').setAttribute('aria-pressed', String(!realSize));
  $('vreal').setAttribute('aria-pressed', String(realSize));
  const dpr = window.devicePixelRatio || 1;
  canvas.style.width = realSize ? `${canvas.width / dpr}px` : '';
  canvas.style.height = realSize ? `${canvas.height / dpr}px` : '';
  $('st-res').textContent = canvas.width ? `${canvas.width}×${canvas.height}` : '—';
}
function setReal(on: boolean) { realSize = on; applyView(); saveUi(); canvas.focus(); }

type Info = Parameters<import('./session').SessionEvents['connected']>[0];
function showSide(i: Info, id: string) {
  $('shost').textContent = i.hostname || id;
  $('suser').textContent = i.username ? `Usuario: ${i.username}` : 'Sin usuario con sesión iniciada';
  $('sid').textContent = id.replace(/(\d{3})(?=\d)/g, '$1 ');
  const mons = $('smons');
  mons.replaceChildren(...i.displays.map((d, n) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.n = String(n);
    b.title = `Ver el monitor ${n + 1}`;
    const num = document.createElement('b'); num.textContent = String(n + 1);
    b.append(num);
    if (d.width) { const r = document.createElement('small'); r.textContent = `${d.width}×${d.height}`; b.append(r); }
    b.addEventListener('click', () => { session?.switchDisplay(n); $<HTMLSelectElement>('monitor').value = String(n); markMon(n); canvas.focus(); });
    return b;
  }));
  $('smonwrap').hidden = i.displays.length < 2;
  markMon(i.current);
  $('squickwrap').hidden = i.platform !== 'Windows';
  void loadCases(id);
  setSide(sideOpen, false);
  applyView();
  frames = 0; lastRx = session?.stats.rxBytes ?? 0;
  if (!statTimer) statTimer = setInterval(updateStats, 1000);
}
function markMon(n: number) {
  for (const b of $('smons').querySelectorAll<HTMLButtonElement>('button')) b.setAttribute('aria-pressed', String(b.dataset.n === String(n)));
}
const CODECS: Record<string, string> = { vp09: 'VP9', avc1: 'H.264', av01: 'AV1', vp8: 'VP8' };
function fmtRate(bytesPerSec: number) {
  const bits = bytesPerSec * 8;
  return bits < 1e6 ? `${Math.round(bits / 1e3)} kbit/s` : `${(bits / 1e6).toFixed(1)} Mbit/s`;
}
function updateStats() {
  const st = session?.stats;
  if (!st) return;
  $('st-fps').textContent = String(frames);
  frames = 0;
  // una reconexión empieza el contador desde cero
  const rate = st.rxBytes >= lastRx ? st.rxBytes - lastRx : st.rxBytes;
  lastRx = st.rxBytes;
  $('st-bw').textContent = fmtRate(rate);
  $('st-codec').textContent = CODECS[st.codec.split('.')[0]] ?? (st.codec || '—');
}
function resetSide() {
  if (statTimer) { clearInterval(statTimer); statTimer = null; }
  side.hidden = true;
  document.body.classList.remove('side');
  $('sidebtn').setAttribute('aria-pressed', 'false');
  for (const k of ['st-lat', 'st-fps', 'st-bw', 'st-res', 'st-codec']) $(k).textContent = '—';
  $('smons').replaceChildren();
  caseCtx = null;
  $('scasewrap').hidden = true;
  $('scases').replaceChildren();
}
$('sidebtn').addEventListener('click', () => { setSide(side.hidden); if (side.hidden) canvas.focus(); });
$('sclose').addEventListener('click', () => { setSide(false); canvas.focus(); });
$('vfit').addEventListener('click', () => setReal(false));
$('vreal').addEventListener('click', () => setReal(true));
// las acciones del panel usan los mismos botones de la barra (mismas comprobaciones y avisos)
side.querySelector('.acts')!.addEventListener('click', (e) => {
  const id = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-do]')?.dataset.do;
  if (!id) return;
  if (narrow()) setSide(false);
  $(id).click();
});
side.addEventListener('keydown', (e) => { if (e.key === 'Escape' && narrow()) { setSide(false); canvas.focus(); } });
// en celulares, tocar la pantalla remota cierra el panel
canvas.addEventListener('pointerdown', () => { if (narrow() && !side.hidden) setSide(false, false); });
// al cambiar el zoom o mover la ventana a otro monitor se recalcula el tamaño real
window.addEventListener('resize', () => { if (realSize) applyView(); });


// ───── casos abiertos del equipo y cierre de la atención (datos de la consola) ─────
type WebCase = { id: string; number: number; subject: string; status: string; glpi: number | null; glpiUrl: string | null };
type CaseCtx = { cases: WebCase[]; notify: string; canWrite: boolean };
let caseCtx: CaseCtx | null = null;
async function loadCases(rid: string) {
  if (import.meta.env.DEV) return;
  try {
    const r = await fetch(`/web-caso?rid=${encodeURIComponent(rid)}`, { cache: 'no-store', credentials: 'same-origin' });
    if (!r.ok || target?.id !== rid) return;
    caseCtx = await r.json() as CaseCtx;
  } catch { return; }
  const list = $('scases');
  list.replaceChildren(...caseCtx.cases.map((c) => {
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = `/tickets/${encodeURIComponent(c.id)}`; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = `#${c.number} · ${c.subject}`;
    a.title = 'Abrir el caso en la consola (pestaña nueva)';
    const st = document.createElement('span'); st.textContent = c.status;
    li.append(a, st);
    if (c.glpi) {
      const g = document.createElement(c.glpiUrl ? 'a' : 'span');
      g.textContent = `GLPI #${c.glpi}`;
      if (g instanceof HTMLAnchorElement && c.glpiUrl) { g.href = c.glpiUrl; g.target = '_blank'; g.rel = 'noopener'; g.className = 'glpi'; }
      li.append(g);
    }
    return li;
  }));
  $('snocase').hidden = caseCtx.cases.length > 0;
  $('scasewrap').hidden = false;
}

const cdlg = $<HTMLDialogElement>('closedlg');
let closeRid = '';
function offerClose(rid: string, c: CaseCtx) {
  if (!c.canWrite) return;
  closeRid = rid;
  const sel = $<HTMLSelectElement>('ccase');
  sel.replaceChildren(new Option('Sin caso', ''),
    ...c.cases.map((k) => new Option(`#${k.number} · ${k.subject}${k.glpi ? ` (GLPI #${k.glpi})` : ''}`.slice(0, 90), k.id)),
    new Option('Otro caso de GLPI…', 'glpi'));
  sel.value = c.cases.length === 1 ? c.cases[0].id : '';
  $<HTMLTextAreaElement>('cnote').value = '';
  $<HTMLInputElement>('cglpi').value = '';
  $('cglpiwrap').hidden = true;
  $<HTMLInputElement>('csend').checked = false;
  $<HTMLInputElement>('cto').value = c.notify;
  $('ctowrap').hidden = true;
  showCloseMsg('');
  $<HTMLButtonElement>('cok').disabled = false;
  cdlg.showModal();
  $<HTMLTextAreaElement>('cnote').focus();
}
function showCloseMsg(t: string, kind: '' | 'ok' | 'error' = '') { const m = $('cmsg'); m.textContent = t; m.className = `small ${kind}`; }
$<HTMLSelectElement>('ccase').addEventListener('change', (e) => { $('cglpiwrap').hidden = (e.target as HTMLSelectElement).value !== 'glpi'; });
$<HTMLInputElement>('csend').addEventListener('change', (e) => { $('ctowrap').hidden = !(e.target as HTMLInputElement).checked; });
$('cskip').addEventListener('click', () => cdlg.close());
$<HTMLFormElement>('closeform').addEventListener('submit', async (e) => {
  e.preventDefault();
  const sel = $<HTMLSelectElement>('ccase').value;
  const glpi = $<HTMLInputElement>('cglpi').value.replace(/\D/g, '');
  if (sel === 'glpi' && !glpi) { showCloseMsg('Escriba el número del caso en GLPI.', 'error'); return; }
  const send = $<HTMLInputElement>('csend').checked;
  const body = { rid: closeRid, note: $<HTMLTextAreaElement>('cnote').value, caseId: sel && sel !== 'glpi' ? sel : undefined, glpi: sel === 'glpi' ? glpi : undefined, to: send ? $<HTMLInputElement>('cto').value : undefined };
  const ok = $<HTMLButtonElement>('cok');
  ok.disabled = true; showCloseMsg('Guardando…');
  try {
    const r = await fetch('/web-caso', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({})) as { error?: string; glpi?: number | null; commented?: number | null; sent?: string[] };
    if (!r.ok) { showCloseMsg(j.error ?? 'No se pudo guardar.', 'error'); ok.disabled = false; return; }
    const parts = ['Nota de cierre guardada.'];
    if (j.glpi) parts.push(`Irá como seguimiento al caso GLPI #${j.glpi}.`);
    if (j.commented) parts.push(`Añadida al caso #${j.commented}.`);
    if (j.sent?.length) parts.push(`Resumen enviado a ${j.sent.join(', ')}.`);
    showCloseMsg(parts.join(' '), 'ok');
    setTimeout(() => cdlg.close(), 2500);
  } catch {
    showCloseMsg('Sin conexión con la consola. Inténtelo de nuevo.', 'error'); ok.disabled = false;
  }
});

// ───── inicio rápido: abre herramientas de Windows con Windows+R ─────
$('squick').addEventListener('click', async (e) => {
  const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-run]');
  const s = session;
  if (!b || !s || viewOnly()) return;
  if (narrow()) setSide(false);
  canvas.focus();
  s.key({ chr: 'r' }, ['Meta']);
  await new Promise((r) => setTimeout(r, 700));   // que se abra «Ejecutar»
  for (const ch of b.dataset.run!) { if (session !== s) return; s.key({ seq: ch }, []); await new Promise((r) => setTimeout(r, 15)); }
  if (session === s) s.key({ control: 'Return' }, []);
  toast(`Abriendo «${b.textContent}» en el equipo…`);
});

// ───── ratón ─────
function rel(e: MouseEvent): [number, number] {
  // el lienzo se dibuja con object-fit: contain; descontar las franjas
  const r = canvas.getBoundingClientRect();
  const s = Math.min(r.width / canvas.width, r.height / canvas.height);
  const w = canvas.width * s, h = canvas.height * s;
  const x = (e.clientX - r.left - (r.width - w) / 2) / w;
  const y = (e.clientY - r.top - (r.height - h) / 2) / h;
  return [Math.min(1, Math.max(0, x)), Math.min(1, Math.max(0, y))];
}
const BTN = [1, 4, 2]; // botón del navegador → botón de RustDesk (izq., central, der.)
const mods = (e: MouseEvent | KeyboardEvent) =>
  [e.ctrlKey && 'Control', e.altKey && 'Alt', e.shiftKey && 'Shift', e.metaKey && 'Meta'].filter(Boolean) as string[];
let lastMove = 0;
canvas.addEventListener('mousemove', (e) => {
  const now = performance.now();
  if (now - lastMove < 12) return;
  lastMove = now;
  if (!viewOnly()) session?.mouse(0, 0, ...rel(e));
});
canvas.addEventListener('mousedown', (e) => { canvas.focus(); if (!viewOnly()) session?.mouse(1, BTN[e.button] ?? 1, ...rel(e), mods(e)); e.preventDefault(); });
canvas.addEventListener('mouseup', (e) => { if (!viewOnly()) session?.mouse(2, BTN[e.button] ?? 1, ...rel(e), mods(e)); e.preventDefault(); });
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('wheel', (e) => { if (!viewOnly()) session?.wheel(e.deltaY < 0 ? 1 : -1); e.preventDefault(); }, { passive: false });

// ───── teclado ─────
const SPECIAL: Record<string, string> = {
  Enter: 'Return', Backspace: 'Backspace', Tab: 'Tab', Escape: 'Escape', Delete: 'Delete', Insert: 'Insert',
  Home: 'Home', End: 'End', PageUp: 'PageUp', PageDown: 'PageDown',
  ArrowLeft: 'LeftArrow', ArrowRight: 'RightArrow', ArrowUp: 'UpArrow', ArrowDown: 'DownArrow',
  F1: 'F1', F2: 'F2', F3: 'F3', F4: 'F4', F5: 'F5', F6: 'F6', F7: 'F7', F8: 'F8', F9: 'F9', F10: 'F10', F11: 'F11', F12: 'F12',
  CapsLock: 'CapsLock', ContextMenu: 'Apps', PrintScreen: 'Snapshot', Pause: 'Pause',
};
canvas.addEventListener('keydown', (e) => {
  if (!session || viewOnly()) return;
  if (['Control', 'Alt', 'Shift', 'Meta', 'AltGraph'].includes(e.key)) return;
  if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === 'v') {
    // sin preventDefault: el navegador lanza «paste» con el texto; si no llega, se lee el portapapeles
    pendingPaste = setTimeout(() => { navigator.clipboard.readText().then(pasteRemote, () => pasteRemote(undefined)); }, 400);
    return;
  }
  e.preventDefault();
  const m = mods(e).filter((x) => !(x === 'Shift' && e.key.length === 1 && !e.ctrlKey && !e.altKey));
  if (SPECIAL[e.key]) session.key({ control: SPECIAL[e.key] }, m);
  else if (e.key === ' ' && !e.ctrlKey && !e.altKey) session.key({ control: 'Space' }, m);
  else if (e.key.length === 1 && (e.ctrlKey || e.altKey || e.metaKey) && !e.getModifierState('AltGraph')) session.key({ chr: e.key.toLowerCase() }, m);
  else if (e.key.length === 1) session.key({ seq: e.key }, []);
});
// ───── pantalla táctil (tabletas y celulares) ─────
// Un dedo: tocar = clic, mantener = clic derecho, arrastrar = arrastrar con el botón pulsado. Dos dedos: desplazar.
function relTouch(t: Touch): [number, number] { return rel({ clientX: t.clientX, clientY: t.clientY } as MouseEvent); }
let touchStart: { x: number; y: number; t: number } | null = null;
let dragging = false;
let longPress: ReturnType<typeof setTimeout> | null = null;
let lastTwoY = 0;
canvas.addEventListener('touchstart', (e) => {
  e.preventDefault();
  if (!session || viewOnly()) return;
  if (e.touches.length === 2) { lastTwoY = (e.touches[0].clientY + e.touches[1].clientY) / 2; touchStart = null; if (longPress) clearTimeout(longPress); return; }
  const t = e.touches[0];
  touchStart = { x: t.clientX, y: t.clientY, t: performance.now() };
  dragging = false;
  session.mouse(0, 0, ...relTouch(t));
  longPress = setTimeout(() => {
    if (!touchStart || dragging) return;
    const p = rel({ clientX: touchStart.x, clientY: touchStart.y } as MouseEvent);
    session?.mouse(1, 2, ...p); session?.mouse(2, 2, ...p);
    touchStart = null;
  }, 600);
}, { passive: false });
canvas.addEventListener('touchmove', (e) => {
  e.preventDefault();
  if (!session || viewOnly()) return;
  if (e.touches.length === 2) {
    const y = (e.touches[0].clientY + e.touches[1].clientY) / 2;
    if (Math.abs(y - lastTwoY) > 24) { session.wheel(y > lastTwoY ? 1 : -1); lastTwoY = y; }
    return;
  }
  const t = e.touches[0];
  if (touchStart && !dragging && Math.hypot(t.clientX - touchStart.x, t.clientY - touchStart.y) > 10) {
    dragging = true;
    if (longPress) clearTimeout(longPress);
    session.mouse(1, 1, ...rel({ clientX: touchStart.x, clientY: touchStart.y } as MouseEvent));
  }
  if (dragging) session.mouse(0, 0, ...relTouch(t));
}, { passive: false });
canvas.addEventListener('touchend', (e) => {
  e.preventDefault();
  if (longPress) clearTimeout(longPress);
  if (!session || viewOnly() || !touchStart) { touchStart = null; return; }
  const t = e.changedTouches[0];
  const p = relTouch(t);
  if (dragging) session.mouse(2, 1, ...p);
  else { session.mouse(1, 1, ...p); session.mouse(2, 1, ...p); }
  touchStart = null; dragging = false;
}, { passive: false });

// Teclado en pantalla: un campo invisible recibe lo escrito y lo envía al equipo.
const kbdin = $<HTMLInputElement>('kbdin');
// un espacio de reserva: en Android el borrado no llega como tecla, solo como texto que desaparece
const KBD_SENTINEL = ' ';
$('kbd').addEventListener('click', () => { kbdin.value = KBD_SENTINEL; kbdin.focus(); });
kbdin.addEventListener('input', () => {
  const v = kbdin.value;
  kbdin.value = KBD_SENTINEL;
  if (!session || viewOnly()) return;
  if (v.length < KBD_SENTINEL.length) { session.key({ control: 'Backspace' }, []); return; }
  for (const ch of v.slice(KBD_SENTINEL.length)) session.key(ch === '\n' ? { control: 'Return' } : { seq: ch }, []);
});
kbdin.addEventListener('keydown', (e) => {
  if (!session || viewOnly()) return;
  if (SPECIAL[e.key]) { e.preventDefault(); session.key({ control: SPECIAL[e.key] }, mods(e)); }
});

// ───── portapapeles ─────
// Ctrl+V: primero el texto de este PC pasa al portapapeles remoto y después se pulsa Ctrl+V allí.
let pendingPaste: ReturnType<typeof setTimeout> | null = null;
function pasteRemote(text: string | undefined) {
  if (pendingPaste) { clearTimeout(pendingPaste); pendingPaste = null; }
  if (!session) return;
  if (text) session.setRemoteClipboard(text);
  setTimeout(() => session?.key({ chr: 'v' }, ['Control']), text ? 60 : 0);
}
canvas.addEventListener('paste', (e) => {
  e.preventDefault();
  if (viewOnly()) return;
  pasteRemote(e.clipboardData?.getData('text/plain'));
});
// Lo copiado en el equipo remoto pasa al portapapeles de este PC.
let lastRemote = '';
function copyLocal(text: string) {
  if (!text || text === lastRemote) return;
  lastRemote = text;
  navigator.clipboard.writeText(text).then(
    () => toast('Texto copiado del equipo remoto.'),
    () => toast('El equipo remoto copió texto, pero el navegador no dejó pasarlo al portapapeles.'),
  );
}
const toastEl = document.createElement('div');
toastEl.className = 'toast';
toastEl.setAttribute('role', 'status');
document.body.append(toastEl);
let toastTimer: ReturnType<typeof setTimeout> | undefined;
function toast(t: string) {
  toastEl.textContent = t;
  toastEl.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2500);
}

// ───── archivos ─────
const dlg = $<HTMLDialogElement>('files');
const fstatus = $('fstatus');
let fsess: Session | null = null;
let fm: FileManager | null = null;
const transfers = new Map<number, HTMLLIElement>();
const DIRS = ['Dir', 'DirDrive', 'DirLink'];
const fmtSize = (n: number) => n < 1024 ? `${n} B` : n < 1048576 ? `${(n / 1024).toFixed(1)} KB` : n < 1073741824 ? `${(n / 1048576).toFixed(1)} MB` : `${(n / 1073741824).toFixed(2)} GB`;
const fmtDate = (s: number) => s ? new Date(s * 1000).toLocaleString('es-PE', { dateStyle: 'short', timeStyle: 'short' }) : '';

function openFiles(show = true) {
  if (show && !dlg.open) dlg.showModal();
  if (fsess || !target || !session) return;
  fstatus.textContent = 'Abriendo los archivos del equipo…';
  const s = new Session(target.ep, target.id, myName, {
    status: (t) => { fstatus.textContent = t; },
    error: (t) => { fstatus.textContent = t; },
    needPassword: () => { fstatus.textContent = 'El equipo pidió otra vez la contraseña. Cierre «Archivos», vuelva a conectar y reintente.'; closeFiles(true); },
    connected: () => {}, frame: (f) => f.close(), clipboard: () => {}, display: () => {}, delay: () => {},
    closed: (r) => { fstatus.textContent = 'Conexión de archivos terminada: ' + r; fsess = null; fm = null; },
    ready: () => { fstatus.textContent = ''; },
    file: (m) => fm?.onMessage(m),
  }, 'files', session.credential);
  fsess = s;
  fm = new FileManager(s, {
    dir: (path, entries) => { showDir(path, entries); dropOnDir(path); },
    transfer: (t) => showTransfer(t),
    error: (t) => { fstatus.textContent = t; if (!dlg.open && !pendingDrop) toast(t); dropOnError(); },
  });
  void s.start();
}

function closeFiles(keepDialog = false) {
  fsess?.stop(); fsess = null; fm = null; pendingDrop = null;
  if (!keepDialog && dlg.open) dlg.close();
}

function showDir(path: string, entries: Entry[]) {
  $<HTMLInputElement>('fpath').value = path;
  fstatus.textContent = entries.length ? '' : 'Carpeta vacía.';
  const rows = $('frows');
  const sorted = [...entries].sort((a, b) => Number(DIRS.includes(b.type)) - Number(DIRS.includes(a.type)) || a.name.localeCompare(b.name, 'es'));
  rows.replaceChildren(...sorted.map((e) => {
    const tr = document.createElement('tr');
    const isDir = DIRS.includes(e.type);
    const full = fm!.join(path, e.name);
    const name = document.createElement('td');
    if (isDir) {
      const b = document.createElement('button');
      b.className = 'open'; b.type = 'button';
      b.textContent = (e.type === 'DirDrive' ? '💽 ' : '📁 ') + e.name;
      b.addEventListener('click', () => fm?.list(full));
      name.append(b);
    } else name.textContent = '📄 ' + e.name;
    const size = document.createElement('td'); size.textContent = isDir ? '' : fmtSize(e.size);
    const mod = document.createElement('td'); mod.textContent = fmtDate(e.modified);
    const act = document.createElement('td');
    if (e.type !== 'DirDrive') {
      const d = document.createElement('button');
      d.type = 'button';
      d.textContent = isDir ? 'Descargar .zip' : 'Descargar';
      d.setAttribute('aria-label', `Descargar ${e.name}`);
      d.addEventListener('click', () => fm?.download(full, e.name));
      act.append(d);
    }
    tr.append(name, size, mod, act);
    return tr;
  }));
}

function showTransfer(t: Transfer) {
  let li = transfers.get(t.id);
  if (!li) {
    li = document.createElement('li');
    li.innerHTML = '<span></span><progress max="1" value="0"></progress><button type="button">Cancelar</button>';
    li.querySelector('button')!.addEventListener('click', () => fm?.cancel(t.id));
    transfers.set(t.id, li);
    $('ftransfers').prepend(li);
  }
  const label = li.querySelector('span')!;
  const bar = li.querySelector('progress')!;
  const btn = li.querySelector('button')!;
  const pct = t.total ? Math.min(1, t.done / t.total) : 0;
  const dir = t.up ? '↑' : '↓';
  const states = { run: `${Math.round(pct * 100)} %`, ok: 'listo', error: t.error ?? 'error', cancel: 'cancelado' };
  label.textContent = `${dir} ${t.label} · ${states[t.state]}`;
  // archivos soltados sobre la pantalla: sin el diálogo abierto, el resultado se avisa con un mensaje corto
  if (t.up && !dlg.open && t.state !== 'run' && !notified.has(t.id)) {
    notified.add(t.id);
    toast(t.state === 'ok' ? `Listo: ${t.label}` : `No se pudo enviar ${t.label}: ${states[t.state]}`);
  }
  label.className = t.state === 'error' ? 'err' : '';
  bar.value = t.state === 'ok' ? 1 : pct;
  btn.hidden = t.state !== 'run';
}

const notified = new Set<number>();
$('filesbtn').addEventListener('click', () => openFiles());

// ───── soltar archivos sobre la pantalla remota: van al Escritorio del usuario ─────
// Si «Archivos» ya se usó en una carpeta, se respeta esa. Si no, se conecta sin mostrar el diálogo, se entra en «Desktop» de la
// carpeta personal y se suben ahí (si no existe, a la carpeta personal).
let pendingDrop: { files: File[]; home: string; step: 'home' | 'desk' } | null = null;
const dropzone = $('dropzone');
const hasFiles = (e: DragEvent) => [...(e.dataTransfer?.types ?? [])].includes('Files');

function dropOnScreen(files: File[]) {
  if (!files.length || !target || !session) return;
  // sin abrir «Archivos del equipo»: la subida va en segundo plano y se avisa con mensajes cortos
  if (fm && fm.path && fm.path !== '/') {
    fm.upload(files);
    toast(`Enviando ${files.length} archivo(s) a ${fm.path}`);
    return;
  }
  pendingDrop = { files, home: '', step: 'home' };
  openFiles(false);
  toast('Enviando archivos al Escritorio del equipo…');
}
function dropOnDir(path: string) {
  if (!pendingDrop || !fm) return;
  if (pendingDrop.step === 'home') {
    pendingDrop.home = path; pendingDrop.step = 'desk';
    fm.list(fm.join(path, 'Desktop'));
    return;
  }
  const files = pendingDrop.files; pendingDrop = null;
  fm.upload(files);
  toast(`Enviando ${files.length} archivo(s) a ${path}`);
}
function dropOnError() {
  if (!pendingDrop || !fm || pendingDrop.step !== 'desk') return;
  const files = pendingDrop.files; pendingDrop = null;
  fm.list(fm.path);                       // sin «Desktop»: se queda en la carpeta personal
  fm.upload(files);
}
canvas.addEventListener('dragenter', (e) => { if (hasFiles(e)) { e.preventDefault(); dropzone.hidden = false; } });
dropzone.addEventListener('dragover', (e) => { e.preventDefault(); if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy'; });
dropzone.addEventListener('dragleave', (e) => { if (e.target === dropzone) dropzone.hidden = true; });
dropzone.addEventListener('drop', (e) => {
  e.preventDefault(); dropzone.hidden = true;
  dropOnScreen([...(e.dataTransfer?.files ?? [])].filter((f) => f.size > 0 || f.type));
});

// ───── diagnóstico: pasos de las conexiones al registro de la consola (sin contraseñas ni lo tecleado) ─────
function diag(kind: string, ev: string, msg = '') {
  if (import.meta.env.DEV) { console.info('[diag]', kind, ev, msg); return; }
  void fetch('/web-diag', { method: 'POST', credentials: 'same-origin', keepalive: true, body: JSON.stringify({ rid: target?.id ?? '', kind, ev, msg }) }).catch(() => {});
}
window.addEventListener('error', (e) => diag('page', 'error', `${e.message} @${e.filename?.split('/').pop()}:${e.lineno}`));
window.addEventListener('unhandledrejection', (e) => diag('page', 'rejection', String((e.reason as Error)?.message ?? e.reason)));

// ───── terminal remota (consola de comandos del equipo, conexión aparte) ─────
const termdlg = $<HTMLDialogElement>('termdlg');
const tinfo = $('tinfo');
let tsess: Session | null = null;
let rterm: RemoteTerminal | null = null;
function openTerminal() {
  termdlg.showModal();
  if (!rterm) rterm = new RemoteTerminal($('termbox'), (t) => { tinfo.textContent = t; });
  rterm.term.focus();
  if (tsess) return;
  if (!target || !session) { tinfo.textContent = 'Conéctese primero al equipo.'; diag('term', 'sin-sesion'); return; }
  tinfo.textContent = 'Conectando la terminal…';
  const cred = session.credential;
  diag('term', 'abrir', cred?.p1 ? 'con credencial' : 'sin credencial');
  const t = rterm;
  const s = new Session(target.ep, target.id, myName, {
    status: (x) => { tinfo.textContent = x; diag('term', 'estado', x); },
    error: (x) => { tinfo.textContent = x; diag('term', 'error', x); },
    needPassword: (w) => { tinfo.textContent = 'El equipo pidió otra vez la contraseña. Cierre la terminal, vuelva a conectar y reintente.'; diag('term', 'pide-clave', w ? 'incorrecta' : ''); tsess?.stop(); tsess = null; },
    connected: () => {}, frame: (f) => f.close(), clipboard: () => {}, display: () => {}, delay: () => {},
    closed: (r) => { tinfo.textContent = 'Conexión de terminal terminada: ' + r; diag('term', 'cerrada', r); tsess = null; },
    ready: () => { diag('term', 'sesion-lista'); t.open(); },
    terminal: (r) => {
      if (r.opened) diag('term', 'abierta', `ok=${!!r.opened.success} ${r.opened.message ?? ''}`);
      else if (r.closed) diag('term', 'fin', `codigo=${r.closed.exit_code ?? 0}`);
      else if (r.error) diag('term', 'error-remoto', r.error.message ?? '');
      t.onResponse(r);
    },
  }, 'terminal', cred);
  t.attach(s);
  tsess = s;
  void s.start();
}
function closeTerminal() {
  rterm?.close(); rterm = null;
  tsess?.stop(); tsess = null;
  if (termdlg.open) termdlg.close();
  canvas.focus();
}
$('termbtn').addEventListener('click', openTerminal);
$('tclose').addEventListener('click', closeTerminal);
// Esc es una tecla más de la terminal: no cierra la ventana
termdlg.addEventListener('cancel', (e) => e.preventDefault());
$('fclose').addEventListener('click', () => { dlg.close(); canvas.focus(); });
$('fup').addEventListener('click', () => { if (fm) fm.list(fm.parent(fm.path)); });
$('fgo').addEventListener('click', () => { const p = $<HTMLInputElement>('fpath').value.trim(); if (p) fm?.list(p); });
$<HTMLInputElement>('fpath').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); $('fgo').click(); } });
$<HTMLInputElement>('fpick').addEventListener('change', (e) => {
  const inp = e.target as HTMLInputElement;
  fm?.upload([...(inp.files ?? [])]);
  inp.value = '';
});
dlg.addEventListener('dragover', (e) => { e.preventDefault(); dlg.classList.add('drag'); });
dlg.addEventListener('dragleave', () => dlg.classList.remove('drag'));
dlg.addEventListener('drop', (e) => {
  e.preventDefault(); dlg.classList.remove('drag');
  const files = [...(e.dataTransfer?.files ?? [])].filter((f) => f.size > 0 || f.type);
  if (files.length) fm?.upload(files);
});

// La sesión del navegador depende de la de la consola: si caduca o se cierra, se corta también aquí.
if (!import.meta.env.DEV) {
  setInterval(async () => {
    if (!session) return;
    try {
      const r = await fetch('/ws-auth', { cache: 'no-store', credentials: 'same-origin' });
      if (r.status === 401 || r.status === 403) {
        session?.stop(); reset();
        setStatus('Su sesión en la consola terminó. Vuelva a entrar en la consola para conectarse.', true);
      }
    } catch { /* sin red: el propio canal avisará si se corta */ }
  }, 60_000);
}

recBox().addEventListener('change', (e) => {
  if ((e.target as HTMLInputElement).checked) void startRec(); else stopRec();
  canvas.focus();
});

// Abierto desde la consola con ID y clave: conectar sin más pasos (antes, la política de grabación de la consola).
void (async () => {
  if (!import.meta.env.DEV) policy = await recPolicy();
  const box = recBox();
  if (policy === 'off' || !Recorder.supported()) $('recwrap').hidden = true;
  if (policy === 'always') { box.checked = true; box.disabled = true; $('recwrap').title = 'La consola exige grabar todas las sesiones desde el navegador'; }
  if (q.get('id') && field('key').value) form.requestSubmit();
})();
