# Portun, fase 5: nombres de archivo del programa.
# Lo ejecuta portun_patch.py (exec) con sus funciones rd/wr/once ya definidas. Idempotente.
#
# Lo que el usuario ve en Windows: portun.exe (antes se renombraba al instalar), libportun.dll (antes
# librustdesk.dll), RuntimeBroker_portun.exe (modo privacidad) y los datos del archivo .exe.
# El nombre de la librería se cambia en todas las plataformas (Android, macOS, iOS, Linux) para que sigan
# cargándola cuando se compilen. Los nombres internos del código, los avisos de copyright y el controlador
# de impresora (firmado por su autor: cambiar su nombre rompe la firma) no se tocan.

def sub_all(path, pairs):
    s = rd(path)
    n = s
    for old, new in pairs:
        n = n.replace(old, new)
    if n == s:
        return print(f'  ya aplicado: {path}')
    wr(path, n)
    print(f'  cambiado: {path}')

print('40. nombre de la librería: librustdesk -> libportun (todas las plataformas)')
FASE5_LIB = ['Cargo.toml', 'build.py', 'examples/ipc.rs', 'src/main.rs', 'src/service.rs',
             'flutter/build_fdroid.sh', 'flutter/lib/models/native_model.dart',
             'flutter/windows/CMakeLists.txt', 'flutter/windows/runner/main.cpp',
             'flutter/windows/runner/service_control.h', 'flutter/linux/CMakeLists.txt', 'flutter/linux/main.cc',
             'flutter/macos/Runner.xcodeproj/project.pbxproj', 'flutter/ios/Runner.xcodeproj/project.pbxproj',
             'libs/portable/src/bin_reader.rs', '.github/workflows/flutter-build.yml']
for p in FASE5_LIB:
    sub_all(p, [('librustdesk', 'libportun')])

print('41. paquete y ejecutable: rustdesk -> portun')
sub_all('Cargo.toml', [
    ('name = "rustdesk"\n', 'name = "portun"\n'),
    ('authors = ["rustdesk <info@rustdesk.com>"]', 'authors = ["Portun <contacto@portun.net>"]'),
    ('description = "RustDesk Remote Desktop"', 'description = "Portun"'),
    ('default-run = "rustdesk"', 'default-run = "portun"'),
    ('name = "RustDesk"\nidentifier = "com.carriez.rustdesk"', 'name = "Portun"\nidentifier = "net.portun.portun"'),
])
# Cargo.lock: solo el nombre del paquete raíz (la versión y las dependencias no cambian).
sub_all('Cargo.lock', [('[[package]]\nname = "rustdesk"\nversion = "1.5.5"', '[[package]]\nname = "portun"\nversion = "1.5.5"')])
sub_all('flutter/windows/CMakeLists.txt', [('set(BINARY_NAME "rustdesk")', 'set(BINARY_NAME "portun")')])
sub_all('flutter/windows/runner/Runner.rc', [('VALUE "InternalName", "rustdesk" "\\0"', 'VALUE "InternalName", "portun" "\\0"'),
                                             ('VALUE "OriginalFilename", "rustdesk.exe" "\\0"', 'VALUE "OriginalFilename", "portun.exe" "\\0"')])
# El empaquetador busca el ejecutable por su nombre.
sub_all('libs/portable/src/main.rs', [('const APP_PREFIX: &str = "rustdesk";', 'const APP_PREFIX: &str = "portun";')])
sub_all('.github/workflows/flutter-build.yml', [('-e rustdesk.exe', '-e portun.exe'), ('rustdesk/rustdesk.exe', 'rustdesk/portun.exe')])
sub_all('build.py', [("flutter_build_dir_2}/rustdesk.exe", "flutter_build_dir_2}/portun.exe")])

print('42. proceso del modo privacidad: RuntimeBroker_rustdesk.exe -> RuntimeBroker_portun.exe')
for p in ('src/privacy_mode/win_topmost_window.rs', 'libs/portable/src/main.rs'):
    sub_all(p, [('RuntimeBroker_rustdesk.exe', 'RuntimeBroker_portun.exe')])

print('43. textos fijos que se ven: título de la ventana y nombre en la app de verificación en dos pasos')
sub_all('flutter/lib/desktop/widgets/tabbar_widget.dart', [('''                            child: const Text(
                              "RustDesk",''', '''                            child: const Text(
                              "Portun",''')])
# Solo cambia la etiqueta que muestra la app de autenticación; los códigos ya configurados siguen valiendo.
sub_all('src/auth_2fa.rs', [('const ISSUER: &str = "RustDesk";', 'const ISSUER: &str = "Portun";')])

print('44. sin el controlador de impresora de RustDesk: la compilación ya no lo descarga ni lo incluye')
# El controlador «RustDesk v4 Printer Driver» y su DLL adaptadora no se distribuyen: la impresora de Portun usa el
# controlador «Microsoft Print to PDF» de Windows (paso 45).
s = rd('.github/workflows/flutter-build.yml')
a = s.find('          # Download printer driver files and extract them to ./rustdesk\n')
if a < 0:
    print('  ya aplicado: .github/workflows/flutter-build.yml')
else:
    end_marker = '              Write-Host "Ingore the printer driver error."\n          }\n'
    b = s.find(end_marker, a)
    if b < 0: sys.exit('ERROR: flutter-build.yml: no se encuentra el final del bloque de la impresora. Revisar a mano.')
    wr('.github/workflows/flutter-build.yml', s[:a] + s[b + len(end_marker):])
    print('  cambiado: .github/workflows/flutter-build.yml')

print('45. impresora remota de Portun: «Portun Printer» con el controlador «Microsoft Print to PDF» de Windows')
# Equipo remoto: la impresora deja cada trabajo como PDF en %ProgramData%\Portun\printer; el servicio lo envía.
# Equipo del técnico: el PDF se dibuja con Windows.Data.Pdf y se imprime con GDI en la impresora elegida.
IMP = ASSETS.parent / 'impresora'   # marca/portun/impresora, junto a este script
for src, dst in (('lib.rs', 'libs/remote_printer/src/lib.rs'), ('setup.rs', 'libs/remote_printer/src/setup/setup.rs'),
                 ('printer_service.rs', 'src/server/printer_service.rs'), ('portun_pdf_print.rs', 'src/portun_pdf_print.rs')):
    new = (IMP / src).read_text(encoding='utf-8')
    if (root / dst).exists() and rd(dst) == new:
        print(f'  ya aplicado: {dst}')
    else:
        wr(dst, new); print(f'  escrito: {dst}')
once('src/lib.rs', 'pub mod platform;\n',
     'pub mod platform;\n#[cfg(all(target_os = "windows", feature = "flutter"))]\nmod portun_pdf_print; // Portun: impresión remota en PDF\n',
     'mod portun_pdf_print;')
