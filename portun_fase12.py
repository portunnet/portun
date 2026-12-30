# Fase 12: menú de la bandeja, aviso al terminar una sesión y hora de arranque del servicio.
#   - Bandeja: «Copiar mi ID» (con un aviso de Windows) y «Pedir ayuda» (abre la ventana con el formulario).
#     La bandeja deja %TEMP%\portun-pedir-ayuda y la ventana, que lo mira cada segundo, abre «Pedir ayuda».
#   - Al terminar una sesión remota, aviso de Windows en la sesión del usuario: quién se conectó y cuánto duró.
#     Se apaga con la opción portun-session-end-notice = N (estrategia de la consola).
#   - Latido: portun_started (cuándo arrancó el servicio): la consola avisa si se reinicia muchas veces seguidas.
# Se ejecuta al final de portun_patch.py, después de la fase 11.

print('66. latido: hora de arranque del servicio (src/hbbs_http/sync.rs)')
S = 'src/hbbs_http/sync.rs'
once(S, """const UPLOAD_SYSINFO_TIMEOUT: Duration = Duration::from_secs(120);
""", """const UPLOAD_SYSINFO_TIMEOUT: Duration = Duration::from_secs(120);
// Portun: cuándo arrancó el servicio (segundos Unix), con el primer latido.
static PORTUN_STARTED: std::sync::OnceLock<u64> = std::sync::OnceLock::new();
""", 'static PORTUN_STARTED')
once(S, """                v["modified_at"] = json!(modified_at);
""", """                v["modified_at"] = json!(modified_at);
                // Portun: la consola avisa si el servicio se reinicia muchas veces seguidas
                v["portun_started"] = json!(*PORTUN_STARTED.get_or_init(|| {
                    std::time::SystemTime::now()
                        .duration_since(std::time::UNIX_EPOCH)
                        .map(|d| d.as_secs())
                        .unwrap_or(0)
                }));
""", 'v["portun_started"]')

print('67. bandeja: «Copiar mi ID» y «Pedir ayuda» (src/tray.rs)')
T = 'src/tray.rs'
once(T, """    let open_i = MenuItem::new(translate("Open".to_owned()), true, None);
    if let Some(quit_i) = &quit_i {
        tray_menu.append_items(&[&open_i, quit_i]).ok();
    } else {
        tray_menu.append_items(&[&open_i]).ok();
    }
""", """    let open_i = MenuItem::new(translate("Open".to_owned()), true, None);
    // Portun: copiar el ID y pedir ayuda sin abrir la ventana (en español salvo otro idioma elegido)
    let portun_menu_es = {
        let l = hbb_common::config::LocalConfig::get_option("lang");
        l.is_empty() || l.starts_with("es")
    };
    let copy_i = MenuItem::new(if portun_menu_es { "Copiar mi ID" } else { "Copy my ID" }, true, None);
    let help_i = MenuItem::new(if portun_menu_es { "Pedir ayuda" } else { "Ask for help" }, true, None);
    if let Some(quit_i) = &quit_i {
        tray_menu.append_items(&[&open_i, &copy_i, &help_i, quit_i]).ok();
    } else {
        tray_menu.append_items(&[&open_i, &copy_i, &help_i]).ok();
    }
""", 'let copy_i = MenuItem::new(')
once(T, """        if let Ok(event) = menu_channel.try_recv() {
            if let Some(quit_i) = &quit_i {""", """        if let Ok(event) = menu_channel.try_recv() {
            if event.id == copy_i.id() {
                std::thread::spawn(move || portun_copy_id(portun_menu_es));
            } else if event.id == help_i.id() {
                // la ventana lo ve en menos de un segundo y abre «Pedir ayuda»
                let _ = std::fs::write(std::env::temp_dir().join("portun-pedir-ayuda"), b"1");
                open_func();
            } else if let Some(quit_i) = &quit_i {""", 'if event.id == copy_i.id() {')
