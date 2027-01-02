"""Aplica los cambios de «Portun» a una copia del código de RustDesk (probado con la etiqueta 1.5.5).

Uso:  py -3.11 portun_patch.py <carpeta-de-rustdesk>

Parte del código de RustDesk sin cambios: para volver a aplicarlo sobre una copia ya cambiada, primero
restaurar los archivos de la etiqueta (ver restaurar() más abajo, o la opción --desde-etiqueta).

Qué cambia:
  1. src/common.rs: el programa aplica al arrancar una configuración compilada dentro
     (res/portun-client.json): nombre «Portun», servidor fijo y opciones. Copia la configuración
     de los nombres anteriores del programa (OLD_APP_NAMES, hoy ninguno) la primera vez, con el ID del equipo.
  2. res/portun-client.json: plantilla SIN datos del servidor. En la compilación la rellena
     res/portun_config.py con los secretos del repositorio (no quedan en el código público).
  3. Iconos de Portun (marca/portun/assets, generados desde el SVG maestro).
  4. Nombre, empresa y avisos en los metadatos de Windows.
  5. .github/workflows/portun-windows.yml: compilación solo de Windows x64, a mano, que publica
     el instalador como «portun-<versión>-x86_64.exe».
  6. README.md (Portun) y NOTICE (avisos legales, AGPL-3.0); quita la documentación de RustDesk.
  7-10. Fase 2 (portun_fase2.py): paleta de Portun, pantalla principal nueva (tarjeta con ID y
     contraseña, QR, cifrado, lema), icono de bandeja con estado y ejecutable de soporte rápido.
  40-51. Fase 5 (portun_fase5.py): nombres de archivo del programa (portun.exe, libportun.dll,
     RuntimeBroker_portun.exe) en todas las plataformas, impresora remota propia
     («Portun Printer» con el controlador «Microsoft Print to PDF» de Windows), cierre del chat
     desde el técnico, borrado de los archivos con el nombre anterior al actualizar, clave de
     despliegue masivo en el latido y nombre fijo de la clase del puente Flutter-Rust.
  50-51. Dependencias de la compilación desde terceros/ (motor de Flutter, controlador de pantalla
     virtual y TempTopMostWindow, copiados a este repositorio) y ventana «PortunPrivacyWindow».
  Versión propia de Portun (PORTUN_VERSION) en Cargo, Flutter y el flujo de compilación.
  52. Sin consultas a api.rustdesk.com para buscar actualizaciones.
  53. Terminal: si PowerShell no muestra nada en 10 s, se abre el Símbolo del sistema.
  54. Copiar y pegar archivos con varias conexiones a la vez (una del cliente web no lo apaga).
  55. La X de la ventana de conexión del usuario la minimiza en vez de cortar la sesión.
  55b. Ventana de conexión del usuario: cabecera con el cobre de Portun, ID con espacios y aviso
       «acepte solo si reconoce a quien se conecta» antes de aceptar.
  56. Bloquear el equipo al terminar la sesión cuando la estrategia de la consola lo impone.
  57. «Pedir ayuda» en la pantalla principal: abre un ticket en la consola de soporte.
  58. «Mis pedidos»: el usuario ve el estado de sus tickets (diálogo «Pedir ayuda»).
  59. «Pedir ayuda»: captura de pantalla opcional (casilla desmarcada por defecto).
  60. Fase 6 (portun_fase6.py): instalador MSI (res/msi, WiX 4) en español, con la licencia de Portun; reemplaza
     una instalación hecha con el .exe. La compilación publica portun-<versión>-x86_64.msi.
  61. Fase 7 (portun_fase7.py): aplicación de Android (net.portun.app): textos, iconos y libportun.so. La compilación
     publica portun-<versión>-aarch64.apk y portun-<versión>-armv7.apk.
  62. Fase 8 (portun_fase8.py): aplicación de macOS (Portun.app, net.portun.mac) con su icono. La compilación publica
     portun-<versión>-aarch64.dmg (sin firma de Apple por ahora; el de Intel se quitó en la fase 17).
  63. Fase 9 (portun_fase9.py): aplicación de iOS (Portun, net.portun.ios) con su icono. La compilación deja un .ipa
     sin firmar como artefacto de prueba (no se publica hasta tener la cuenta de Apple Developer).
  64. Fase 10 (portun_fase10.py): sincronización con lo que se cambió directo en el repositorio
     (CI de macOS/iOS, publicar versión, instalador que espera, registros a pedido, pantalla principal 2.0.5).
  65. Fase 11 (portun_fase11.py): la bandeja de Windows muestra si el equipo está conectado al servidor
     (texto al pasar el mouse y punto ámbar sin conexión), además de las sesiones remotas activas.
  66-69. Fase 12 (portun_fase12.py): «Copiar mi ID» y «Pedir ayuda» en la bandeja, aviso al terminar una sesión remota, hora de arranque en el latido
  70. Fase 12: novedades de NOVEDADES.md en la descripción de la versión publicada
  71. Fase 13 (portun_fase13.py): el inventario informa todos los antivirus del Centro de seguridad de Windows
  72-75. Fase 14 (portun_fase14.py): franja de sesión activa, estado en la tarjeta del ID, opciones avanzadas y modo oscuro
  76-78. Fase 15 (portun_fase15.py): actualización que reintenta data\\app.so, registra lo que falte y reabre la bandeja
  79. Fase 16 (portun_fase16.py): el inventario informa los archivos de la ventana que faltan

Es idempotente: ejecutarlo dos veces no duplica nada. Falla con un mensaje claro si el código
de RustDesk cambió y algún punto ya no coincide (revisar a mano en ese caso).
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

APP_NAME = 'Portun'
PRODUCT = 'Portun'
COMPANY = 'Portun'
OLD_APP_NAMES = []                                    # nombres anteriores del programa (ninguno): se migraría su configuración
WEB, PRIVACY, SOURCE = 'https://portun.net', 'https://portun.net/privacy', 'https://gitlab.com/portun/portun'
OBS, COBRE, VERDE, MARFIL, ACERO = '0E1116', 'B8652A', '0F766E', 'F4F1EA', '5B6472'
ASSETS = Path(__file__).resolve().parent / 'marca' / 'portun' / 'assets'
MASTER_SVG = Path(__file__).resolve().parent / 'marca' / 'portun' / 'portun-isotipo.svg'

root = Path(sys.argv[1]).resolve()
# Archivos de RustDesk que este script cambia: con --desde-etiqueta se restauran antes desde la etiqueta 1.5.5.
TOUCHED = ['src/common.rs', 'src/lib.rs', 'src/core_main.rs', 'src/tray.rs', 'src/server/connection.rs', 'src/whiteboard/mod.rs',
           'src/whiteboard/client.rs', 'src/whiteboard/windows.rs', 'libs/base/protos/message.proto', 'libs/scrap/src/common/record.rs', 'libs/portable/src/ui.rs', 'libs/portable/src/main.rs',
           'libs/portable/Cargo.toml', 'libs/portable/src/res/label.png', 'libs/portable/src/res/spin.gif', 'src/client.rs', 'src/hbbs_http/sync.rs', 'src/lan.rs', 'src/platform/windows.rs',
           'src/server/input_service.rs', 'src/ui_session_interface.rs', 'src/flutter_ffi.rs', 'Cargo.toml',
           'flutter/lib/common.dart', 'flutter/lib/desktop/pages/desktop_setting_page.dart',
           'flutter/lib/desktop/pages/desktop_home_page.dart', 'flutter/lib/desktop/pages/remote_page.dart', 'flutter/lib/desktop/pages/file_manager_page.dart', 'flutter/lib/desktop/pages/file_manager_tab_page.dart', 'flutter/lib/utils/multi_window_manager.dart', 'flutter/lib/desktop/pages/terminal_page.dart', 'flutter/lib/common/widgets/chat_page.dart', 'flutter/lib/desktop/widgets/remote_toolbar.dart', 'flutter/lib/desktop/pages/install_page.dart',
           'flutter/lib/desktop/pages/connection_page.dart', 'flutter/lib/mobile/pages/connection_page.dart',
           'flutter/lib/mobile/pages/settings_page.dart', 'flutter/windows/runner/Runner.rc', 'flutter/windows/runner/flutter_window.cpp',
           'flutter/windows/runner/resources/app_icon.ico', 'flutter/assets/icon.svg', 'res/icon.ico', 'res/tray-icon.ico',
           'res/icon.png', 'res/mac-icon.png', 'res/32x32.png', 'res/64x64.png', 'res/128x128.png', 'res/128x128@2x.png',
           '.github/workflows/flutter-build.yml',
           # fase 5 (nombres de archivo del programa)
           'Cargo.lock', 'build.py', 'examples/ipc.rs', 'src/main.rs', 'src/service.rs', 'src/privacy_mode/win_topmost_window.rs',
           'flutter/build_fdroid.sh', 'flutter/lib/models/native_model.dart', 'flutter/windows/CMakeLists.txt',
           'flutter/windows/runner/main.cpp', 'flutter/windows/runner/service_control.h', 'flutter/linux/CMakeLists.txt',
           'flutter/linux/main.cc', 'flutter/macos/Runner.xcodeproj/project.pbxproj', 'flutter/ios/Runner.xcodeproj/project.pbxproj',
           'libs/portable/src/bin_reader.rs', 'flutter/lib/desktop/widgets/tabbar_widget.dart', 'src/auth_2fa.rs',
           'libs/remote_printer/src/lib.rs', 'libs/remote_printer/src/setup/setup.rs', 'src/server/printer_service.rs',
           'flutter/lib/models/chat_model.dart', '.github/workflows/bridge.yml', 'flutter/run.sh',
           '.github/workflows/third-party-RustDeskTempTopMostWindow.yml', 'libs/portable/Cargo.lock',
           'flutter/pubspec.yaml', 'src/server/terminal_helper.rs', 'src/ui_cm_interface.rs', 'flutter/lib/desktop/pages/server_page.dart',
           # fase 6 (instalador MSI)
           'res/msi/preprocess.py', 'res/msi/Package/Package.wixproj', 'res/msi/Package/Package.wxs', 'res/msi/Package/License.rtf',
           'res/msi/Package/Components/RustDesk.wxs', 'res/msi/Package/Components/Regs.wxs',
           'res/msi/Package/Fragments/CustomActions.wxs', 'res/msi/CustomActions/CustomActions.cpp',
           # fase 7 (Android)
           'flutter/android/app/build.gradle', 'flutter/android/app/src/main/AndroidManifest.xml',
           'flutter/android/app/src/main/kotlin/ffi.kt', 'flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/BootReceiver.kt',
           'flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainService.kt',
           'flutter/android/app/src/main/res/values/strings.xml', 'flutter/android/app/src/main/res/values/ic_launcher_background.xml',
           *[f'flutter/android/app/src/main/res/mipmap-{d}/{f}' for d in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi')
             for f in ('ic_launcher.png', 'ic_launcher_round.png', 'ic_launcher_foreground.png', 'ic_stat_logo.png')],
           # fase 8 (macOS)
           'flutter/macos/Runner/Configs/AppInfo.xcconfig', 'flutter/macos/Runner/Info.plist', 'flutter/macos/Runner/AppIcon.icns',
           # fase 9 (iOS)
           'flutter/ios/Runner/Info.plist', 'flutter/ios/Runner.xcodeproj/project.pbxproj'] + [
           f'flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-{t}.png' for t in (
               '1024x1024@1x', '20x20@1x', '20x20@2x', '20x20@3x', '29x29@1x', '29x29@2x', '29x29@3x', '40x40@1x',
               '40x40@2x', '40x40@3x', '60x60@2x', '60x60@3x', '76x76@1x', '76x76@2x', '83.5x83.5@2x')]
if '--desde-etiqueta' in sys.argv:
    subprocess.run(['git', '-C', str(root), 'checkout', '1.5.5', '--', *TOUCHED], check=True)
    print('restaurados desde la etiqueta 1.5.5:', len(TOUCHED), 'archivos')
if not (root / '.github/workflows/flutter-build.yml').exists():
    sys.exit('ERROR: falta .github/workflows/flutter-build.yml (el patch lo quita al terminar): ejecutar con --desde-etiqueta')
def rd(p): return (root / p).read_text(encoding='utf-8')
def wr(p, s): (root / p).write_text(s, encoding='utf-8', newline='\n')
def once(path, old, new, marker):
    s = rd(path)
    if marker in s: return print(f'  ya aplicado: {path}')
    if s.count(old) != 1: sys.exit(f'ERROR: {path}: el fragmento a cambiar no aparece una sola vez. Revisar a mano.')
    wr(path, s.replace(old, new, 1)); print(f'  cambiado: {path}')

print('1. configuración interna (src/common.rs)')
once('src/common.rs',
"""    let Ok(mut data) =
        serde_json::from_slice::<std::collections::HashMap<String, serde_json::Value>>(&data)
    else {
        log::error!("Failed to parse custom client config");
        return;
    };

    if let Some(app_name) = data.remove("app-name") {""",
"""    let Ok(data) =
        serde_json::from_slice::<std::collections::HashMap<String, serde_json::Value>>(&data)
    else {
        log::error!("Failed to parse custom client config");
        return;
    };
    apply_custom_client(data);
}