once('src/platform/windows.rs', '    log::info!("Sending data to printer: {}", &printer_name);\n',
     """    // Portun: los trabajos de la impresora de Portun llegan en PDF.
    #[cfg(feature = "flutter")]
    if data.starts_with(b"%PDF") {
        return crate::portun_pdf_print::print_pdf(&printer_name, &data);
    }
    log::info!("Sending data to printer: {}", &printer_name);
""", 'crate::portun_pdf_print::print_pdf')
once('src/flutter_ffi.rs', '''            let (success, msg) = match remote_printer::install_update_printer(&get_app_name()) {''',
     '''            // Portun: con permiso de administrador si hace falta (crea la impresora y su puerto).
            let (success, msg) = match crate::portun_pdf_print::install_printer_from_settings(&get_app_name()) {''',
     'install_printer_from_settings')
once('Cargo.toml', '    "Win32_UI_WindowsAndMessaging",\n] }\n',
     '    "Win32_UI_WindowsAndMessaging",\n    # Portun: impresión remota en PDF (src/portun_pdf_print.rs)\n    "Data_Pdf", "Foundation", "Graphics_Imaging", "Storage_Streams", "Win32_Graphics_Gdi", "Win32_Storage_Xps",\n] }\n',
     '"Data_Pdf"')

print('46. chat: cuando el técnico cierra el chat, se cierra también en el equipo')
# Señal nueva Misc.portun_chat_closed (101). Los equipos sin esta versión la ignoran.
# Dentro de cada programa viaja como un texto de chat reservado (no se muestra nunca):
# técnico Flutter -> send_chat -> red como portun_chat_closed -> equipo -> CM -> ChatModel.receive.
once('libs/base/protos/message.proto', '    string portun_draw = 100;\n',
     '    string portun_draw = 100;\n    // Portun: el técnico cerró el chat; el equipo cierra su ventana de chat.\n    bool portun_chat_closed = 101;\n',
     'portun_chat_closed = 101')
once('src/server/connection.rs', '''                    Some(misc::Union::ChatMessage(c)) => {
                        self.send_to_cm(ipc::Data::ChatMessage { text: c.text });
                        self.chat_unanswered = true;
                        self.update_auto_disconnect_timer();
                    }
''', '''                    Some(misc::Union::PortunChatClosed(_)) => {
                        // Portun: texto reservado que el CM entiende como «cerrar el chat» (no se muestra).
                        self.send_to_cm(ipc::Data::ChatMessage { text: "\\u{1}portun:chat-closed".to_owned() });
                    }
                    // Portun: nadie puede enviar el texto reservado como mensaje.
                    Some(misc::Union::ChatMessage(c)) if !c.text.starts_with('\\u{1}') => {
                        self.send_to_cm(ipc::Data::ChatMessage { text: c.text });
                        self.chat_unanswered = true;
                        self.update_auto_disconnect_timer();
                    }
                    Some(misc::Union::ChatMessage(_)) => {}
''', 'misc::Union::PortunChatClosed')
once('src/ui_session_interface.rs', '''    pub fn send_chat(&self, text: String) {
        let mut misc = Misc::new();
''', '''    pub fn send_chat(&self, text: String) {
        let mut misc = Misc::new();
        // Portun: el texto reservado avisa al equipo de que el técnico cerró el chat.
        if text == "\\u{1}portun:chat-closed" {
            misc.set_portun_chat_closed(true);
            let mut msg_out = Message::new();
            msg_out.set_misc(misc);
            self.send(Data::Message(msg_out));
            return;
        }
''', 'set_portun_chat_closed')
once('flutter/lib/models/chat_model.dart', '''  hideChatWindowOverlay() {
    if (chatWindowOverlayEntry != null) {
''', '''  hideChatWindowOverlay() {
    if (chatWindowOverlayEntry != null) {
      // Portun: avisa al equipo para que cierre también su ventana de chat.
      if (isDesktop && !isConnManager && parent.target != null) {
        bind.sessionSendChat(sessionId: sessionId, text: kPortunChatClosed);
      }
''', 'kPortunChatClosed);')
once('flutter/lib/models/chat_model.dart', '''    if (text.isEmpty) return;
    if (desktopType == DesktopType.cm) {
      await showCmWindow();
    }
''', '''    if (text.isEmpty) return;
    if (text == kPortunChatClosed) {
      // Portun: el técnico cerró el chat: se cierra el panel y se minimiza la ventana.
      if (desktopType == DesktopType.cm && _isShowCMSidePage && _currentKey.connId == id) {
        await toggleCMSidePage();
        await windowManager.minimize();
      }
      return;
    }
    if (desktopType == DesktopType.cm) {
      await showCmWindow();
    }
''', 'if (text == kPortunChatClosed)')
once('flutter/lib/models/chat_model.dart', "import 'model.dart';\n",
     "import 'model.dart';\n\n/// Portun: texto reservado de chat = «el técnico cerró el chat» (no se muestra).\nconst kPortunChatClosed = '\\u0001portun:chat-closed';\n",
     'const kPortunChatClosed')

print('47. instalar encima de una versión anterior: se borran librustdesk.dll y RuntimeBroker_rustdesk.exe')
# Desde la fase 5 se llaman libportun.dll y RuntimeBroker_portun.exe; los viejos quedarían sueltos en la carpeta.
# copy_exe_cmd se usa al instalar y al actualizar, después de parar el servicio y cerrar el programa.
once('src/platform/windows.rs', '''        "
        {main_exe}
        copy /Y \\"{ORIGIN_PROCESS_EXE}\\" \\"{path}\\\\{broker_exe}\\"
        ",''', '''        "
        {main_exe}
        copy /Y \\"{ORIGIN_PROCESS_EXE}\\" \\"{path}\\\\{broker_exe}\\"
        if exist \\"{path}\\\\librustdesk.dll\\" del /F /Q \\"{path}\\\\librustdesk.dll\\"
        if exist \\"{path}\\\\RuntimeBroker_rustdesk.exe\\" del /F /Q \\"{path}\\\\RuntimeBroker_rustdesk.exe\\"
        ",''', 'del /F /Q \\"{path}\\\\librustdesk.dll')

print('48. despliegue masivo: el equipo se presenta con la clave de despliegue del instalador')
# El script de la consola instala en silencio y guarda la clave con «portun.exe --option portun-deploy-key <clave>».
# El latido la envía hasta que la consola confirma (portun_deploy_ok) que el equipo quedó en su empresa.
once('src/hbbs_http/sync.rs', '                v["modified_at"] = json!(modified_at);\n',
     '''                v["modified_at"] = json!(modified_at);
                // Portun: clave del despliegue masivo (la consola asigna empresa, estrategia e instalador)
                let deploy_key = Config::get_option("portun-deploy-key");
                if !deploy_key.is_empty() {
                    v["portun_deploy"] = json!(deploy_key);
                }
''', 'v["portun_deploy"]')
once('src/hbbs_http/sync.rs', '''                        if rsp.remove("sysinfo").is_some() {
                            info_uploaded.uploaded = false;''',
     '''                        if rsp.remove("portun_deploy_ok").is_some() {
                            Config::set_option("portun-deploy-key".to_owned(), "".to_owned());
                        }
                        if rsp.remove("sysinfo").is_some() {
                            info_uploaded.uploaded = false;''', 'rsp.remove("portun_deploy_ok")')