once(T, """/// Portun: punto de color con borde blanco""", """/// Portun: copia el ID de este equipo (sin espacios) y lo confirma con un aviso de Windows (con espacios, como en la ventana).
fn portun_copy_id(es: bool) {
    let id = crate::ipc::get_config("id")
        .ok()
        .flatten()
        .filter(|v| !v.is_empty())
        .unwrap_or_else(hbb_common::config::Config::get_id);
    let shown = if id.chars().all(|c| c.is_ascii_digit()) {
        id.chars()
            .collect::<Vec<_>>()
            .chunks(3)
            .map(|c| c.iter().collect::<String>())
            .collect::<Vec<_>>()
            .join(" ")
    } else {
        id.clone()
    };
    let copied = arboard::Clipboard::new()
        .and_then(|mut c| c.set_text(id.clone()))
        .is_ok();
    #[cfg(windows)]
    {
        use tauri_winrt_notification::{Duration, Toast};
        let text = match (copied, es) {
            (true, true) => format!("ID copiado: {shown}"),
            (true, false) => format!("ID copied: {shown}"),
            (false, true) => format!("Su ID es {shown} (no se pudo copiar)"),
            (false, false) => format!("Your ID is {shown} (could not copy it)"),
        };
        Toast::new(Toast::POWERSHELL_APP_ID)
            .title(&crate::get_app_name())
            .text1(&text)
            .duration(Duration::Short)
            .show()
            .ok();
    }
    #[cfg(not(windows))]
    let _ = (copied, es, shown);
}

/// Portun: punto de color con borde blanco""", 'fn portun_copy_id(')

print('68. ventana: abre «Pedir ayuda» cuando lo piden desde la bandeja (desktop_home_page.dart)')
D = 'flutter/lib/desktop/pages/desktop_home_page.dart'
once(D, """  @override
  void initState() {
    super.initState();
    portunStartRecordingCleanup(); // Portun
""", """  // Portun: «Pedir ayuda» desde el menú de la bandeja (deja %TEMP%\\\\portun-pedir-ayuda)
  bool _portunHelpOpen = false;
  void _portunHelpFromTray() {
    if (_portunHelpOpen) return;
    final f = File(
        '${Directory.systemTemp.path}${Platform.pathSeparator}portun-pedir-ayuda');
    if (!f.existsSync()) return;
    try {
      f.deleteSync();
    } catch (_) {
      return;
    }
    _portunHelpOpen = true;
    windowManager.show();
    windowManager.focus();
    portunAskHelp(context).whenComplete(() => _portunHelpOpen = false);
  }

  @override
  void initState() {
    super.initState();
    portunStartRecordingCleanup(); // Portun
""", 'void _portunHelpFromTray()')
once(D, """    _updateTimer = periodic_immediate(const Duration(seconds: 1), () async {
      await gFFI.serverModel.fetchID();
""", """    _updateTimer = periodic_immediate(const Duration(seconds: 1), () async {
      await gFFI.serverModel.fetchID();
      _portunHelpFromTray(); // Portun
""", '_portunHelpFromTray(); // Portun')

print('69. aviso al terminar una sesión remota (src/server/connection.rs, src/core_main.rs)')
C = 'src/server/connection.rs'
once(C, """lazy_static::lazy_static! {
    static ref SWITCH_SIDES_UUID""", """lazy_static::lazy_static! {
    // Portun: inicio de cada sesión autorizada (por id de conexión), para el aviso al terminar.
    static ref PORTUN_SESSION_START: Mutex<HashMap<i32, Instant>> = Default::default();
}

lazy_static::lazy_static! {
    static ref SWITCH_SIDES_UUID""", 'static ref PORTUN_SESSION_START')
once(C, """        self.authorized = true;
        self.unauthorized_id = None;
""", """        self.authorized = true;
        self.unauthorized_id = None;
        PORTUN_SESSION_START.lock().unwrap().insert(self.inner.id(), Instant::now()); // Portun
""", 'PORTUN_SESSION_START.lock().unwrap().insert(')
once(C, """        if self.authorized && Config::get_option("portun-rotate-password") == "Y" {
            hbb_common::password_security::update_temporary_password();
        }
""", """        if self.authorized && Config::get_option("portun-rotate-password") == "Y" {
            hbb_common::password_security::update_temporary_password();
        }
        // Portun: aviso en la sesión del usuario al terminar una sesión remota (quién se conectó y cuánto duró).
        let portun_started = PORTUN_SESSION_START.lock().unwrap().remove(&self.inner.id());
        #[cfg(windows)]
        if let Some(started) = portun_started {
            if self.authorized
                && matches!(self.authed_conn_type(), Some(AuthConnType::Remote))
                && Config::get_option("portun-session-end-notice") != "N"
                && !raii::AuthedConnID::session_reconnected(self.inner.id(), &self.session_key())
            {
                let who = if self.lr.my_name.trim().is_empty() { self.lr.my_id.clone() } else { self.lr.my_name.clone() };
                let who = crate::encode64(who.chars().take(80).collect::<String>());
                let mins = ((started.elapsed().as_secs() + 30) / 60).max(1).to_string();
                std::thread::spawn(move || {
                    if let Err(e) = crate::platform::run_as_user(vec!["--portun-session-ended", &who, &mins]) {
                        log::warn!("Portun: no se pudo mostrar el aviso de fin de sesión: {e}");
                    }
                });
            }
        }
        #[cfg(not(windows))]
        let _ = portun_started;
""", 'let portun_started = PORTUN_SESSION_START')
M = 'src/core_main.rs'
once(M, """                return None;
            } else if args[0] == "--portun-capture" {""", """                return None;
            } else if args[0] == "--portun-session-ended" {
                // Portun: aviso al terminar una sesión remota (lo lanza el servicio en la sesión del usuario)
                let who = args.get(1).and_then(|a| crate::decode64(a).ok()).and_then(|b| String::from_utf8(b).ok()).unwrap_or_default();
                let mins = args.get(2).and_then(|m| m.parse::<u64>().ok()).unwrap_or(1);
                let es = {
                    let l = config::LocalConfig::get_option("lang");
                    l.is_empty() || l.starts_with("es")
                };
                let text = if es {
                    format!("Terminó la sesión remota. Se conectó {who} durante {mins} min.")
                } else {
                    format!("The remote session has ended. {who} was connected for {mins} min.")
                };
                Toast::new(Toast::POWERSHELL_APP_ID)
                    .title(&config::APP_NAME.read().unwrap())
                    .text1(&text)
                    .duration(Duration::Short)
                    .show()
                    .ok();
                return None;
            } else if args[0] == "--portun-capture" {""", '"--portun-session-ended"')

