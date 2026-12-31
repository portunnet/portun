# Fase 13: el inventario informa todos los antivirus del equipo, no solo los que se ven en «Agregar o quitar programas».
#   - Centro de seguridad de Windows (root/SecurityCenter2, AntiVirusProduct): cualquier marca, Microsoft Defender incluido,
#     con si está activo, si tiene las firmas al día y dónde está su programa.
#   - Windows Server no tiene Centro de seguridad: entonces el estado de Microsoft Defender (Get-MpComputerStatus).
#   - La consola marca como «pide exclusión» todo antivirus que no sea Microsoft Defender.
# Se ejecuta al final de portun_patch.py, después de la fase 12.

print('71. inventario: antivirus del Centro de seguridad de Windows (src/portun_monitor.rs)')
P = 'src/portun_monitor.rs'
once(P, """    let software = installed_software();
    let updates = pending_updates();
    json!({ "software": software, "updates": updates })
}
""", """    let software = installed_software();
    let updates = pending_updates();
    let av = security_antivirus();
    json!({ "software": software, "updates": updates, "av": av })
}

/// Portun: antivirus registrados en el Centro de seguridad de Windows (cualquier marca, Defender incluido). En Windows
/// Server no hay Centro de seguridad: entonces el estado de Microsoft Defender. None si no se pudo consultar.
fn security_antivirus() -> Option<Vec<Value>> {
    const SCRIPT: &str = "$ErrorActionPreference='SilentlyContinue';[Console]::OutputEncoding=[Text.Encoding]::UTF8;\\
$l=@(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct|ForEach-Object{[pscustomobject]@{n=[string]$_.displayName;s=[int64]$_.productState;exe=[string]$_.pathToSignedProductExe}});\\
if($l.Count -eq 0){$m=Get-MpComputerStatus;if($m){$l=@([pscustomobject]@{n='Microsoft Defender Antivirus';s=-1;on=[bool]$m.AntivirusEnabled;upd=([int]$m.AntivirusSignatureAge -le 7);exe=''})}};\\
ConvertTo-Json -Compress -InputObject $l";
    let text = portun_powershell(SCRIPT, Duration::from_secs(60))?;
    let list: Vec<Value> = match serde_json::from_str::<Value>(if text.is_empty() { "[]" } else { &text }) {
        Ok(Value::Array(a)) => a,
        Ok(v @ Value::Object(_)) => vec![v],
        _ => return None,
    };
    Some(
        list.iter()
            .filter_map(|a| {
                let n = cut(a.get("n").and_then(|x| x.as_str()).unwrap_or("").trim(), 200);
                if n.is_empty() {
                    return None;
                }
                let exe = cut(a.get("exe").and_then(|x| x.as_str()).unwrap_or(""), 300);
                // productState: 0xAABBCC; BB & 0x10 = activo, CC == 0 = firmas al día
                let (on, upd) = match a.get("s").and_then(|x| x.as_i64()) {
                    Some(s) if s >= 0 => (Some((s >> 8) & 0x10 != 0), Some(s & 0xFF == 0)),
                    _ => (a.get("on").and_then(|x| x.as_bool()), a.get("upd").and_then(|x| x.as_bool())),
                };
                Some(json!({ "n": n, "on": on, "upd": upd, "exe": exe }))
            })
            .take(10)
            .collect(),
    )
}

/// Portun: ejecuta un script de PowerShell sin ventana y devuelve lo que escribió (None si falló o tardó demasiado).
fn portun_powershell(script: &str, timeout: Duration) -> Option<String> {
    use std::{io::Read, os::windows::process::CommandExt, process::{Command, Stdio}};
    let ps = format!("{}\\\\System32\\\\WindowsPowerShell\\\\v1.0\\\\powershell.exe", std::env::var("SystemRoot").unwrap_or_else(|_| "C:\\\\Windows".into()));
    let mut child = Command::new(ps)
        .args(["-NoProfile", "-NonInteractive", "-Command", script])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .creation_flags(0x0800_0000) // sin ventana
        .spawn()
        .map_err(|e| log::warn!("Portun: no se pudo ejecutar PowerShell: {e}"))
        .ok()?;
    let mut stdout = child.stdout.take()?;
    let reader = std::thread::spawn(move || {
        let mut buf = Vec::new();
        stdout.read_to_end(&mut buf).ok();
        buf
    });
    let start = Instant::now();
    loop {
        match child.try_wait() {
            Ok(Some(status)) if status.success() => break,
            Ok(Some(_)) | Err(_) => return None,
            Ok(None) if start.elapsed() > timeout => {
                child.kill().ok();
                log::warn!("Portun: la consulta de PowerShell tardó demasiado");
                return None;
            }
            Ok(None) => std::thread::sleep(Duration::from_millis(300)),
        }
    }
    let buf = reader.join().ok()?;
    Some(String::from_utf8_lossy(&buf).trim().trim_start_matches('\\u{feff}').to_owned())
}
""", 'fn security_antivirus()')