print('49. puente Rust-Flutter: la clase generada sigue llamándose Rustdesk (no cambia con el nombre del paquete)')
# Sin --class-name el generador toma el nombre del paquete («portun») y el código Dart busca RustdeskImpl.
for p in ('.github/workflows/bridge.yml', 'build.py', 'flutter/run.sh'):
    s = rd(p)
    if '--class-name Rustdesk' in s:
        print(f'  ya aplicado: {p}'); continue
    n = s.replace('flutter_rust_bridge_codegen --rust-input', 'flutter_rust_bridge_codegen --class-name Rustdesk --rust-input')
    if n == s: sys.exit(f'ERROR: {p}: no se encuentra la llamada al generador. Revisar a mano.')
    wr(p, n); print(f'  cambiado: {p}')

print('50. dependencias de la compilación desde terceros/ (copias en este repositorio, sin descargas de RustDesk)')
# Motor de Flutter para Windows x64, controlador de pantalla virtual (usbmmidd_v2, Amyuni) y el código de
# TempTopMostWindow (modo privacidad). Origen, versión y licencias en terceros/LEEME.md.
sub_all('.github/workflows/flutter-build.yml', [
    ('''      - name: Replace engine with rustdesk custom flutter engine
        if: ${{ matrix.job.arch == 'x86_64' }}
        run: |
          flutter doctor -v
          flutter precache --windows
          Invoke-WebRequest -Uri https://github.com/rustdesk/engine/releases/download/main/windows-x64-release.zip -OutFile windows-x64-release.zip
          # The `main` release is re-uploaded in place: a new engine needs its hash here.
          if ((Get-FileHash windows-x64-release.zip -Algorithm SHA256).Hash -ne 'ec8cabf36ee4ff24c8d98de25b00e70781eb03876265aee84d0fe554a110036e') { throw 'windows-x64-release.zip: SHA-256 mismatch' }
          Expand-Archive -Path windows-x64-release.zip -DestinationPath windows-x64-release
          mv -Force windows-x64-release/*  C:/hostedtoolcache/windows/flutter/stable-${{ env.FLUTTER_VERSION }}-x64/bin/cache/artifacts/engine/windows-x64-release/
''', '''      - name: Motor de Flutter para Windows (copia en terceros/)
        if: ${{ matrix.job.arch == 'x86_64' }}
        run: |
          flutter doctor -v
          flutter precache --windows
          Push-Location terceros/flutter-engine-windows-x64
          Get-Content SHA256SUMS | ForEach-Object {
            $h, $f = $_ -split ' \\*', 2
            if ((Get-FileHash $f -Algorithm SHA256).Hash -ne $h) { throw "${f}: la huella SHA-256 no coincide" }
          }
          Pop-Location
          Copy-Item -Path terceros/flutter-engine-windows-x64/* -Exclude SHA256SUMS -Destination C:/hostedtoolcache/windows/flutter/stable-${{ env.FLUTTER_VERSION }}-x64/bin/cache/artifacts/engine/windows-x64-release/ -Force
'''),
    ('''          # Download usbmmidd_v2.zip and extract it to ./rustdesk
          Invoke-WebRequest -Uri https://github.com/rustdesk-org/rdev/releases/download/usbmmidd_v2/usbmmidd_v2.zip -OutFile usbmmidd_v2.zip
          if ((Get-FileHash usbmmidd_v2.zip -Algorithm SHA256).Hash -ne '629b51e9944762bae73948171c65d09a79595cf4c771a82ebc003fbba5b24f51') { throw 'usbmmidd_v2.zip: SHA-256 mismatch' }
          Expand-Archive usbmmidd_v2.zip -DestinationPath .
''', '''          # Controlador de pantalla virtual (usbmmidd_v2, Amyuni): copia en terceros/
          if ((Get-FileHash terceros/usbmmidd_v2.zip -Algorithm SHA256).Hash -ne '629b51e9944762bae73948171c65d09a79595cf4c771a82ebc003fbba5b24f51') { throw 'usbmmidd_v2.zip: la huella SHA-256 no coincide' }
          Expand-Archive terceros/usbmmidd_v2.zip -DestinationPath .
'''),
])
sub_all('.github/workflows/third-party-RustDeskTempTopMostWindow.yml', [
    ('build_output_dir: RustDeskTempTopMostWindow/WindowInjection/', 'build_output_dir: terceros/TempTopMostWindow/WindowInjection/'),
    ('''      - name: Download the source code
        run: |
          git clone https://github.com/rustdesk-org/RustDeskTempTopMostWindow RustDeskTempTopMostWindow

      - name: Build the project
        run: |
          cd RustDeskTempTopMostWindow && git checkout ecd8d6a139eee76845ea66423fb739af450fda90
''', '''      - name: Código fuente (copia en terceros/TempTopMostWindow)
        uses: actions/checkout@34e114876b0b11c390a56381ad16ebd13914f8d5 # v4
        with:
          sparse-checkout: terceros/TempTopMostWindow

      - name: Build the project
        run: |
          cd terceros/TempTopMostWindow
'''),
])

print('51. modo privacidad: ventana «PortunPrivacyWindow» (la misma que crea terceros/TempTopMostWindow)')
sub_all('src/privacy_mode/win_topmost_window.rs', [('"RustDeskPrivacyWindowClass"', '"PortunPrivacyWindowClass"'),
                                                   ('"RustDeskPrivacyWindow"', '"PortunPrivacyWindow"')])
for p, m in (('.github/workflows/flutter-build.yml', 'terceros/flutter-engine-windows-x64'), ('.github/workflows/flutter-build.yml', 'terceros/usbmmidd_v2.zip'),
             ('.github/workflows/third-party-RustDeskTempTopMostWindow.yml', 'cd terceros/TempTopMostWindow'),
             ('src/privacy_mode/win_topmost_window.rs', '"PortunPrivacyWindowClass"')):
    if m not in rd(p): sys.exit(f'ERROR: {p}: no se pudo aplicar el paso 50/51 (cambió el código de origen). Revisar a mano.')

print('52. sin consultas a api.rustdesk.com: la búsqueda de actualizaciones de RustDesk no aplica a Portun')
CS = 'src/common.rs'
s52 = rd(CS)
if 'Portun: no consulta las versiones de RustDesk' not in s52:
    a = 'pub async fn do_check_software_update() -> hbb_common::ResultType<()> {\n'
    if s52.count(a) != 1: sys.exit(f'ERROR: {CS}: no encuentro do_check_software_update. Revisar a mano.')
    wr(CS, s52.replace(a, a + '''    // Portun: no consulta las versiones de RustDesk (api.rustdesk.com); no son las de Portun
    // y la consulta enviaría datos del equipo a un servidor ajeno.
    if crate::is_custom_client() {
        clear_software_update_url();
        return Ok(());
    }
'''))
    print(f'  cambiado: {CS}')