print('70. publicar: novedades de la versión (NOVEDADES.md) en la descripción (.github/workflows/portun-release.yml)')
W = '.github/workflows/portun-release.yml'
once(W, """      # Si GitHub rechaza crear la versión""", """      # Novedades de esta versión: la sección «## X.Y.Z» de NOVEDADES.md en el commit compilado (líneas «- …»).
      # Van entre <!-- novedades --> y <!-- /novedades --> en la descripción: la consola las muestra.
      - name: Novedades
        id: nov
        env:
          VER: ${{ steps.files.outputs.ver }}
          SHA: ${{ steps.run.outputs.sha }}
        run: |
          set -euo pipefail
          text=""
          if gh api "repos/$GITHUB_REPOSITORY/contents/NOVEDADES.md?ref=$SHA" -H "Accept: application/vnd.github.raw" > novedades.md 2>/dev/null; then
            text=$(awk -v v="## $VER" '{sub(/\\r$/, "")} $0 == v {on=1; next} /^## / {on=0} on && /^- / {print}' novedades.md | head -n 12)
          fi
          [ -n "$text" ] || echo "Aviso: NOVEDADES.md no tiene la sección «## $VER»; la versión sale sin novedades."
          { echo "text<<NOVEDADES_FIN"; [ -z "$text" ] || printf '<!-- novedades -->\\nNovedades:\\n%s\\n<!-- /novedades -->\\n' "$text"; echo "NOVEDADES_FIN"; } >> "$GITHUB_OUTPUT"

      # Si GitHub rechaza crear la versión""", '- name: Novedades')
once(W, """      - name: Publicar
        id: github
        continue-on-error: true
        run: |""", """      - name: Publicar
        id: github
        continue-on-error: true
        env:
          NOV: ${{ steps.nov.outputs.text }}
        run: |""", 'NOV: ${{ steps.nov.outputs.text }}\n        run: |\n          set -euo pipefail\n          notes=')
once(W, """          Licencia AGPL-3.0: el código fuente de esta versión es el de ese commit; avisos legales en NOTICE. Copyright © Portun"
""", """          Licencia AGPL-3.0: el código fuente de esta versión es el de ese commit; avisos legales en NOTICE. Copyright © Portun"
          [ -z "$NOV" ] || notes="$NOV
          $notes"
""", '[ -z "$NOV" ] || notes=')
once(W, """          SHA: ${{ steps.run.outputs.sha }}
        run: |
          set -euo pipefail
          [ -n "$GITLAB_TOKEN" ]""", """          SHA: ${{ steps.run.outputs.sha }}
          NOV: ${{ steps.nov.outputs.text }}
        run: |
          set -euo pipefail
          [ -n "$GITLAB_TOKEN" ]""", '          NOV: ${{ steps.nov.outputs.text }}\n        run: |\n          set -euo pipefail\n          [ -n "$GITLAB_TOKEN" ]')
once(W, """Huellas SHA-256 en SHA256SUMS.txt."
""", """Huellas SHA-256 en SHA256SUMS.txt."
          [ -z "$NOV" ] || desc="$NOV
          $desc"
""", '[ -z "$NOV" ] || desc=')