/// Portun: aplica una configuración de cliente personalizado ya comprobada
/// (la firmada de custom.txt o la compilada dentro del programa).
pub fn apply_custom_client(mut data: std::collections::HashMap<String, serde_json::Value>) {
    if let Some(app_name) = data.remove("app-name") {""", 'pub fn apply_custom_client(')
once('src/common.rs',
"""pub fn load_custom_client() {
""",
"""pub fn load_custom_client() {
    // Portun: configuración compilada dentro del programa (res/portun-client.json, rellenada
    // en la compilación con el servidor de Portun). Va primero: un custom.txt firmado la ampliaría.
    match serde_json::from_str::<std::collections::HashMap<String, serde_json::Value>>(include_str!(
        "../res/portun-client.json"
    )) {
        Ok(data) => apply_custom_client(data),
        Err(e) => log::error!("Portun: configuración interna no válida: {}", e),
    }
""", 'res/portun-client.json')

print('1m. migración desde el nombre anterior y «Enviar registros» (src/common.rs, src/core_main.rs, sync.rs)')
once('src/common.rs',
"""            *config::APP_NAME.write().unwrap() = app_name.to_owned();
""",
"""            *config::APP_NAME.write().unwrap() = app_name.to_owned();
            #[cfg(not(any(target_os = "android", target_os = "ios")))]
            portun_migrate_config(PORTUN_OLD_APP_NAMES);
""", 'portun_migrate_config(PORTUN_OLD_APP_NAMES)')
PORTUN_RS = r'''/// Portun: nombres anteriores del programa. Su configuración (con el ID y las claves del equipo) se copia la
/// primera vez que Portun arranca en cada perfil (el del servicio y el de cada usuario). La antigua no se borra.
pub const PORTUN_OLD_APP_NAMES: &[&str] = &[@OLD@];
/// Marca que deja la migración junto a la configuración: la importación del instalador no debe pisar ese ID.
pub const PORTUN_MIGRATED_MARK: &str = "portun-migrated";

#[cfg(not(any(target_os = "android", target_os = "ios")))]
fn portun_migrate_config(olds: &[&str]) {
    let new_file = config::Config::file();
    if new_file.exists() {
        return;
    }
    let new_name = config::APP_NAME.read().unwrap().clone();
    let Some(new_dir) = new_file.parent().map(|p| p.to_path_buf()) else { return };
    let Some(app_dir) = new_dir.parent() else { return };
    let Some(root) = app_dir.parent() else { return };
    let lower = app_dir.file_name().map(|n| n.to_string_lossy() != new_name).unwrap_or(false);
    for old in olds {
        if old.eq_ignore_ascii_case(&new_name) {
            continue;
        }
        let old_dir = root.join(if lower { old.to_lowercase() } else { old.to_string() }).join("config");
        if !old_dir.join(format!("{old}.toml")).exists() {
            continue;
        }
        match portun_copy_dir(&old_dir, &new_dir, old, &new_name) {
            Ok(n) => {
                std::fs::write(new_dir.join(PORTUN_MIGRATED_MARK), old).ok();
                log::info!("Portun: {n} archivos de configuración copiados desde {}", old_dir.display());
            }
            Err(e) => log::error!("Portun: no se pudo copiar la configuración de {}: {e}", old_dir.display()),
        }
        return;
    }
}

#[cfg(not(any(target_os = "android", target_os = "ios")))]
fn portun_copy_dir(from: &std::path::Path, to: &std::path::Path, old: &str, new: &str) -> std::io::Result<usize> {
    std::fs::create_dir_all(to)?;
    let mut n = 0;
    for e in std::fs::read_dir(from)? {
        let e = e?;
        let name = e.file_name().to_string_lossy().to_string();
        let target = to.join(match name.strip_prefix(old) {
            Some(rest) => format!("{new}{rest}"),
            None => name.clone(),
        });
        if e.file_type()?.is_dir() {
            n += portun_copy_dir(&e.path(), &target, old, new)?;
        } else if !target.exists() {
            std::fs::copy(e.path(), &target)?;
            n += 1;
        }
    }
    Ok(n)
}

/// Portun: «Enviar registros» (Acerca de). El final de los registros de este equipo (del servicio y de cada
/// usuario), para subirlos a la consola. Máximo 12 archivos, 192 KB por archivo y 1,5 MB en total.
#[cfg(not(any(target_os = "android", target_os = "ios")))]
pub fn portun_logs_body(id: &str) -> serde_json::Value {
    use std::io::{Read, Seek, SeekFrom};
    const PER_FILE: u64 = 192 * 1024;
    const TOTAL: usize = 1536 * 1024;
    fn walk(dir: &std::path::Path, depth: u8, out: &mut Vec<(std::time::SystemTime, std::path::PathBuf)>) {
        let Ok(rd) = std::fs::read_dir(dir) else { return };
        for e in rd.flatten() {
            let p = e.path();
            if p.is_dir() && depth < 2 {
                walk(&p, depth + 1, out);
            } else if p.extension().map(|x| x == "log").unwrap_or(false) {
                if let Ok(t) = e.metadata().and_then(|m| m.modified()) {
                    out.push((t, p));
                }
            }
        }
    }
    let mut files = vec![];
    let mut dirs = vec![config::Config::log_path()];
    #[cfg(windows)]
    {
        let users: std::path::PathBuf = std::env::var("PUBLIC")
            .ok()
            .and_then(|p| std::path::Path::new(&p).parent().map(|x| x.to_path_buf()))
            .unwrap_or_else(|| "C:\\Users".into());
        if let Ok(rd) = std::fs::read_dir(users) {
            for u in rd.flatten() {
                dirs.push(u.path().join("AppData").join("Roaming").join(get_app_name()).join("log"));
            }
        }
    }
    for d in &dirs {
        walk(d, 0, &mut files);
    }
    files.sort_by(|a, b| b.0.cmp(&a.0));
    files.dedup_by(|a, b| a.1 == b.1);
    let mut out = vec![];
    let mut total = 0;
    for (_, p) in files.into_iter().take(12) {
        let Ok(mut f) = std::fs::File::open(&p) else { continue };
        let len = f.metadata().map(|m| m.len()).unwrap_or(0);
        if len > PER_FILE {
            f.seek(SeekFrom::Start(len - PER_FILE)).ok();
        }
        let mut buf = vec![];
        (&mut f).take(PER_FILE).read_to_end(&mut buf).ok();
        let text = String::from_utf8_lossy(&buf).to_string();
        if total + text.len() > TOTAL {
            break;
        }
        total += text.len();
        out.push(serde_json::json!({ "name": p.to_string_lossy(), "text": text }));
    }
    serde_json::json!({
        "id": id,
        "uuid": crate::encode64(hbb_common::get_uuid()),
        "app": get_app_name(),
        "version": crate::VERSION,
        "files": out,
    })
}

'''.replace('@OLD@', ', '.join(f'"{n}"' for n in OLD_APP_NAMES))
once('src/common.rs', "/// Portun: aplica una configuración de cliente personalizado ya comprobada",
     PORTUN_RS + "/// Portun: aplica una configuración de cliente personalizado ya comprobada", 'pub const PORTUN_OLD_APP_NAMES')
once('src/core_main.rs',
"""    log::info!("import config from {:?} and {:?}", path, path2);
""",
"""    log::info!("import config from {:?} and {:?}", path, path2);
    // Portun: si el servicio acaba de copiar la configuración del nombre anterior (con su ID), no se pisa con la
    // del usuario que instala.
    if Config::file().with_file_name(crate::common::PORTUN_MIGRATED_MARK).exists() {
        log::info!("Portun: configuración migrada; no se importa la del instalador");
        return;
    }
""", 'PORTUN_MIGRATED_MARK).exists()')
once('src/hbbs_http/sync.rs',
"""                if config::option2bool("stop-service", &Config::get_option("stop-service")) {
                    continue;
                }
""",
"""                if config::option2bool("stop-service", &Config::get_option("stop-service")) {
                    continue;
                }
                // Portun: «Enviar registros» (Acerca de) deja la orden en las opciones; el servicio los sube.
                #[cfg(not(any(target_os = "android", target_os = "ios")))]
                if !Config::get_option("portun-send-logs").is_empty() {
                    Config::set_option("portun-send-logs".to_owned(), "".to_owned());
                    let body = crate::common::portun_logs_body(&id).to_string();
                    let result = match crate::post_request(url.replace("heartbeat", "portun_logs"), body, "").await {
                        Ok(x) if x.trim() == "OK" => "ok".to_owned(),
                        Ok(x) => format!("error: {}", x.chars().take(200).collect::<String>()),
                        Err(e) => format!("error: {e}"),
                    };
                    log::info!("Portun: envío de registros: {result}");
                    Config::set_option("portun-send-logs-result".to_owned(), format!("{} {result}", hbb_common::get_time()));
                }
""", 'portun-send-logs')

print('1b. instalador de Windows (src/platform/windows.rs)')
# El paquete trae «rustdesk.exe», pero con otro nombre de aplicación la instalación busca
# «<nombre>.exe». update_me ya renombra (rename_exe_cmd); install_me no lo hacía.
once('src/platform/windows.rs',
"""md \\"{path}\\"
{copy_exe}
reg add {subkey} /f
""",
"""md \\"{path}\\"
{copy_exe}
{rename_exe}
reg add {subkey} /f
""", '{copy_exe}\n{rename_exe}\nreg add {subkey} /f')
once('src/platform/windows.rs',
"""        copy_exe = copy_exe_cmd(&src_exe, &exe, &path)?,
        import_config = get_import_config(&exe),""",
"""        copy_exe = copy_exe_cmd(&src_exe, &exe, &path)?,
        rename_exe = rename_exe_cmd(&src_exe, &path)?,
        import_config = get_import_config(&exe),""", 'rename_exe = rename_exe_cmd(&src_exe, &path)?,\n        import_config')
once('src/platform/windows.rs',
"""    let caption = "RustDesk Output"
        .encode_utf16()""",
"""    let caption = format!("{} - mensaje", crate::get_app_name())
        .encode_utf16()""", '{} - mensaje')

# Portun: el instalador quita la instalación con el nombre anterior usando su propio desinstalador
# (servicio, accesos directos, impresora, cortafuegos). La configuración y el ID se copian al arrancar Portun.
once('src/platform/windows.rs',
"""    // Remember to check if `update_me` need to be changed if changing the `cmds`.
    // No need to merge the existing dup code, because the code in these two functions are too critical.
    // New code should be written in a common function.
    let cmds = format!(
        "
{uninstall_str}
chcp 65001
md \\"{path}\\"
""",
"""    // Portun: quitar la instalación con el nombre anterior (su propio desinstalador).
    let mut remove_old = String::new();
    for old in crate::common::PORTUN_OLD_APP_NAMES {
        if old.eq_ignore_ascii_case(&app_name) {
            continue;
        }
        let mut old_path = get_reg_of(&get_subkey(old, false), "InstallLocation");
        if old_path.is_empty() {
            old_path = format!("{}\\\\{}", std::env::var("ProgramFiles").unwrap_or("C:\\\\Program Files".to_owned()), old);
        }
        let old_exe = format!("{}\\\\{}.exe", old_path.trim_end_matches('\\\\'), old);
        if std::path::Path::new(&old_exe).exists() && validate_install_value(&old_exe).is_ok() {
            log::info!("Portun: se quitará la instalación anterior {old_exe}");
            remove_old.push_str(&format!("start \\"\\" /wait \\"{old_exe}\\" --uninstall\\r\\n"));
        }
    }
    // Remember to check if `update_me` need to be changed if changing the `cmds`.
    // No need to merge the existing dup code, because the code in these two functions are too critical.
    // New code should be written in a common function.
    let cmds = format!(
        "
{uninstall_str}
chcp 65001
{remove_old}
md \\"{path}\\"
""", '{remove_old}\nmd')

print('1c. nombre del programa en sysinfo (src/hbbs_http/sync.rs)')
# La consola distingue Portun del RustDesk oficial por este campo.
once('src/hbbs_http/sync.rs',
"""                    v["version"] = json!(crate::VERSION);
""",
"""                    v["version"] = json!(crate::VERSION);
                    v["app_name"] = json!(crate::get_app_name());
""", 'v["app_name"] = json!(crate::get_app_name());')

print('1w. encendido remoto (Wake-on-LAN): MAC en sysinfo y orden «wol» en el latido')
once('src/lan.rs',
"""#[inline]
fn get_broadcast_port() -> u16 {""",
'/// Portun: interfaces de red de este equipo (MAC, IPv4 y prefijo) para la consola: con ellas sabe qué equipo\n/// encendido comparte red con uno apagado y le pide el encendido remoto (Wake-on-LAN).\npub fn portun_lan_interfaces() -> Vec<serde_json::Value> {\n    let mut out = vec![];\n    for interface in default_net::get_interfaces() {\n        let Some(mac) = interface.mac_addr else { continue };\n        let mac = mac.address();\n        if mac == "00:00:00:00:00:00" {\n            continue;\n        }\n        for ipv4 in &interface.ipv4 {\n            if ipv4.addr.is_loopback() || ipv4.addr.is_link_local() || ipv4.addr.is_unspecified() {\n                continue;\n            }\n            out.push(serde_json::json!({ "mac": mac, "ip": ipv4.addr.to_string(), "prefix": ipv4.prefix_len }));\n        }\n    }\n    out.truncate(8);\n    out\n}\n\n/// Portun: la consola pide a este equipo que encienda otros de su red: paquete mágico por cada interfaz IPv4.\npub fn portun_send_wol(macs: &[String]) {\n    let interfaces = default_net::get_interfaces();\n    for mac in macs.iter().take(8) {\n        let Ok(mac_addr) = mac.parse() else { continue };\n        for interface in &interfaces {\n            for ipv4 in &interface.ipv4 {\n                if ipv4.addr.is_loopback() {\n                    continue;\n                }\n                log::info!("Portun: encendido remoto de {mac} desde {}", ipv4.addr);\n                allow_err!(wol::send_wol(mac_addr, None, Some(IpAddr::V4(ipv4.addr))));\n            }\n        }\n    }\n}\n\n#[inline]\nfn get_broadcast_port() -> u16 {', 'pub fn portun_send_wol(')
once('src/hbbs_http/sync.rs',
"""                    v["app_name"] = json!(crate::get_app_name());
""",
"""                    v["app_name"] = json!(crate::get_app_name());
                    // Portun: MAC e IP de cada interfaz, para el encendido remoto desde la consola
                    v["lan"] = json!(crate::lan::portun_lan_interfaces());
""", 'portun_lan_interfaces()')
once('src/hbbs_http/sync.rs',
"""                        if let Some(strategy) = rsp.remove("strategy") {""",
"""                        // Portun: la consola pide encender equipos apagados de esta misma red (Wake-on-LAN)
                        if let Some(wol) = rsp.remove("wol") {
                            if let Ok(macs) = serde_json::from_value::<Vec<String>>(wol) {
                                std::thread::spawn(move || crate::lan::portun_send_wol(&macs));
                            }
                        }
                        if let Some(strategy) = rsp.remove("strategy") {""", 'rsp.remove("wol")')

print('1d. «Acerca de Portun», instalador y enlaces (flutter)')
# Los encabezados de copyright del código no se tocan. Acerca de muestra la licencia, el enlace al código fuente y
# la atribución a RustDesk (AGPL-3.0, sección 5.d); NOTICE lleva los avisos completos.
DSP = 'flutter/lib/desktop/pages/desktop_setting_page.dart'
once(DSP, "import 'package:flutter_hbb/common.dart';\n",
     "import 'package:flutter_hbb/common.dart';\nimport 'package:flutter_svg/flutter_svg.dart'; // Portun\n",
     "import 'package:flutter_svg/flutter_svg.dart'; // Portun")
s_dsp = rd(DSP)
if 'Portun: «Acerca de»' in s_dsp: print(f'  ya aplicado: {DSP} (Acerca de)')
else:
    a = s_dsp.index('class _AboutState extends State<_About> {')
    b = s_dsp.index('      const linkStyle = TextStyle(decoration: TextDecoration.underline);', a)
    end_mark = '          ).marginOnly(left: _kContentHMargin)'
    c = s_dsp.index(end_mark, b) + len(end_mark)
    head_old = 'class _AboutState extends State<_About> {\n  @override\n  Widget build(BuildContext context) {'
    if s_dsp[a:a + len(head_old)] != head_old: sys.exit(f'ERROR: {DSP}: _AboutState cambió. Revisar a mano.')
    send_logs = '''class _AboutState extends State<_About> {
  // Portun: «Enviar registros». Deja la orden al servicio, que sube el final de los registros a la consola.
  Future<void> _portunSendLogs() async {
    final before = await bind.mainGetOption(key: 'portun-send-logs-result');
    await bind.mainSetOption(
        key: 'portun-send-logs',
        value: DateTime.now().millisecondsSinceEpoch.toString());
    showToast('Enviando registros a la consola…');
    for (var i = 0; i < 30; i++) {
      await Future.delayed(const Duration(seconds: 1));
      final r = await bind.mainGetOption(key: 'portun-send-logs-result');
      if (r.isNotEmpty && r != before) {
        showToast(r.endsWith(' ok')
            ? 'Registros enviados a la consola.'
            : 'No se pudieron enviar los registros.');
        return;
      }
    }
    showToast('El servicio de Portun no respondió.');
  }

  @override
  Widget build(BuildContext context) {'''
    body = '''      // Portun: «Acerca de» con isotipo, versión, enlaces, licencia AGPL-3.0 y atribución.
      const linkStyle = TextStyle(decoration: TextDecoration.underline);
      final scrollController = ScrollController();
      final subtle = Theme.of(context).brightness == Brightness.dark
          ? const Color(0xFFA3ABB6)
          : const Color(0xFF5B6472);
      Widget link(String text, void Function() onTap) => InkWell(
          onTap: onTap,
          child: Text(text, style: linkStyle).marginSymmetric(vertical: 4.0));
      return SingleChildScrollView(
        controller: scrollController,
        child: _Card(title: translate('About RustDesk'), children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 8.0),
              Row(children: [
                SvgPicture.asset('assets/icon.svg', width: 56, height: 56),
                const SizedBox(width: 14),
                Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('Portun',
                          style: TextStyle(
                              fontSize: 24, fontWeight: FontWeight.w700)),
                      SelectionArea(child: Text('Version: $version')),
                    ]),
              ]).marginSymmetric(vertical: 8.0),
              SelectionArea(
                  child: Text('${translate('Build Date')}: $buildDate')
                      .marginSymmetric(vertical: 4.0)),
              if (!isWeb)
                SelectionArea(
                    child: Text('${translate('Fingerprint')}: $fingerprint')
                        .marginSymmetric(vertical: 4.0)),
              SelectionArea(
                  child: Text('${translate('ID')}: $myId')
                      .marginSymmetric(vertical: 4.0)),
              link('Website', () => launchUrlString('@WEB@')),
              link('Privacy Statement', () => launchUrlString('@PRIVACY@')),
              link('Enviar registros', _portunSendLogs),
              const SizedBox(height: 12.0),
              if (license.isNotEmpty)
                SelectionArea(child: Text(license).marginSymmetric(vertical: 4.0)),
              const Text('This software is licensed under AGPL 3.0')
                  .marginSymmetric(vertical: 4.0),
              link('Source code is available here',
                  () => launchUrlString('@SOURCE@')),
              Text('Copyright © Portun. Originally forked from RustDesk 1.5.5.',
                      style: TextStyle(color: subtle, fontSize: 12))
                  .marginOnly(top: 12.0, bottom: 8.0),
            ],
          ).marginOnly(left: _kContentHMargin)'''.replace('@WEB@', WEB).replace('@PRIVACY@', PRIVACY).replace('@SOURCE@', SOURCE)
    s_dsp = s_dsp[:a] + send_logs + s_dsp[a + len(head_old):b] + body + s_dsp[c:]
    wr(DSP, s_dsp); print(f'  cambiado: {DSP} (Acerca de)')
IP = 'flutter/lib/desktop/pages/install_page.dart'
s_ip = rd(IP)
if PRIVACY in s_ip: print(f'  ya aplicado: {IP}')
else:
    if s_ip.count("'https://rustdesk.com/privacy.html'") != 2: sys.exit(f'ERROR: {IP}: enlace de privacidad inesperado. Revisar a mano.')
    wr(IP, s_ip.replace("'https://rustdesk.com/privacy.html'", f"'{PRIVACY}'")); print(f'  cambiado: {IP}')
# Enlaces a la web de RustDesk que ve el usuario → portun.net (la documentación técnica de Linux se deja).
for path, old, new in (
        ('flutter/lib/common.dart', "launchUrl(Uri.parse('https://rustdesk.com'));", f"launchUrl(Uri.parse('{WEB}'));"),
        ('flutter/lib/desktop/pages/connection_page.dart', 'const url = "https://rustdesk.com/pricing";', f'const url = "{WEB}";'),
        ('flutter/lib/desktop/pages/desktop_home_page.dart', "Uri.parse('https://rustdesk.com/download')", f"Uri.parse('{WEB}')"),
        ('flutter/lib/mobile/pages/connection_page.dart', "final url = 'https://rustdesk.com/download';", f"final url = '{WEB}';"),
        ('flutter/lib/mobile/pages/settings_page.dart', "launchUrlString('https://rustdesk.com/privacy.html')", f"launchUrlString('{PRIVACY}')")):
    once(path, old, new, new)
s_m = rd('flutter/lib/mobile/pages/settings_page.dart')
if "Text('rustdesk.com'," in s_m or "const url = 'https://rustdesk.com/';" in s_m:
    s_m = s_m.replace("Text('rustdesk.com',", "Text('portun.net',").replace("const url = 'https://rustdesk.com/';", f"const url = '{WEB}';")
    wr('flutter/lib/mobile/pages/settings_page.dart', s_m); print('  cambiado: mobile/settings_page.dart (enlaces a la web)')

print('1e. aviso «Instalar» de la ventana principal con los colores de Portun (flutter)')
# Degradado de RustDesk (fucsia a coral) → obsidiana a cobre oscuro; el texto blanco tiene contraste AA (≥ 6:1).
once('flutter/lib/desktop/pages/desktop_home_page.dart',
     """                colors: [
                  Color.fromARGB(255, 226, 66, 188),
                  Color.fromARGB(255, 244, 114, 124),
                ],""",
     """                colors: [
                  Color(0xFF0E1116), // Portun: obsidiana
                  Color(0xFF7A4119), // Portun: cobre oscuro
                ],""",
     'Color(0xFF7A4119), // Portun')

print('1f. reconexión automática tras iniciar sesión en Windows (src/client.rs)')
# Conectado a la pantalla de inicio de sesión (sin usuario), al entrar con la contraseña de Windows el
# servicio reinicia el proceso que comparte la pantalla y la conexión directa se corta (10054).
# RustDesk lo trata como un problema de cortafuegos y muestra «Conectar a través de relay» sin reintentar.
# Si la sesión ya funcionaba y el equipo estaba sin usuario, se reintenta solo (1, 2, 4, 8, 16 s).
once('src/client.rs',
     """        let (is_restarting, direct, received) = {
            let lc = lch.read().unwrap();
            (lc.is_restarting_remote_device(), lc.direct, lc.received)
        };""",
     """        let (is_restarting, direct, received, peer_logged_out) = {
            let lc = lch.read().unwrap();
            let peer_logged_out = lc.peer_info.as_ref().map(|p| p.username.is_empty()).unwrap_or(false);
            (lc.is_restarting_remote_device(), lc.direct, lc.received, peer_logged_out)
        };""",
     'peer_logged_out')
once('src/client.rs',
     """        if direct == Some(true)
            && ((cfg!(windows) && (errno == 10054 || err.contains("10054")))""",
     """        // Portun: tras iniciar sesión en Windows el equipo remoto reinicia su proceso; reintentar solo.
        if direct == Some(true) && received && peer_logged_out {
            log::info!("Portun: el equipo estaba sin usuario; se reintenta la conexión");
            self.msgbox("error", title, &text, "");
            return;
        }
        if direct == Some(true)
            && ((cfg!(windows) && (errno == 10054 || err.contains("10054")))""",
     'Portun: tras iniciar sesión')

# «Escribir texto» del cliente web manda el texto como secuencia Unicode (VK_PACKET). Las ventanas de consola
# (PowerShell, cmd) la ignoran y solo llega el Enter. En Windows cada carácter que existe en la distribución de
# teclado del equipo se teclea con su tecla real (y Mayús/AltGr si hace falta); el resto sigue como Unicode.
once('src/server/input_service.rs',
     """    en.key_sequence(&sequence);
}""",
     """    #[cfg(target_os = "windows")]
    {
        // Portun: teclas reales para que el texto llegue también a las consolas.
        let mut buf = [0u8; 4];
        for c in sequence.chars() {
            let dead = matches!(c, '^' | '`' | '\\u{b4}' | '\\u{a8}' | '~');
            if !c.is_control() && !dead && (c as u32) < 0x10000 && en.key_down(Key::Layout(c)).is_ok() {
                en.key_up(Key::Layout(c));
            } else {
                en.key_sequence(c.encode_utf8(&mut buf));
            }
        }
        return;
    }
    #[allow(unreachable_code)]
    en.key_sequence(&sequence);
}""",
     'Portun: teclas reales')

# Con una sesión RDP abierta el equipo ofrece elegir sesión y el diálogo marcaba «Console» por defecto: el
# servicio reiniciaba el programa en la consola (la conexión se cortaba con 10054), Windows pedía la contraseña y,
# al entrar ahí, desconectaba la sesión RDP del usuario. Si el programa ya corre en una sesión con usuario, se
# comparte esa sesión sin preguntar; si no, el diálogo pone primero la sesión actual.
once('src/ui_session_interface.rs',
     """            if selected == Some(pi.windows_sessions.current_sid) {
                self.send_selected_session_id(pi.windows_sessions.current_sid.to_string());
            } else {
                self.set_multiple_windows_session(pi.windows_sessions.sessions.clone());
            }""",
     """            // Portun: si el programa ya corre en una sesión con usuario (p. ej. una sesión RDP abierta),
            // se comparte esa sesión sin preguntar. Elegir la consola obliga a Windows a pedir la contraseña
            // y, al iniciar sesión ahí, Windows desconecta la sesión RDP de ese usuario.
            let current = pi.windows_sessions.current_sid;
            if selected == Some(current) || (selected.is_none() && !pi.username.is_empty()) {
                self.send_selected_session_id(current.to_string());
            } else {
                let mut sessions = pi.windows_sessions.sessions.clone();
                sessions.sort_by_key(|e| e.sid != current);
                self.set_multiple_windows_session(sessions);
            }""",
     'Portun: si el programa ya corre en una sesión con usuario')

# Si se comparte una sesión RDP y quien hace el RDP minimiza su ventana, el Escritorio remoto deja de dibujar y la
# imagen se congela. Casilla opcional del instalador (desmarcada): pide al Escritorio remoto de este equipo que siga
# dibujando al minimizar. Al desinstalar se quita. (Hacerlo siempre hacía saltar la detección por comportamiento
# de Kaspersky.)
once('src/platform/windows.rs',
     """    let after_install = native_after_install_commands(
        format!("{after_install}\\r\\n{install_remote_printer}"),""",
     """    // Portun: casilla del instalador «RDP minimizado».
    let rdp_keep_drawing = if options.contains("rdpdraw") {
        "reg add \\"HKEY_LOCAL_MACHINE\\\\Software\\\\Microsoft\\\\Terminal Server Client\\" /f /v RemoteDesktop_SuppressWhenMinimized /t REG_DWORD /d 2\\r\\nreg add \\"HKEY_LOCAL_MACHINE\\\\Software\\\\WOW6432Node\\\\Microsoft\\\\Terminal Server Client\\" /f /v RemoteDesktop_SuppressWhenMinimized /t REG_DWORD /d 2"
    } else {
        ""
    };
    let after_install = native_after_install_commands(
        format!("{after_install}\\r\\n{install_remote_printer}\\r\\n{rdp_keep_drawing}"),""",
     'Portun: casilla del instalador')
once('src/platform/windows.rs',
     """    reg delete HKEY_CLASSES_ROOT\\\\{ext} /f
    netsh advfirewall firewall delete rule name=\\"{app_name} Service\\"
""",
     """    reg delete HKEY_CLASSES_ROOT\\\\{ext} /f
    reg delete \\"HKEY_LOCAL_MACHINE\\\\Software\\\\Microsoft\\\\Terminal Server Client\\" /f /v RemoteDesktop_SuppressWhenMinimized
    reg delete \\"HKEY_LOCAL_MACHINE\\\\Software\\\\WOW6432Node\\\\Microsoft\\\\Terminal Server Client\\" /f /v RemoteDesktop_SuppressWhenMinimized
    netsh advfirewall firewall delete rule name=\\"{app_name} Service\\"
""",
     'reg delete \\"HKEY_LOCAL_MACHINE\\\\Software\\\\Microsoft\\\\Terminal Server Client')
IP = 'flutter/lib/desktop/pages/install_page.dart'
once(IP, "  final RxBool printer = false.obs;\n",
     "  final RxBool printer = false.obs;\n  final RxBool rdpdraw = false.obs; // Portun\n", 'rdpdraw = false.obs')
once(IP, "              Option(printer, label: 'Install {$appName} Printer'),\n",
     "              Option(printer, label: 'Install {$appName} Printer'),\n"
     "              Option(rdpdraw,\n"
     "                      label:\n"
     "                          'Escritorio remoto (RDP): seguir mostrando la imagen al minimizarlo')\n"
     "                  .marginOnly(top: 7),\n", 'seguir mostrando la imagen al minimizarlo')
once(IP, "      if (printer.value) args += ' printer';\n",
     "      if (printer.value) args += ' printer';\n      if (rdpdraw.value) args += ' rdpdraw';\n", "args += ' rdpdraw'")

# Fase 2 (paleta, pantalla principal, bandeja con estado, soporte rápido): en portun_fase2.py.
exec((Path(__file__).resolve().parent / 'portun_fase2.py').read_text(encoding='utf-8'))
# Fase 3 (funciones nuevas): en portun_fase3.py.
exec((Path(__file__).resolve().parent / 'portun_fase3.py').read_text(encoding='utf-8'))
# Fase 4 (copiloto de IA, siempre a través de la consola): en portun_fase4.py.
exec((Path(__file__).resolve().parent / 'portun_fase4.py').read_text(encoding='utf-8'))
# Fase 5 (nombres de archivo del programa: portun.exe, libportun.dll): en portun_fase5.py.
exec((Path(__file__).resolve().parent / 'portun_fase5.py').read_text(encoding='utf-8'))
# Fase 6 (instalador MSI): en portun_fase6.py.
exec((Path(__file__).resolve().parent / 'portun_fase6.py').read_text(encoding='utf-8'))
# Fase 7 (Android): en portun_fase7.py.
exec((Path(__file__).resolve().parent / 'portun_fase7.py').read_text(encoding='utf-8'))
# Fase 8 (macOS): en portun_fase8.py.
exec((Path(__file__).resolve().parent / 'portun_fase8.py').read_text(encoding='utf-8'))
# Fase 9 (iOS): en portun_fase9.py.
exec((Path(__file__).resolve().parent / 'portun_fase9.py').read_text(encoding='utf-8'))

print('2. plantilla de configuración y generador')
template = {
    'app-name': APP_NAME,
    'override-settings': {
        'custom-rendezvous-server': '', 'relay-server': '', 'api-server': '', 'key': '',
        'enable-check-update': 'N', 'allow-auto-update': 'N',   # actualiza la consola de Portun, no el programa solo
        'hide-server-settings': 'Y', 'hide-proxy-settings': 'Y',  # el servidor no se cambia desde el programa
        'hide-powered-by-me': 'Y',  # sin «Con tecnología de RustDesk»: los avisos legales y la atribución están en Acerca de
    },
    # Valores de fábrica de Portun: así arranca recién instalado; el usuario puede cambiarlos en Ajustes.
    'default-settings': {
        'theme': 'dark',                   # tema de la marca (obsidiana y cobre)
        'allow-remove-wallpaper': 'Y',     # sin fondo de escritorio durante la sesión: más fluido
        'enable-lan-discovery': 'N',       # no se anuncia en la red local (la conexión por ID no cambia)
        'allow-auto-disconnect': 'Y',      # corta las sesiones entrantes inactivas...
        'auto-disconnect-timeout': '30',   # ...tras 30 minutos
    },
}
wr('res/portun-client.json', json.dumps(template, indent=2, ensure_ascii=False) + '\n')
wr('res/portun_config.py', '''"""Rellena res/portun-client.json con el servidor de Portun (secretos del repositorio). Lo usa la compilación."""
import base64, json, os, re, sys
path = sys.argv[1]
env = {k: os.environ.get(k, '').strip() for k in ('PORTUN_ID_SERVER', 'PORTUN_RELAY_SERVER', 'PORTUN_API_SERVER', 'PORTUN_KEY')}
missing = [k for k, v in env.items() if not v]
if missing: sys.exit('Faltan secretos del repositorio: ' + ', '.join(missing))
host = re.compile(r'^[A-Za-z0-9.-]+(:\\d{1,5})?$')
for k in ('PORTUN_ID_SERVER', 'PORTUN_RELAY_SERVER'):
    if not host.match(env[k]): sys.exit(f'{k} no parece un nombre o IP de servidor')
if not re.match(r'^https?://[A-Za-z0-9.-]+(:\\d{1,5})?/?$', env['PORTUN_API_SERVER']): sys.exit('PORTUN_API_SERVER debe ser http(s)://servidor[:puerto]')
try: ok = len(base64.b64decode(env['PORTUN_KEY'], validate=True)) == 32
except Exception: ok = False
if not ok: sys.exit('PORTUN_KEY no es la clave pública de hbbs (base64 de 32 bytes)')
cfg = json.load(open(path, encoding='utf-8'))
o = cfg['override-settings']
o['custom-rendezvous-server'], o['relay-server'] = env['PORTUN_ID_SERVER'], env['PORTUN_RELAY_SERVER']
o['api-server'], o['key'] = env['PORTUN_API_SERVER'].rstrip('/'), env['PORTUN_KEY']
json.dump(cfg, open(path, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
print('configuración de Portun escrita (servidor', env['PORTUN_ID_SERVER'] + ')')
''')
print('  escrito: res/portun-client.json, res/portun_config.py')

print('3. iconos (marca/portun/assets, generados desde portun-isotipo.svg con marca/portun/rasterizar.py)')
if not (ASSETS / 'icon.ico').exists(): sys.exit(f'ERROR: faltan los iconos en {ASSETS}: ejecutar marca/portun/rasterizar.py')
for src, dsts in (('icon.ico', ('res/icon.ico', 'flutter/windows/runner/resources/app_icon.ico')),
                  ('tray.ico', ('res/tray-icon.ico',)), ('tray-conectado.ico', ('res/tray-conectado.ico',)),
                  ('portun-1024.png', ('res/icon.png', 'res/mac-icon.png')),
                  ('portun-32.png', ('res/32x32.png',)), ('portun-64.png', ('res/64x64.png',)),
                  ('portun-128.png', ('res/128x128.png',)), ('portun-256.png', ('res/128x128@2x.png',))):
    for d in dsts: shutil.copyfile(ASSETS / src, root / d)
wr('flutter/assets/icon.svg', MASTER_SVG.read_text(encoding='utf-8'))
print('  copiados: .ico, .png e icon.svg')

print('4. metadatos de Windows')
copy = f'Copyright (c) {COMPANY}. Originally forked from RustDesk (c) Purslane Tech Pte. Ltd. AGPL-3.0'
s = rd('flutter/windows/runner/Runner.rc')
for k, v in (('CompanyName', COMPANY), ('FileDescription', f'{PRODUCT} (escritorio remoto)'), ('ProductName', PRODUCT), ('LegalCopyright', copy)):
    s, n = re.subn(rf'VALUE "{k}", ".*?" "\\0"', f'VALUE "{k}", "{v}" "\\\\0"', s)
    if n != 1: sys.exit(f'ERROR: Runner.rc: no encuentro {k}')
wr('flutter/windows/runner/Runner.rc', s)
s = rd('Cargo.toml')
for k, v in (('LegalCopyright', copy), ('ProductName', PRODUCT), ('FileDescription', f'{PRODUCT} (escritorio remoto)')):
    s, n = re.subn(rf'^{k} = ".*"$', f'{k} = "{v}"', s, flags=re.M)
    if n != 1: sys.exit(f'ERROR: Cargo.toml: no encuentro {k}')
if 'CompanyName = ' not in s: s = s.replace(f'\nProductName = "{PRODUCT}"\n', f'\nCompanyName = "{COMPANY}"\nProductName = "{PRODUCT}"\n', 1)   # «Empresa» en las propiedades del archivo
wr('Cargo.toml', s)
print('  cambiados: Runner.rc, Cargo.toml')

print('5. flujo de compilación')
src = rd('.github/workflows/flutter-build.yml')
head, jobs = src.split('\njobs:\n', 1)
head = head.replace('name: Build the flutter version of the RustDesk', f'name: {PRODUCT} - Windows x64', 1)
if '  workflow_call:' not in head: sys.exit('ERROR: flutter-build.yml ya no es workflow_call')
head = head.replace('  workflow_call:', '  workflow_dispatch:', 1)
head = re.sub(r'(upload-tag:\n\s+type: string\n\s+default: )"nightly"', r'\1"portun"', head)
blocks = re.split(r'\n(?=  [A-Za-z0-9_-]+:\n)', jobs)
named = {re.match(r'\s*([A-Za-z0-9_-]+):', b).group(1): b for b in blocks if re.match(r'\s*[A-Za-z0-9_-]+:', b)}
keep = ['validate-update-metadata-keys', 'generate-bridge', 'build-RustDeskTempTopMostWindow', 'build-for-windows-flutter', 'build-rustdesk-android', 'build-for-macOS', 'build-rustdesk-ios']
for k in keep:
    if k not in named: sys.exit(f'ERROR: no encuentro el trabajo {k}')
def drop_arm(b):   # quita las entradas ARM de la matriz (bloques «- { ... }»)
    return re.sub(r'\n {10}- \{[^{}]*?(?:ARM64|aarch64)[^{}]*?\}', '', b, flags=re.S)
def steps(b):
    parts = re.split(r'\n(?=      - name: )', b); return parts[0], parts[1:]
def step_name(p): return re.match(r'\s*- name: (.*)', p).group(1).strip()
pre, st = steps(drop_arm(named['build-for-windows-flutter']))
DROP = {'Build msi', 'Build pre-built MSI template', 'Upload unsigned msi template', 'Upload signed Windows Flutter MSI', 'Publish Release',
        'Upload signed Windows Flutter EXE', 'Verify Windows Flutter version'}
out = []
for p in st:
    n = step_name(p)
    if n in DROP: continue
    if n == 'Install flutter':
        # La imagen windows-2022 de GitHub dejó de traer unzip (diciembre 2026): sin él,
        # subosito/flutter-action no descomprime Flutter y «flutter» no existe después.
        out.append('''      - name: Portun - asegurar unzip
        shell: bash
        run: |
          command -v unzip || choco install unzip -y --no-progress
          unzip -v > /dev/null && echo "unzip disponible"
''')
    if n == 'Sign rustdesk self-extracted file':
        out.append('''      - name: Portun - instalador MSI
        if: env.UPLOAD_ARTIFACT == 'true'
        run: |
          # Instalador MSI (res/msi, WiX 4): servicio, accesos directos y firewall con Windows Installer, sin scripts temporales.
          pushd ./res/msi
          python preprocess.py -d ../../portun --app-name Portun
          nuget restore msi.sln
          msbuild msi.sln -p:Configuration=Release -p:Platform=x64 /p:TargetVersion=Windows10
          $msi = Get-ChildItem ./Package/bin/*/Release/*/Package.msi | Select-Object -First 1
          if (-not $msi) { throw 'No se generó el instalador MSI' }
          popd
          mv $msi.FullName ./SignOutput/portun-${{ env.VERSION }}-${{ matrix.job.arch }}.msi
''')
    if n == 'Build rustdesk':
        out.append('''      - name: Portun - configuración interna (servidor desde los secretos)
        shell: bash
        env:
          PORTUN_ID_SERVER: ${{ secrets.PORTUN_ID_SERVER }}
          PORTUN_RELAY_SERVER: ${{ secrets.PORTUN_RELAY_SERVER }}
          PORTUN_API_SERVER: ${{ secrets.PORTUN_API_SERVER }}
          PORTUN_KEY: ${{ secrets.PORTUN_KEY }}
        run: python3 res/portun_config.py res/portun-client.json
''')
    out.append(p)
if not any(step_name(p) == 'Build rustdesk' for p in st): sys.exit('ERROR: no encuentro el paso «Build rustdesk»')
out.append(f'''      - name: Portun - soporte rápido y huella
        shell: bash
        run: |
          # Soporte rápido: el mismo programa; «-qs-» en el nombre hace que se ejecute sin instalar y solo reciba conexiones.
          cp ./SignOutput/portun-${{{{ env.VERSION }}}}-${{{{ matrix.job.arch }}}}.exe ./SignOutput/portun-qs-${{{{ env.VERSION }}}}.exe
          cd SignOutput && sha256sum portun-*.exe portun-*.msi | tee SHA256SUMS.txt

      - name: Portun - subir instalador
        uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a # v7.0.1
        with:
          name: portun-windows-${{{{ matrix.job.arch }}}}
          path: |
            ./SignOutput/portun-*.exe
            ./SignOutput/portun-*.msi
            ./SignOutput/SHA256SUMS.txt
          if-no-files-found: error
''')
named['build-for-windows-flutter'] = pre + '\n' + '\n'.join(x.rstrip('\n') + '\n' for x in out)
named['build-RustDeskTempTopMostWindow'] = drop_arm(named['build-RustDeskTempTopMostWindow'])
# Android: arm64 y armv7 (los teléfonos y tabletas); la librería es libportun.so; sube el APK como artefacto.
def android_job(b):
    b = re.sub(r'\n {10}- \{\n\s+arch: x86_64,.*?\}', '', b, flags=re.S)
    if 'arch: x86_64' in b or 'arch: aarch64' not in b or 'arch: armv7' not in b: sys.exit('ERROR: matriz de Android inesperada')
    pre, st = steps(b)
    DROP_A = {'Upload Rustdesk library to Artifacts', 'Upload Artifacts', 'Publish signed apk package', 'Publish unsigned apk package'}
    out = []
    for p in st:
        n = step_name(p)
        if n in DROP_A: continue
        if n == 'Build rustdesk lib':
            out.append('''      - name: Portun - configuración interna (servidor desde los secretos)
        shell: bash
        env:
          PORTUN_ID_SERVER: ${{ secrets.PORTUN_ID_SERVER }}
          PORTUN_RELAY_SERVER: ${{ secrets.PORTUN_RELAY_SERVER }}
          PORTUN_API_SERVER: ${{ secrets.PORTUN_API_SERVER }}
          PORTUN_KEY: ${{ secrets.PORTUN_KEY }}
        run: python3 res/portun_config.py res/portun-client.json
''')
        out.append(p)
    for n in DROP_A | {'Build rustdesk lib', 'Build rustdesk'}:
        if n not in [step_name(p) for p in st]: sys.exit(f'ERROR: Android: no encuentro el paso «{n}»')
    out.append('''      - name: Portun - subir APK
        if: env.UPLOAD_ARTIFACT == 'true'
        shell: bash
        run: |
          f="${{ steps.firmar-apk.outputs.signedReleaseFile }}"
          [ -n "$f" ] || f="signed-apk/portun-${{ env.VERSION }}-${{ matrix.job.arch }}.apk"
          mkdir -p apk-out && cp "$f" "apk-out/portun-${{ env.VERSION }}-${{ matrix.job.arch }}.apk"

      - name: Portun - subir APK (artefacto)
        if: env.UPLOAD_ARTIFACT == 'true'
        uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a # v7.0.1
        with:
          name: portun-android-${{ matrix.job.arch }}
          path: apk-out/portun-*.apk
          if-no-files-found: error
''')
    # Maven Central limita las descargas desde GitHub (429): caché de Gradle entre compilaciones y un APK a la vez
    k = [step_name(p) for p in out].index('Build rustdesk')
    out.insert(k, '''      - name: Portun - caché de Gradle
        uses: actions/cache@6f8efc29b200d32929f49075959781ed54ec270c # v3
        with:
          path: |
            ~/.gradle/caches
            ~/.gradle/wrapper
          key: gradle-${{ runner.os }}-${{ hashFiles('flutter/android/**/*.gradle', 'flutter/android/gradle/wrapper/gradle-wrapper.properties') }}
          restore-keys: gradle-${{ runner.os }}-
''')
    b = pre + '\n' + '\n'.join(x.rstrip('\n') + '\n' for x in out)
    for old, new in (('../rustdesk-${{ env.VERSION }}', '../portun-${{ env.VERSION }}'),
                     ('name: build rustdesk android apk', 'name: Portun - Android'),
                     ('name: Build rustdesk lib', 'name: Compilar la librería de Portun'),
                     ('name: Build rustdesk\n', 'name: Compilar Portun para Android\n'),
                     ('id: sign-rustdesk', 'id: firmar-apk')):
        if old not in b: sys.exit(f'ERROR: Android: no encuentro «{old.strip()}»')
        b = b.replace(old, new)
    b = b.replace('      fail-fast: false\n', '      fail-fast: false\n      max-parallel: 1\n', 1)
    return b.replace('build-rustdesk-android:', 'build-android:', 1)
named['build-rustdesk-android'] = android_job(named['build-rustdesk-android'])
# macOS: Portun.app en un .dmg sin firma de Apple (los pasos de firma y notarización vuelven cuando haya cuenta).
def macos_job(b):
    pre, st = steps(b)
    DROP_M = {'Import the codesign cert', 'Check sign and import sign key', 'Import notarize key', 'Install rcodesign tool',
              'Test verified updates', 'Upload unsigned macOS app', 'Codesign app and create signed dmg', 'Rename rustdesk',
              'Upload signed macOS DMG', 'Publish DMG package'}
    names = [step_name(p) for p in st]
    for n in DROP_M | {'create unsigned dmg', 'Build rustdesk'}:
        if n not in names: sys.exit(f'ERROR: macOS: no encuentro el paso «{n}»')
    out = [p for p in st if step_name(p) not in DROP_M]
    out.append('''      - name: Portun - subir DMG
        if: env.UPLOAD_ARTIFACT == 'true'
        uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a # v7.0.1
        with:
          name: portun-macos-${{ matrix.job.arch }}
          path: portun-${{ env.VERSION }}-${{ matrix.job.arch }}.dmg
          if-no-files-found: error
''')
    i = [step_name(p) for p in out].index('Build rustdesk')
    out.insert(i, '''      - name: Portun - configuración interna (servidor desde los secretos)
        shell: bash
        env:
          PORTUN_ID_SERVER: ${{ secrets.PORTUN_ID_SERVER }}
          PORTUN_RELAY_SERVER: ${{ secrets.PORTUN_RELAY_SERVER }}
          PORTUN_API_SERVER: ${{ secrets.PORTUN_API_SERVER }}
          PORTUN_KEY: ${{ secrets.PORTUN_KEY }}
        run: python3 res/portun_config.py res/portun-client.json
''')
    b = pre + '\n' + '\n'.join(x.rstrip('\n') + '\n' for x in out)
    for old, new in (('"RustDesk.app"', '"Portun.app"'), ('Release/RustDesk.app', 'Release/Portun.app'),
                     ('rustdesk-${{ env.VERSION }}-${{ matrix.job.arch }}.dmg', 'portun-${{ env.VERSION }}-${{ matrix.job.arch }}.dmg'),
                     ('name: create unsigned dmg', 'name: Portun - crear el DMG')):
        if old not in b: sys.exit(f'ERROR: macOS: no encuentro «{old}»')
        b = b.replace(old, new)
    return b.replace('build-for-macOS:', 'build-macos:', 1)
named['build-for-macOS'] = macos_job(named['build-for-macOS'])
# iOS: .ipa sin firmar, solo como artefacto de prueba (la firma y TestFlight vuelven cuando haya cuenta de Apple Developer).
def ios_job(b):
    b = '\n'.join(l for l in b.split('\n') if not l.lstrip().startswith('#'))
    pre, st = steps(b)
    names = [step_name(p) for p in st]
    for n in ('Build rustdesk lib', 'Build rustdesk'):
        if n not in names: sys.exit(f'ERROR: iOS: no encuentro el paso «{n}»')
    out = [p for p in st if not step_name(p).startswith('Upload lib')]
    i = [step_name(p) for p in out].index('Build rustdesk lib')
    out.insert(i, '''      - name: Portun - configuración interna (servidor desde los secretos)
        shell: bash
        env:
          PORTUN_ID_SERVER: ${{ secrets.PORTUN_ID_SERVER }}
          PORTUN_RELAY_SERVER: ${{ secrets.PORTUN_RELAY_SERVER }}
          PORTUN_API_SERVER: ${{ secrets.PORTUN_API_SERVER }}
          PORTUN_KEY: ${{ secrets.PORTUN_KEY }}
        run: python3 res/portun_config.py res/portun-client.json
''')
    out.append('''      - name: Portun - subir IPA sin firmar (prueba)
        uses: actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a # v7.0.1
        with:
          name: portun-ios-sin-firmar
          path: flutter/build/ios/archive/Runner.xcarchive/Products/Applications
          if-no-files-found: warn
''')
    b = pre + '\n' + '\n'.join(x.rstrip('\n') + '\n' for x in out)
    for old, new in (('name: build rustdesk ios ipa', 'name: Portun - iOS (sin firmar)'), ('name: Build rustdesk lib', 'name: Compilar la librería de Portun'),
                     ('name: Build rustdesk\n', 'name: Compilar Portun para iOS\n')):
        if old not in b: sys.exit(f'ERROR: iOS: no encuentro «{old.strip()}»')
        b = b.replace(old, new)
    return b.replace('build-rustdesk-ios:', 'build-ios:', 1)
named['build-rustdesk-ios'] = ios_job(named['build-rustdesk-ios'])
# Nombres propios: sin «RustDesk» en el flujo (trabajos, pasos, carpetas, archivos intermedios y comentarios).
def sin_comentarios(h):   # cabecera: sin comentarios de línea ni al final de un valor
    ls = [re.sub(r'(\S)\s+#\s.*$', r'\1', l) for l in h.split('\n') if not l.lstrip().startswith('#')]
    return '\n'.join(ls)
head = sin_comentarios(head)
wf = head + '\njobs:\n' + '\n'.join(named[k].rstrip('\n') + '\n' for k in keep)
# Versión propia de Portun. Debe quedar por encima de las comprobaciones de versión del código
# («la otra parte tiene 1.5.1 o más»): con una versión menor, dos equipos con Portun se apagarían funciones.
PORTUN_VERSION = '2.0.12'
NOMBRES = [
    ('VERSION: "1.5.5"\n', f'VERSION: "{PORTUN_VERSION}"\n'),
    ('      # x64 only: arm64 uses the stock native arm64 Windows engine, and the rustdesk/engine\n'
     '      # windows-x64-release.zip is built for the 3.24-era x64 engine (matches FLUTTER_VERSION).\n',
     '      # Solo x64: motor de Flutter 3.24 (FLUTTER_VERSION) con el arreglo de flutter/flutter#155685, copiado en terceros/.\n'),
    ('./.github/workflows/third-party-RustDeskTempTopMostWindow.yml', './.github/workflows/portun-ventana-privacidad.yml'),
    ('build-RustDeskTempTopMostWindow', 'build-ventana-privacidad'),
    ('name: Download RustDeskTempTopMostWindow artifacts', 'name: Descargar la ventana del modo privacidad'),
    ('name: Patch RustDesk sources for Flutter 3.44 (arm64)', 'name: Ajustes del código para Flutter 3.44 (arm64)'),
    ('name: Build rustdesk', 'name: Compilar Portun'),
    ('# Windows: build RustDesk', '# Windows: compilar Portun'),
    ('name: Sign rustdesk files', 'name: Firmar los archivos'),
    ('name: Sign rustdesk self-extracted file', 'name: Firmar el instalador'),
    ("'RustDeskPrinterDriver|usbmmidd_v2'", "'usbmmidd_v2'"),
    ('rustdesk-portable-packer.exe', 'portun-empaquetador.exe'),
    ('rustdesk-unsigned-windows-', 'portun-sin-firmar-windows-'),
    ('rustdesk-unsigned-packer-template-', 'portun-plantilla-empaquetador-'),
    ('/rustdesk-template-', '/portun-template-'),
    ('./SignOutput/rustdesk-', './SignOutput/portun-'),
    ('path: rustdesk\n', 'path: portun\n'),
    ('./rustdesk', './portun'),   # carpeta de trabajo (también ../../rustdesk/)
]
for old, new in NOMBRES:
    if old not in wf: sys.exit(f'ERROR: portun-windows.yml: no encuentro «{old.strip()[:60]}». Revisar a mano.')
    wf = wf.replace(old, new)
wf = '\n'.join(l for l in wf.split('\n') if not (l.lstrip().startswith('#') and 'rustdesk' in l.lower()))
# Quedan solo los nombres de los secretos de firma de actualizaciones (los leen res/update/*.py).
if 'rustdesk' in re.sub(r'RUSTDESK_UPDATE_ED25519_\w+', '', wf).lower(): sys.exit('ERROR: portun-windows.yml: aún dice «rustdesk»: ' + re.search(r'.*(?i:rustdesk).*', wf).group(0).strip())
wf = '# Generado por portun_patch.py. No editar a mano.\n' + wf
wr('.github/workflows/portun-windows.yml', wf)
# Ventana del modo privacidad (terceros/TempTopMostWindow): flujo propio en lugar del de RustDesk.
tp = rd('.github/workflows/third-party-RustDeskTempTopMostWindow.yml')
tp = tp.replace('name: build RustDeskTempTopMostWindow', 'name: Portun - ventana del modo privacidad').replace('build-RustDeskTempTopMostWindow:', 'build-ventana-privacidad:')
if 'rustdesk' in tp.lower(): sys.exit('ERROR: el flujo de la ventana del modo privacidad aún dice «rustdesk». Revisar a mano.')
wr('.github/workflows/portun-ventana-privacidad.yml', tp)
s = rd('.github/workflows/bridge.yml')
wr('.github/workflows/bridge.yml', s.replace(' # https://github.com/rustdesk/rustdesk/discussions/7503', ''))
# Empaquetador del instalador: el paquete de Cargo se llama portun-empaquetador.
for p in ('libs/portable/Cargo.toml', 'Cargo.lock', 'libs/portable/Cargo.lock'):
    s = rd(p)
    if 'name = "portun-empaquetador"' in s: continue
    if s.count('name = "rustdesk-portable-packer"') != 1: sys.exit(f'ERROR: {p}: no encuentro el paquete rustdesk-portable-packer')
    wr(p, s.replace('name = "rustdesk-portable-packer"', 'name = "portun-empaquetador"'))
s = rd('build.py')
wr('build.py', s.replace("'./target/release/rustdesk-portable-packer.exe'", "'./target/release/portun-empaquetador.exe'"))
# Versión propia (PORTUN_VERSION) en el programa, el empaquetador, sus entradas de Cargo.lock y Flutter.
for p, old, new in (
        ('Cargo.toml', '\nversion = "1.5.5"\n', f'\nversion = "{PORTUN_VERSION}"\n'),
        ('libs/portable/Cargo.toml', '\nversion = "1.5.5"\n', f'\nversion = "{PORTUN_VERSION}"\n'),
        ('Cargo.lock', 'name = "portun"\nversion = "1.5.5"\n', f'name = "portun"\nversion = "{PORTUN_VERSION}"\n'),
        ('Cargo.lock', 'name = "portun-empaquetador"\nversion = "1.5.5"\n', f'name = "portun-empaquetador"\nversion = "{PORTUN_VERSION}"\n'),
        ('flutter/pubspec.yaml', '\nversion: 1.5.5+73\n', f'\nversion: {PORTUN_VERSION}+86\n')):
    s = (root / p).read_bytes().decode('utf-8')   # sin traducir los finales de línea (pubspec.yaml usa CRLF)
    crlf = '\r\n' in s
    t = s.replace('\r\n', '\n')
    if new in t: continue
    if t.count(old) != 1: sys.exit(f'ERROR: {p}: no encuentro la versión 1.5.5. Revisar a mano.')
    t = t.replace(old, new)
    (root / p).write_bytes((t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))
# Cargo.lock en el orden de Cargo (por nombre de paquete): si no, «cargo --locked» lo rechaza tras los cambios de nombre.
def ordenar_lock(s):
    cab, resto = s.split('\n[[package]]\n', 1)
    bloques = resto.split('\n\n[[package]]\n')
    cola = ''
    m = re.search(r'\n\n\[(?!\[package\]\])', bloques[-1])
    if m: cola, bloques[-1] = bloques[-1][m.start():], bloques[-1][:m.start()]
    bloques[-1] = bloques[-1].rstrip('\n')
    bloques.sort(key=lambda x: re.match(r'name = "([^"]+)"', x).group(1))
    return cab + '\n[[package]]\n' + '\n\n[[package]]\n'.join(bloques) + '\n' + cola
for p in ('Cargo.lock', 'libs/portable/Cargo.lock'):
    wr(p, ordenar_lock(rd(p).replace('\r\n', '\n')))
RELEASE_WF = '''name: Portun - publicar versión

# Publica como Release el instalador de una compilación terminada de «Portun - Windows x64».
# La consola de Portun descarga de aquí la última versión y comprueba su huella SHA-256.
on:
  workflow_dispatch:
    inputs:
      run_id:
        description: "ID de la ejecución de «Portun - Windows x64» (el número de su URL)"
        required: true
        type: string

permissions:
  contents: write
  actions: read

jobs:
  publish:
    runs-on: ubuntu-latest
    env:
      GH_TOKEN: ${{ github.token }}
      RUN_ID: ${{ inputs.run_id }}
    steps:
      - name: Comprobar la compilación
        id: run
        run: |
          set -euo pipefail
          [[ "$RUN_ID" =~ ^[0-9]+$ ]] || { echo "run_id no es un número"; exit 1; }
          gh run view "$RUN_ID" -R "$GITHUB_REPOSITORY" --json workflowName,conclusion,headSha,headBranch > run.json
          cat run.json
          [ "$(jq -r .workflowName run.json)" = "Portun - Windows x64" ] || { echo "No es una compilación de Portun"; exit 1; }
          [ "$(jq -r .conclusion run.json)" = "success" ] || { echo "La compilación no terminó bien"; exit 1; }
          echo "sha=$(jq -r .headSha run.json)" >> "$GITHUB_OUTPUT"
          echo "branch=$(jq -r .headBranch run.json)" >> "$GITHUB_OUTPUT"

      - name: Descargar el instalador y comprobar su huella
        id: files
        run: |
          set -euo pipefail
          gh run download "$RUN_ID" -R "$GITHUB_REPOSITORY" -n portun-windows-x86_64 -D out
          cd out && sha256sum -c SHA256SUMS.txt
          # Android: los APK (si la compilación los trae) y sus huellas
          for a in aarch64 armv7; do
            if gh run download "$RUN_ID" -R "$GITHUB_REPOSITORY" -n "portun-android-$a" -D "../apk-$a"; then
              mv ../apk-$a/portun-*.apk . && sha256sum portun-*-$a.apk >> SHA256SUMS.txt
            fi
          done
          # macOS: los DMG (si la compilación los trae) y sus huellas
          for a in aarch64 x86_64; do
            if gh run download "$RUN_ID" -R "$GITHUB_REPOSITORY" -n "portun-macos-$a" -D "../dmg-$a"; then
              mv ../dmg-$a/portun-*.dmg . && sha256sum portun-*-$a.dmg >> SHA256SUMS.txt
            fi
          done
          exe=$(ls portun-*-x86_64.exe)
          ver=${exe#portun-}; ver=${ver%-x86_64.exe}
          [[ "$ver" =~ ^[0-9]+[.][0-9]+[.][0-9]+$ ]] || { echo "Nombre inesperado: $exe"; exit 1; }
          echo "ver=$ver" >> "$GITHUB_OUTPUT"
          echo "tag=portun-$ver-r$RUN_ID" >> "$GITHUB_OUTPUT"

      - name: Publicar
        run: |
          set -euo pipefail
          notes="Portun ${{ steps.files.outputs.ver }} para Windows x64, compilado en la ejecución $GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$RUN_ID desde la rama ${{ steps.run.outputs.branch }} (commit ${{ steps.run.outputs.sha }}).

          Licencia AGPL-3.0: el código fuente de esta versión es el de ese commit; avisos legales en NOTICE. Copyright © Portun"
          shopt -s nullglob
          gh release create "${{ steps.files.outputs.tag }}" out/portun-*.exe out/portun-*.msi out/portun-*.apk out/portun-*.dmg out/SHA256SUMS.txt -R "$GITHUB_REPOSITORY" --target "${{ steps.run.outputs.sha }}" --title "Portun ${{ steps.files.outputs.ver }} (ejecución $RUN_ID)" --notes "$notes" --latest

      # Copia pública en gitlab.com/portun/portun: paquete genérico con los archivos y una versión (Release) con
      # enlaces de nombre fijo, para que la web y la consola apunten siempre a «la última».
      - name: Publicar en GitLab
        env:
          GITLAB_TOKEN: ${{ secrets.GITLAB_TOKEN }}
          VER: ${{ steps.files.outputs.ver }}
          TAG: ${{ steps.files.outputs.tag }}
          SHA: ${{ steps.run.outputs.sha }}
        run: |
          set -euo pipefail
          [ -n "$GITLAB_TOKEN" ] || { echo "Falta el secreto GITLAB_TOKEN (token del proyecto de GitLab con permiso api)"; exit 1; }
          api="https://gitlab.com/api/v4/projects/portun%2Fportun"
          pkg="$api/packages/generic/portun/$VER"
          cd out
          shopt -s nullglob
          for f in portun-*.exe portun-*.msi portun-*.apk portun-*.dmg SHA256SUMS.txt; do
            curl --fail-with-body -sS -H "PRIVATE-TOKEN: $GITLAB_TOKEN" --upload-file "$f" "$pkg/$f" > /dev/null
            echo "subido: $f"
          done
          links=$(for f in portun-*.exe portun-*.msi portun-*.apk portun-*.dmg SHA256SUMS.txt; do
            case "$f" in
              portun-qs-*) fixed=portun-qs-windows.exe ;;
              portun-*-x86_64.exe) fixed=portun-windows-x86_64.exe ;;
              portun-*-x86_64.msi) fixed=portun-windows-x86_64.msi ;;
              portun-*-aarch64.apk) fixed=portun-android-arm64.apk ;;
              portun-*-armv7.apk) fixed=portun-android-armv7.apk ;;
              portun-*-aarch64.dmg) fixed=portun-macos-arm64.dmg ;;
              portun-*-x86_64.dmg) fixed=portun-macos-x86_64.dmg ;;
              *) fixed=SHA256SUMS.txt ;;
            esac
            jq -n --arg n "$f" --arg u "$pkg/$f" --arg p "/$fixed" '{name: $n, url: $u, direct_asset_path: $p, link_type: "package"}'
          done | jq -s .)
          desc="Portun $VER para Windows x64. Código fuente de esta versión: commit $SHA. Licencia AGPL-3.0; avisos legales en NOTICE. Huellas SHA-256 en SHA256SUMS.txt."
          body=$(jq -n --arg tag "$TAG" --arg ref "$SHA" --arg name "Portun $VER" --arg desc "$desc" --argjson links "$links" \
            '{tag_name: $tag, ref: $ref, name: $name, description: $desc, assets: {links: $links}}')
          curl --fail-with-body -sS -H "PRIVATE-TOKEN: $GITLAB_TOKEN" -H "Content-Type: application/json" -d "$body" "$api/releases" > release.json
          echo "versión publicada en GitLab: $(jq -r '._links.self' release.json)"
'''
wr('.github/workflows/portun-release.yml', RELEASE_WF)
KEEP_WF = {'portun-windows.yml', 'portun-release.yml', 'portun-ventana-privacidad.yml', 'bridge.yml'}
for f in (root / '.github/workflows').iterdir():
    if f.name not in KEEP_WF: f.unlink(); print(f'  quitado: {f.name}')
print('  escritos: .github/workflows/portun-windows.yml, portun-release.yml, portun-ventana-privacidad.yml')

print('6. README.md y NOTICE (avisos legales)')
import shutil
for d in ('docs',):
    if (root / d).is_dir(): shutil.rmtree(root / d); print(f'  quitado: {d}/')
for f in ('PORTUN.md', 'AGENTS.md', 'GEMINI.md', 'Dockerfile', 'entrypoint.sh'):
    if (root / f).exists(): (root / f).unlink(); print(f'  quitado: {f}')
wr('README.md', f'''# {PRODUCT}

**Tus llaves. Tus servidores. Tu control.**

{PRODUCT} es un programa de escritorio remoto para dar soporte técnico desde servidores propios.

- Web: {WEB}
- Descargas: {SOURCE}/-/releases
- Contacto: contacto@portun.net

## Compilación

Windows x64, con `.github/workflows/portun-windows.yml`. El servidor no está en el código: se pone al
compilar con los secretos `PORTUN_ID_SERVER`, `PORTUN_RELAY_SERVER`, `PORTUN_API_SERVER` y `PORTUN_KEY`.

## Licencia

GNU Affero General Public License, versión 3 (AGPL-3.0). Ver `LICENCE` y `NOTICE`.
''')
wr('NOTICE', f'''{PRODUCT}
Copyright © {COMPANY}, por sus cambios.

{PRODUCT} es una versión modificada de RustDesk 1.5.5 (https://github.com/rustdesk/rustdesk),
Copyright © Purslane Tech Pte. Ltd. y colaboradores. Los cambios los genera portun_patch.py
(en este repositorio) y se conservan los avisos de copyright de cada archivo.
RustDesk es una marca de Purslane Tech Pte. Ltd.; {PRODUCT} no es un producto de RustDesk ni está
respaldado por ellos.

Este programa es software libre: puede redistribuirlo y modificarlo bajo los términos de la
GNU Affero General Public License, versión 3 (AGPL-3.0), publicada por la Free Software Foundation.
Se distribuye sin ninguna garantía, ni siquiera la implícita de comerciabilidad o idoneidad para un
propósito particular. Texto completo en LICENCE y en https://www.gnu.org/licenses/agpl-3.0.html.

Código fuente: {SOURCE} (cada versión publicada indica el commit exacto del que se compiló).

Componentes de terceros incluidos (copias en terceros/, detalle en terceros/LEEME.md):
- Motor de Flutter para Windows (flutter_windows.dll), compilación de RustDesk del motor de Flutter.
  Copyright © The Flutter Authors. Licencia BSD de 3 cláusulas.
- Controlador de pantalla virtual usbmmidd_v2. Copyright © 2014-2021 Amyuni Technologies Inc.
  (https://www.amyuni.com). Se usa según su licencia, en terceros/usbmmidd_v2.zip (License.txt).
- TempTopMostWindow (WindowInjection.dll, modo privacidad). Copyright © 2022 fufesou. Licencia MIT
  (terceros/TempTopMostWindow/LICENSE). Modificado: nombre de la ventana.
''')
# Fase 10 (sincronización con los cambios hechos directo en el repositorio): en portun_fase10.py.
exec((Path(__file__).resolve().parent / 'portun_fase10.py').read_text(encoding='utf-8'))
# Fase 11 (bandeja: conexión con el servidor): en portun_fase11.py.
exec((Path(__file__).resolve().parent / 'portun_fase11.py').read_text(encoding='utf-8'))
# Fase 12 (menú de la bandeja, aviso al terminar la sesión, arranque del servicio): en portun_fase12.py.
exec((Path(__file__).resolve().parent / 'portun_fase12.py').read_text(encoding='utf-8'))
# Fase 13 (inventario: todos los antivirus del Centro de seguridad de Windows): en portun_fase13.py.
exec((Path(__file__).resolve().parent / 'portun_fase13.py').read_text(encoding='utf-8'))
# Fase 14 (2.0.10, mejoras visuales de la ventana de Windows): en portun_fase14.py.
exec((Path(__file__).resolve().parent / 'portun_fase14.py').read_text(encoding='utf-8'))

# Fase 15 (2.0.11, actualización sin ventana rota ni bandeja perdida): en portun_fase15.py.
exec((Path(__file__).resolve().parent / 'portun_fase15.py').read_text(encoding='utf-8'))

# Fase 16 (2.0.12, alerta «Ventana» en la consola): en portun_fase16.py.
exec((Path(__file__).resolve().parent / 'portun_fase16.py').read_text(encoding='utf-8'))

# Fase 17 (2.0.12, sin el trabajo de macOS Intel): en portun_fase17.py.
exec((Path(__file__).resolve().parent / 'portun_fase17.py').read_text(encoding='utf-8'))

# Fase 18 (aviso de publicación en GitHub, siempre): en portun_fase18.py.
exec((Path(__file__).resolve().parent / 'portun_fase18.py').read_text(encoding='utf-8'))
print('listo')