print('53. terminal: si PowerShell no muestra nada en unos segundos, se abre el Símbolo del sistema')
TH = 'src/server/terminal_helper.rs'
once(TH,
'''    let pty_system = portable_pty::native_pty_system();
    let pty_pair = pty_system.openpty(pty_size).context("Failed to open PTY")?;

    let shell = get_default_shell();
    log::debug!("Using shell: {}", shell);

    let mut cmd = CommandBuilder::new(&shell);
    configure_utf8_shell_command(&shell, &mut cmd);
    let mut child = pty_pair
        .slave
        .spawn_command(cmd)
        .context("Failed to spawn shell")?;

    // Explicitly drop slave after spawning to release resources
    drop(pty_pair.slave);

    let pid = child.process_id().unwrap_or(0);
    log::debug!("Shell started with PID: {}", pid);

    let mut pty_writer = pty_pair
        .master
        .take_writer()
        .context("Failed to get PTY writer")?;

    let mut pty_reader = pty_pair
        .master
        .try_clone_reader()
        .context("Failed to get PTY reader")?;

    // Wrap pty_pair.master in Arc<Mutex> for sharing with input thread (for resize).
    let pty_master: Arc<Mutex<Box<dyn MasterPty + Send>>> = Arc::new(Mutex::new(pty_pair.master));
''',
'''    // Portun: en algunos equipos PowerShell arranca pero no muestra nada (antivirus, directivas de la
    // organización, un perfil que se queda esperando) y el técnico solo ve la pantalla en negro. Si en
    // PORTUN_SHELL_WAIT_SECS no ha escrito nada, se cierra y se abre el Símbolo del sistema en su lugar.
    let shell = get_default_shell();
    let mut first_output: Vec<u8> = Vec::new();
    let (mut master, mut child, mut out_rx) = portun_spawn_shell(&shell, pty_size)?;
    if !portun_is_cmd(&shell) {
        match out_rx.recv_timeout(Duration::from_secs(PORTUN_SHELL_WAIT_SECS)) {
            Ok(data) => first_output = data,
            Err(_) => {
                log::warn!(
                    "Portun: {} no mostró nada en {} s; se abre el Símbolo del sistema",
                    shell,
                    PORTUN_SHELL_WAIT_SECS
                );
                let _ = child.kill();
                let _ = child.wait();
                let cmd_shell = std::env::var("COMSPEC").unwrap_or_else(|_| "cmd.exe".to_string());
                let (m, c, r) = portun_spawn_shell(&cmd_shell, pty_size)?;
                drop(std::mem::replace(&mut master, m));
                child = c;
                out_rx = r;
            }
        }
    }

    let mut pty_writer = master.take_writer().context("Failed to get PTY writer")?;

    // Wrap the PTY master in Arc<Mutex> for sharing with input thread (for resize).
    let pty_master: Arc<Mutex<Box<dyn MasterPty + Send>>> = Arc::new(Mutex::new(master));
''', 'portun_spawn_shell(&shell')

once(TH,
'''        let mut output_pipe = output_pipe;
        let mut buf = vec![0u8; 4096];
        loop {
            if exiting_clone.load(Ordering::SeqCst) {
                break;
            }
            match pty_reader.read(&mut buf) {
                Ok(0) => {
                    log::debug!("PTY EOF");
                    break;
                }
                Ok(n) => {
                    if let Err(e) = output_pipe.write_all(&buf[..n]) {
                        log::error!("Output pipe write error: {}", e);
                        break;
                    }
                    if let Err(e) = output_pipe.flush() {
                        log::error!("Output pipe flush error: {}", e);
                        break;
                    }
                }
                Err(e) => {
                    if e.kind() != std::io::ErrorKind::WouldBlock {
                        log::error!("PTY read error: {}", e);
                        break;
                    }
                    thread::sleep(Duration::from_millis(10));
                }
            }
        }
''',
'''        let mut output_pipe = output_pipe;
        // Portun: la salida llega por el canal del hilo lector (portun_spawn_shell); lo primero que
        // escribió la consola mientras se esperaba va antes.
        let mut pending = Some(first_output).filter(|d| !d.is_empty());
        loop {
            if exiting_clone.load(Ordering::SeqCst) {
                break;
            }
            let data = match pending.take() {
                Some(d) => d,
                None => match out_rx.recv_timeout(Duration::from_millis(100)) {
                    Ok(d) => d,
                    Err(std::sync::mpsc::RecvTimeoutError::Timeout) => continue,
                    Err(_) => {
                        log::debug!("PTY EOF");
                        break;
                    }
                },
            };
            if let Err(e) = output_pipe.write_all(&data) {
                log::error!("Output pipe write error: {}", e);
                break;
            }
            if let Err(e) = output_pipe.flush() {
                log::error!("Output pipe flush error: {}", e);
                break;
            }
        }
''', 'let mut pending = Some(first_output)')

once(TH,
'''pub fn run_terminal_helper(args: &[String]) -> Result<()> {
''',
'''// Portun: segundos que se espera a que la consola escriba algo antes de pasar al Símbolo del sistema.
const PORTUN_SHELL_WAIT_SECS: u64 = 10;

fn portun_is_cmd(shell: &str) -> bool {
    let name = std::path::Path::new(shell)
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or(shell)
        .to_ascii_lowercase();
    name == "cmd.exe" || name == "cmd"
}

/// Portun: abre una consola nueva y un hilo que pasa su salida a un canal (así se puede esperar
/// a que escriba algo con límite de tiempo).
fn portun_spawn_shell(
    shell: &str,
    size: PtySize,
) -> Result<(
    Box<dyn MasterPty + Send>,
    Box<dyn portable_pty::Child + Send + Sync>,
    std::sync::mpsc::Receiver<Vec<u8>>,
)> {
    let pair = portable_pty::native_pty_system()
        .openpty(size)
        .context("Failed to open PTY")?;
    log::debug!("Using shell: {}", shell);
    let mut cmd = CommandBuilder::new(shell);
    configure_utf8_shell_command(shell, &mut cmd);
    let child = pair
        .slave
        .spawn_command(cmd)
        .context("Failed to spawn shell")?;
    // Explicitly drop slave after spawning to release resources
    drop(pair.slave);
    log::debug!("Shell started with PID: {}", child.process_id().unwrap_or(0));
    let mut reader = pair
        .master
        .try_clone_reader()
        .context("Failed to get PTY reader")?;
    let (tx, rx) = std::sync::mpsc::channel::<Vec<u8>>();
    thread::spawn(move || {
        let mut buf = vec![0u8; 4096];
        loop {
            match reader.read(&mut buf) {
                Ok(0) => break,
                Ok(n) => {
                    if tx.send(buf[..n].to_vec()).is_err() {
                        break;
                    }
                }
                Err(e) => {
                    if e.kind() != std::io::ErrorKind::WouldBlock {
                        log::error!("PTY read error: {}", e);
                        break;
                    }
                    thread::sleep(Duration::from_millis(10));
                }
            }
        }
    });
    Ok((pair.master, child, rx))
}

pub fn run_terminal_helper(args: &[String]) -> Result<()> {
''', 'const PORTUN_SHELL_WAIT_SECS')

print('54. copiar y pegar archivos: una conexión sin archivos (cliente web) no apaga el portapapeles de las demás')
CMI = 'src/ui_cm_interface.rs'
once(CMI,
'''                            if stop {
                                ContextSend::set_is_stopped();
                            } else {''',
'''                            // Portun: el portapapeles de archivos es uno para todo el equipo y cada conexión recibe
                            // sus mensajes. Una conexión que no admite archivos (cliente web) solo los ignora: si lo
                            // apagara, la copia de archivos del técnico conectado con el programa fallaría.
                            if stop && is_clipboard_enabled && file_transfer_enabled && !file_transfer_enabled_peer {
                                log::debug!("Portun: conexión sin archivos en el portapapeles; mensaje ignorado");
                            } else if stop {
                                ContextSend::set_is_stopped();
                            } else {''', 'Portun: el portapapeles de archivos es uno para todo el equipo')

print('55. ventana de conexión del usuario: cerrarla la minimiza (la sesión sigue; se corta con «Desconectar»)')
SP = 'flutter/lib/desktop/pages/server_page.dart'
once(SP,
'''  Future<bool> handleWindowCloseButton() async {
    var tabController = gFFI.serverModel.tabController;
    final connLength = tabController.length;
''',
'''  Future<bool> handleWindowCloseButton() async {
    var tabController = gFFI.serverModel.tabController;
    final connLength = tabController.length;
    // Portun: con conexiones abiertas, la X solo minimiza la ventana. Así un clic sin querer del
    // usuario no corta la ayuda; para terminar está el botón «Desconectar» de cada conexión.
    if (connLength > 0) {
      await windowManager.minimize();
      return false;
    }
''', 'Portun: con conexiones abiertas, la X solo minimiza')

print('55b. ventana de conexión del usuario: colores de Portun, ID con espacios y aviso antes de aceptar')
once(SP, "import 'package:flutter_hbb/common/widgets/audio_input.dart';\n",
"import 'package:flutter_hbb/common/widgets/audio_input.dart';\n"
"import 'package:flutter_hbb/common/formatter/id_formatter.dart'; // Portun: ID con espacios\n",
'Portun: ID con espacios')
once(SP,
'''          colors: [
            Color(0xff00bfe1),
            Color(0xff0071ff),
          ],''',
'''          // Portun: cabecera con el cobre de la marca (el texto blanco se lee con contraste AA)
          colors: [
            Color(0xffa35722),
            Color(0xff7a3d14),
          ],''', 'Portun: cabecera con el cobre de la marca')
once(SP,
'''                    "(${client.peerId})",''',
'''                    "(${formatID(client.peerId)})", // Portun: 418 553 344, como en la pantalla principal''',
'Portun: 418 553 344, como en la pantalla principal')
once(SP,
'''    final showAccept = model.approveMode != 'password';
    return Column(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
''',
'''    final showAccept = model.approveMode != 'password';
    return Column(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        // Portun: antes de aceptar, recordar al usuario que solo acepte a quien reconoce (estafas de «soporte»)
        if (showAccept)
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.shield_outlined, size: 16, color: MyTheme.accent).marginOnly(right: 6, top: 1),
                Expanded(
                  child: Text(
                    portunT(
                        'Acepte solo si reconoce a quien se conecta, por ejemplo el técnico de soporte con quien habló. '
                            'Podrá ver y controlar este equipo; puede cortar en cualquier momento con «Desconectar».',
                        'Only accept if you know who is connecting, for example the support technician you spoke with. '
                            'They will be able to see and control this computer; you can end it at any time with "Disconnect".'),
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
              ],
            ),
          ),
''', 'Portun: antes de aceptar, recordar al usuario')

print('56. bloquear el equipo al terminar la sesión si lo pide la estrategia de la consola')
CONN = 'src/server/connection.rs'
once(CONN,
'''        if lock
            && self.lock_after_session_end
            && self.keyboard''',
'''        // Portun: además de cuando lo pide el técnico, si la estrategia de la consola lo impone.
        if lock
            && (self.lock_after_session_end
                || (Config::get_option("portun-lock-after-session") == "Y"
                    && self.authorized
                    && self.file_transfer.is_none()
                    && !self.terminal
                    && !self.view_camera
                    && self.port_forward_socket.is_none()))
            && self.keyboard''', 'portun-lock-after-session')

print('57. «Pedir ayuda»: el usuario abre un ticket en la consola desde la pantalla principal')
# La pantalla deja la petición en las opciones (como «Enviar registros») y el servicio la envía con el ID y el
# uuid del equipo; la consola contesta con el número de ticket o con un error que se muestra tal cual.
HELP = r"""
// Portun: «Pedir ayuda». Abre un ticket en la consola de soporte. Lo envía el servicio (ID + uuid del equipo).
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_hbb/common.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'package:get/get.dart';
import 'package:window_manager/window_manager.dart';

Future<void> portunAskHelp(BuildContext context) async {
  final subject = TextEditingController();
  final description = TextEditingController();
  final name = TextEditingController();
  final contact = TextEditingController();
  String? error;
  var sending = false;
  var shot = false; // Portun: adjuntar una captura de la pantalla (desmarcado por defecto)
  await showDialog<void>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) => StatefulBuilder(builder: (ctx, setState) {
      Future<void> send() async {
        final s = subject.text.trim();
        if (s.length < 3) {
          setState(() => error = portunT('Escriba en pocas palabras qué necesita.',
              'Briefly describe what you need.'));
          return;
        }
        setState(() {
          sending = true;
          error = null;
        });
        final before = await bind.mainGetOption(key: 'portun-ticket-result');
        // con captura: el programa se aparta para no tapar lo que el usuario quiere mostrar
        if (shot) await windowManager.minimize();
        await bind.mainSetOption(
            key: 'portun-ticket',
            value: jsonEncode({
              'subject': s,
              'description': description.text.trim(),
              'name': name.text.trim(),
              'contact': contact.text.trim(),
              'screenshot': shot,
            }));
        Future<void> back() async {
          if (shot) {
            await windowManager.restore();
            await windowManager.focus();
          }
        }
        for (var i = 0; i < 60; i++) {
          await Future.delayed(const Duration(seconds: 1));
          final r = await bind.mainGetOption(key: 'portun-ticket-result');
          if (r.isEmpty || r == before) continue;
          await back();
          final parts = r.split(' ');
          if (parts.length >= 3 && parts[1] == 'ok') {
            if (ctx.mounted) Navigator.of(ctx).pop();
            showToast(portunT(
                'Pedido enviado. Número de ticket: ${parts[2]}. El equipo de soporte se pondrá en contacto.',
                'Request sent. Ticket number: ${parts[2]}. Support will contact you.'));
            return;
          }
          setState(() {
            sending = false;
            error = parts.length >= 3
                ? parts.sublist(2).join(' ')
                : portunT('No se pudo enviar.', 'Could not send.');
          });
          return;
        }
        await back();
        setState(() {
          sending = false;
          error = portunT('El servicio de Portun no respondió. Inténtelo de nuevo.',
              'The Portun service did not respond. Please try again.');
        });
      }

      Widget field(TextEditingController c, String label,
              {int lines = 1, int max = 200, bool autofocus = false}) =>
          TextField(
            controller: c,
            autofocus: autofocus,
            enabled: !sending,
            minLines: lines,
            maxLines: lines,
            maxLength: max,
            decoration: InputDecoration(labelText: label, counterText: ''),
          ).marginOnly(bottom: 10);

      return AlertDialog(
        title: Text(portunT('Pedir ayuda', 'Ask for help')),
        content: SizedBox(
          width: 420,
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(portunT(
                        'Su pedido llega al equipo de soporte junto con los datos de este equipo.',
                        'Your request reaches the support team with this computer\'s details.'))
                    .marginOnly(bottom: 12),
                field(subject, portunT('¿Qué necesita?', 'What do you need?'),
                    autofocus: true),
                field(description,
                    portunT('Detalles (opcional)', 'Details (optional)'),
                    lines: 4, max: 2000),
                field(name, portunT('Su nombre', 'Your name'), max: 120),
                field(contact,
                    portunT('Teléfono, anexo o correo', 'Phone or email'),
                    max: 200),
                CheckboxListTile(
                  value: shot,
                  onChanged: sending ? null : (v) => setState(() => shot = v ?? false),
                  contentPadding: EdgeInsets.zero,
                  controlAffinity: ListTileControlAffinity.leading,
                  dense: true,
                  title: Text(portunT('Adjuntar una captura de mi pantalla',
                      'Attach a screenshot of my screen')),
                  subtitle: Text(portunT(
                      'La ven solo los técnicos de soporte. Cierre antes lo que no quiera mostrar.',
                      'Only support technicians see it. Close anything you do not want to show first.')),
                ),
                if (error != null)
                  Text(error!,
                      style: TextStyle(color: Theme.of(ctx).colorScheme.error)),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: sending ? null : () => portunMyTickets(ctx),
            child: Text(portunT('Mis pedidos', 'My requests')),
          ),
          TextButton(
            onPressed: sending ? null : () => Navigator.of(ctx).pop(),
            child: Text(portunT('Cancelar', 'Cancel')),
          ),
          ElevatedButton(
            onPressed: sending ? null : send,
            child: Text(sending
                ? portunT('Enviando…', 'Sending…')
                : portunT('Enviar', 'Send')),
          ),
        ],
      );
    }),
  );
  subject.dispose();
  description.dispose();
  name.dispose();
  contact.dispose();
}

// Portun: «Mis pedidos». El servicio consulta la consola (ID + uuid) y deja el resultado en las opciones.
Future<String> _portunQueryTickets() async {
  final before = await bind.mainGetOption(key: 'portun-tickets-result');
  await bind.mainSetOption(
      key: 'portun-tickets-query',
      value: DateTime.now().millisecondsSinceEpoch.toString());
  for (var i = 0; i < 20; i++) {
    await Future.delayed(const Duration(seconds: 1));
    final r = await bind.mainGetOption(key: 'portun-tickets-result');
    if (r.isNotEmpty && r != before) return r;
  }
  return '';
}

String _portunWhen(String iso) {
  final d = DateTime.tryParse(iso)?.toLocal();
  if (d == null) return '';
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(d.day)}/${two(d.month)}/${d.year} ${two(d.hour)}:${two(d.minute)}';
}

const _portunStatus = {
  'open': ['Abierto', 'Open'],
  'in_progress': ['En curso', 'In progress'],
  'closed': ['Cerrado', 'Closed'],
};

Widget _portunTicketsBody(BuildContext ctx, String r) {
  final sp = r.indexOf(' ');
  final rest = sp < 0 ? '' : r.substring(sp + 1);
  List<dynamic>? list;
  String? error;
  if (rest.startsWith('ok ')) {
    try {
      list = jsonDecode(rest.substring(3)) as List<dynamic>;
    } catch (_) {
      error = portunT('Respuesta no válida.', 'Invalid response.');
    }
  } else if (rest.startsWith('error ')) {
    error = rest.substring(6);
  } else {
    error = portunT('El servicio de Portun no respondió. Inténtelo de nuevo.',
        'The Portun service did not respond. Please try again.');
  }
  if (error != null || list == null) {
    return Text(error ?? '',
        style: TextStyle(color: Theme.of(ctx).colorScheme.error));
  }
  if (list.isEmpty) {
    return Text(
        portunT('No tiene pedidos recientes.', 'You have no recent requests.'));
  }
  return ConstrainedBox(
    constraints: const BoxConstraints(maxHeight: 360),
    child: ListView(
      shrinkWrap: true,
      children: list.map((k) {
        final m = k as Map<String, dynamic>;
        final code = (m['status'] ?? '').toString();
        final st = _portunStatus[code] ?? [code, code];
        final who = (m['technician'] ?? '').toString();
        final sub = [
          portunT(st[0], st[1]),
          if (who.isNotEmpty) portunT('Lo atiende $who', 'Handled by $who'),
          _portunWhen((m['updated_at'] ?? '').toString()),
        ].where((x) => x.isNotEmpty).join(' · ');
        final reply = (m['reply'] ?? '').toString().trim();
        return ListTile(
          dense: true,
          contentPadding: EdgeInsets.zero,
          leading: Icon(
              code == 'closed' ? Icons.check_circle_outline : Icons.schedule,
              size: 20),
          title: Text('#${m['number']} · ${m['subject']}'),
          subtitle: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(sub),
              // Portun: última respuesta del equipo de soporte (los comentarios internos no llegan aquí)
              if (reply.isNotEmpty)
                Container(
                  width: double.infinity,
                  margin: const EdgeInsets.only(top: 6),
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: Theme.of(ctx).colorScheme.surfaceContainerHighest,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                          portunT('Respuesta de soporte', 'Support reply') +
                              (_portunWhen((m['reply_at'] ?? '').toString()).isEmpty
                                  ? ''
                                  : ' · ${_portunWhen((m['reply_at'] ?? '').toString())}'),
                          style: Theme.of(ctx).textTheme.labelSmall),
                      const SizedBox(height: 2),
                      SelectableText(reply),
                    ],
                  ),
                ),
            ],
          ),
        );
      }).toList(),
    ),
  );
}

Future<void> portunMyTickets(BuildContext context) async {
  final query = _portunQueryTickets();
  await showDialog<void>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text(portunT('Mis pedidos', 'My requests')),
      content: SizedBox(
        width: 440,
        child: FutureBuilder<String>(
          future: query,
          builder: (ctx, snap) => snap.hasData
              ? _portunTicketsBody(ctx, snap.data!)
              : const SizedBox(
                  height: 80, child: Center(child: CircularProgressIndicator())),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(ctx).pop(),
          child: Text(portunT('Cerrar', 'Close')),
        ),
      ],
    ),
  );
}
"""
HF = 'flutter/lib/common/widgets/portun_help.dart'
if ((rd(HF) if (root / HF).exists() else '') != HELP.lstrip('\n')):
    wr(HF, HELP.lstrip('\n')); print(f'  escrito: {HF}')
else:
    print(f'  ya aplicado: {HF}')
HP3 = 'flutter/lib/desktop/pages/desktop_home_page.dart'
once(HP3, "import '../../common/widgets/portun_cobrand.dart';\n",
     "import '../../common/widgets/portun_cobrand.dart';\nimport '../../common/widgets/portun_help.dart';\n", "portun_help.dart';")
once(HP3, """                    ]).marginOnly(bottom: 4),
                ],""", """                    ]).marginOnly(bottom: 4),
                  // Portun: «Pedir ayuda» (abre un ticket en la consola)
                  FilledButton.tonalIcon(
                    onPressed: () => portunAskHelp(context),
                    icon: const Icon(Icons.support_agent, size: 18),
                    label: Text(_pt('Pedir ayuda', 'Ask for help')),
                    style: FilledButton.styleFrom(
                        visualDensity: VisualDensity.compact,
                        padding: const EdgeInsets.symmetric(horizontal: 12)),
                  ).marginOnly(bottom: 4),
                ],""", 'Portun: «Pedir ayuda»')
once('src/hbbs_http/sync.rs',
"""                    Config::set_option("portun-send-logs-result".to_owned(), format!("{} {result}", hbb_common::get_time()));
                }
""",
"""                    Config::set_option("portun-send-logs-result".to_owned(), format!("{} {result}", hbb_common::get_time()));
                }
                // Portun: «Pedir ayuda». La pantalla deja el pedido (JSON) y el servicio abre el ticket en la consola.
                let ticket = Config::get_option("portun-ticket");
                if !ticket.is_empty() {
                    Config::set_option("portun-ticket".to_owned(), "".to_owned());
                    let result = match serde_json::from_str::<serde_json::Value>(&ticket) {
                        Ok(mut body) if body.is_object() => {
                            body["id"] = serde_json::json!(id.as_str());
                            body["uuid"] = serde_json::json!(crate::encode64(hbb_common::get_uuid()));
                            match crate::post_request(url.replace("heartbeat", "portun_ticket"), body.to_string(), "").await {
                                Ok(x) => match serde_json::from_str::<serde_json::Value>(&x) {
                                    Ok(v) if v["number"].is_u64() => format!("ok {}", v["number"]),
                                    Ok(v) if v["error"].is_string() => format!("error {}", v["error"].as_str().unwrap_or_default()),
                                    _ => "error La consola no respondió como se esperaba.".to_owned(),
                                },
                                Err(e) => {
                                    log::warn!("Portun: pedir ayuda: {e}");
                                    "error No se pudo conectar con la consola de soporte.".to_owned()
                                }
                            }
                        }
                        _ => "error Pedido no válido.".to_owned(),
                    };
                    log::info!("Portun: pedir ayuda: {}", result.chars().take(120).collect::<String>());
                    Config::set_option("portun-ticket-result".to_owned(), format!("{} {result}", hbb_common::get_time()));
                }
""", 'portun-ticket-result')

print('58. «Mis pedidos»: el usuario ve el estado de sus tickets y la última respuesta de soporte (diálogo «Pedir ayuda»)')
# El diálogo está en portun_help.dart (paso 57). Aquí, el servicio: consulta la consola con el ID y el uuid.
once('src/hbbs_http/sync.rs',
"""                    Config::set_option("portun-ticket-result".to_owned(), format!("{} {result}", hbb_common::get_time()));
                }
""",
"""                    Config::set_option("portun-ticket-result".to_owned(), format!("{} {result}", hbb_common::get_time()));
                }
                // Portun: «Mis pedidos». La pantalla pide el estado de los tickets de este equipo.
                if !Config::get_option("portun-tickets-query").is_empty() {
                    Config::set_option("portun-tickets-query".to_owned(), "".to_owned());
                    let body = serde_json::json!({ "id": id.as_str(), "uuid": crate::encode64(hbb_common::get_uuid()) });
                    let result = match crate::post_request(url.replace("heartbeat", "portun_ticket_status"), body.to_string(), "").await {
                        Ok(x) => match serde_json::from_str::<serde_json::Value>(&x) {
                            Ok(v) if v["tickets"].is_array() => format!("ok {}", v["tickets"]),
                            Ok(v) if v["error"].is_string() => format!("error {}", v["error"].as_str().unwrap_or_default()),
                            _ => "error La consola no respondió como se esperaba.".to_owned(),
                        },
                        Err(e) => {
                            log::warn!("Portun: mis pedidos: {e}");
                            "error No se pudo conectar con la consola de soporte.".to_owned()
                        }
                    };
                    Config::set_option("portun-tickets-result".to_owned(), format!("{} {result}", hbb_common::get_time()));
                }
""", 'portun-tickets-result')

print('59. «Pedir ayuda»: captura de pantalla opcional (casilla desmarcada por defecto)')
once('src/hbbs_http/sync.rs', '#[cfg(not(any(target_os = "ios")))]\n#[tokio::main(flavor = "current_thread")]\nasync fn start_hbbs_sync_async() {\n', '/// Portun: captura de toda la pantalla del usuario para «Pedir ayuda» (JPEG, 1600 px de ancho como máximo).\n/// La hace el propio programa en la sesión del usuario (`--portun-capture <salida>`, como los avisos de la consola):\n/// escribe a un .tmp y lo renombra al terminar; si falla, deja el motivo en <salida>.err. Sin sesión o con error: nada.\n#[cfg(windows)]\nasync fn portun_capture_screen() -> Option<Vec<u8>> {\n    let shot = portun_capture_screen_inner().await;\n    if shot.is_none() {\n        log::warn!("Portun: no se pudo hacer la captura de pantalla");\n    }\n    shot\n}\n\n#[cfg(windows)]\nasync fn portun_capture_screen_inner() -> Option<Vec<u8>> {\n    // versiones anteriores dejaban un script de PowerShell junto al programa\n    if let Some(dir) = std::env::current_exe().ok().and_then(|p| p.parent().map(|d| d.to_path_buf())) {\n        std::fs::remove_file(dir.join("portun-captura.ps1")).ok();\n    }\n    let root = crate::platform::is_root();\n    let out = if root {\n        format!("C:\\\\Users\\\\Public\\\\portun-{}.jpg", hbb_common::get_time())\n    } else {\n        std::env::temp_dir().join(format!("portun-{}.jpg", hbb_common::get_time())).to_string_lossy().into_owned()\n    };\n    let err = format!("{out}.err");\n    if root {\n        if let Err(e) = crate::platform::run_as_user(vec!["--portun-capture", &out]) {\n            log::warn!("Portun: captura: {e}");\n            return None;\n        }\n    } else if let Err(e) = crate::platform::portun_capture_jpeg(&out) {\n        std::fs::write(&err, e.to_string()).ok();\n    }\n    log::info!("Portun: captura: lanzada");\n    let t0 = std::time::Instant::now();\n    let mut shot = None;\n    for _ in 0..60 {\n        if let Ok(e) = std::fs::read_to_string(&err) {\n            log::warn!("Portun: captura: error: {}", e.trim().chars().take(600).collect::<String>());\n            break;\n        }\n        if let Ok(b) = std::fs::read(&out) {\n            if b.len() > 3 && b.len() <= 1_000_000 && b[0] == 0xFF && b[1] == 0xD8 {\n                shot = Some(b);\n            } else {\n                log::warn!("Portun: captura descartada ({} bytes)", b.len());\n            }\n            break;\n        }\n        hbb_common::sleep(0.5).await;\n    }\n    match &shot {\n        Some(b) => log::info!("Portun: captura: {} bytes en {:.1} s", b.len(), t0.elapsed().as_secs_f32()),\n        None => log::warn!(\n            "Portun: captura: sin imagen tras {:.1} s (archivo temporal: {})",\n            t0.elapsed().as_secs_f32(),\n            if std::path::Path::new(&format!("{out}.tmp")).exists() { "sí" } else { "no" }\n        ),\n    }\n    std::fs::remove_file(&out).ok();\n    std::fs::remove_file(format!("{out}.tmp")).ok();\n    std::fs::remove_file(&err).ok();\n    shot\n}\n\n#[cfg(not(any(target_os = "ios")))]\n#[tokio::main(flavor = "current_thread")]\nasync fn start_hbbs_sync_async() {\n', 'portun_capture_screen() -> Option')
once('src/core_main.rs', '            } else if args[0] == "--after-install" {', '            } else if args[0] == "--portun-capture" {\n                // Portun: captura de pantalla para «Pedir ayuda», en la sesión del usuario\n                if let Some(out) = args.get(1) {\n                    if let Err(e) = platform::portun_capture_jpeg(out) {\n                        log::warn!("Portun: captura: {e}");\n                        std::fs::write(format!("{out}.err"), e.to_string()).ok();\n                    }\n                }\n                return None;\n            } else if args[0] == "--after-install" {', 'args[0] == "--portun-capture"')
once('src/platform/windows.rs', '/// Portun: cuadro de mensaje encima de todo', '/// Portun: captura de todo el escritorio (todas las pantallas) en JPEG de hasta 1600 px de ancho, para «Pedir ayuda».\n/// Se ejecuta en la sesión del usuario; escribe <salida>.tmp y lo renombra a <salida> al terminar.\npub fn portun_capture_jpeg(out: &str) -> ResultType<()> {\n    use windows::Win32::Graphics::Gdi::{\n        BitBlt, CreateCompatibleBitmap, CreateCompatibleDC, DeleteDC, DeleteObject, GetDC, GetDIBits, ReleaseDC,\n        SelectObject, BITMAPINFO, BITMAPINFOHEADER, BI_RGB, CAPTUREBLT, DIB_RGB_COLORS, SRCCOPY,\n    };\n    use windows::Win32::UI::WindowsAndMessaging::{\n        GetSystemMetrics, SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN, SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN,\n    };\n    unsafe { winapi::um::winuser::SetProcessDPIAware() };\n    let (x, y, w, h) = unsafe {\n        (\n            GetSystemMetrics(SM_XVIRTUALSCREEN),\n            GetSystemMetrics(SM_YVIRTUALSCREEN),\n            GetSystemMetrics(SM_CXVIRTUALSCREEN),\n            GetSystemMetrics(SM_CYVIRTUALSCREEN),\n        )\n    };\n    if w <= 0 || h <= 0 || w > 32_000 || h > 32_000 {\n        bail!("tamaño de pantalla no válido: {w}x{h}");\n    }\n    let mut bgra = vec![0u8; w as usize * h as usize * 4];\n    let lines = unsafe {\n        let screen = GetDC(None);\n        if screen.is_invalid() {\n            bail!("no se pudo abrir la pantalla");\n        }\n        let mem = CreateCompatibleDC(Some(screen));\n        let bmp = CreateCompatibleBitmap(screen, w, h);\n        let old = SelectObject(mem, bmp.into());\n        let copied = BitBlt(mem, 0, 0, w, h, Some(screen), x, y, SRCCOPY | CAPTUREBLT);\n        let mut bi = BITMAPINFO::default();\n        bi.bmiHeader.biSize = std::mem::size_of::<BITMAPINFOHEADER>() as u32;\n        bi.bmiHeader.biWidth = w;\n        bi.bmiHeader.biHeight = -h; // de arriba abajo\n        bi.bmiHeader.biPlanes = 1;\n        bi.bmiHeader.biBitCount = 32;\n        bi.bmiHeader.biCompression = BI_RGB.0;\n        let lines = GetDIBits(mem, bmp, 0, h as u32, Some(bgra.as_mut_ptr() as *mut _), &mut bi, DIB_RGB_COLORS);\n        SelectObject(mem, old);\n        let _ = DeleteObject(bmp.into());\n        let _ = DeleteDC(mem);\n        ReleaseDC(None, screen);\n        if let Err(e) = copied {\n            bail!("no se pudo copiar la pantalla: {e}");\n        }\n        lines\n    };\n    if lines != h {\n        bail!("no se pudo leer la imagen de la pantalla ({lines} de {h} líneas)");\n    }\n    let mut rgb = Vec::with_capacity(w as usize * h as usize * 3);\n    for px in bgra.chunks_exact(4) {\n        rgb.extend_from_slice(&[px[2], px[1], px[0]]);\n    }\n    let img = image::RgbImage::from_raw(w as u32, h as u32, rgb).ok_or_else(|| anyhow!("imagen no válida"))?;\n    let img = if w > 1600 {\n        let nh = (h as u64 * 1600 / w as u64).max(1) as u32;\n        image::imageops::resize(&img, 1600, nh, image::imageops::FilterType::Triangle)\n    } else {\n        img\n    };\n    let tmp = format!("{out}.tmp");\n    {\n        let f = std::io::BufWriter::new(std::fs::File::create(&tmp)?);\n        image::codecs::jpeg::JpegEncoder::new_with_quality(f, 70).encode_image(&img)?;\n    }\n    std::fs::rename(&tmp, out)?;\n    Ok(())\n}\n\n/// Portun: cuadro de mensaje encima de todo', 'fn portun_capture_jpeg(')
once('src/hbbs_http/sync.rs', '                            body["uuid"] = serde_json::json!(crate::encode64(hbb_common::get_uuid()));\n', '                            body["uuid"] = serde_json::json!(crate::encode64(hbb_common::get_uuid()));\n                            // Portun: captura de pantalla, solo si el usuario marcó la casilla\n                            if body["screenshot"] == serde_json::json!(true) {\n                                #[cfg(windows)]\n                                {\n                                    body["screenshot"] = match portun_capture_screen().await {\n                                        Some(b) => serde_json::json!(crate::encode64(b)),\n                                        None => serde_json::Value::Null,\n                                    };\n                                }\n                                #[cfg(not(windows))]\n                                {\n                                    body["screenshot"] = serde_json::Value::Null;\n                                }\n                            }\n', 'solo si el usuario marcó la casilla')
