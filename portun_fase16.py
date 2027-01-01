# Fase 16 (2.0.12): el inventario informa a la consola los archivos de la ventana que faltan.
#   Sin data\app.so (o icudtl.dat, flutter_windows.dll) el servicio funciona, pero la ventana se cierra al abrirla;
#   sin una DLL de complemento (file_selector_windows_plugin.dll, por ejemplo) Portun.exe ni carga y el servicio no
#   arranca (error 1053). A distancia no se notaba. La consola abre la alerta «Ventana» mientras falte alguno.
#   Las DLL se sacan de la tabla de importaciones de Portun.exe: la lista de complementos sigue a la compilación.
# Se ejecuta al final de portun_patch.py, después de la fase 15.

P = 'src/portun_monitor.rs'

print('79. inventario: archivos de la ventana que faltan (src/portun_monitor.rs)')
once(P, """    let av = security_antivirus();
    json!({ "software": software, "updates": updates, "av": av })
}
""", r"""    let av = security_antivirus();
    let ui = window_files_missing();
    json!({ "software": software, "updates": updates, "av": av, "ui": ui })
}

/// Portun: archivos sin los que la ventana no abre, que faltan junto al programa instalado (un antivirus los puso en
/// cuarentena o la actualización no pudo copiarlos): los datos de Flutter y las DLL que Portun.exe importa y no
/// están en System32. None si no se pudo saber dónde está instalado.
fn window_files_missing() -> Option<Vec<String>> {
    let exe = std::env::current_exe().ok()?;
    let dir = exe.parent()?.to_path_buf();
    if !dir.join("libportun.dll").exists() {
        return None; // no es la carpeta del programa instalado
    }
    let sys = std::path::PathBuf::from(std::env::var_os("SystemRoot")?).join("System32");
    let mut need: Vec<String> = vec!["data\\app.so".into(), "data\\icudtl.dat".into()];
    match pe_imports(&exe) {
        Some(dlls) => {
            for n in dlls {
                let l = n.to_ascii_lowercase();
                if l.starts_with("api-ms-") || l.starts_with("ext-ms-") || sys.join(&n).exists() {
                    continue;
                }
                need.push(n);
            }
        }
        None => need.push("flutter_windows.dll".into()),
    }
    Some(need.into_iter().filter(|f| !dir.join(f).exists()).take(20).collect())
}

/// Portun: nombres de las DLL de la tabla de importaciones de un ejecutable PE (32 o 64 bits).
fn pe_imports(path: &std::path::Path) -> Option<Vec<String>> {
    let b = std::fs::read(path).ok()?;
    let u16a = |o: usize| -> Option<u16> { Some(u16::from_le_bytes(b.get(o..o + 2)?.try_into().ok()?)) };
    let u32a = |o: usize| -> Option<u32> { Some(u32::from_le_bytes(b.get(o..o + 4)?.try_into().ok()?)) };
    let pe = u32a(0x3c)? as usize;
    if b.get(pe..pe + 4)? != b"PE\0\0" {
        return None;
    }
    let nsec = u16a(pe + 6)? as usize;
    let opt = pe + 24;
    let sec = opt + u16a(pe + 20)? as usize;
    let dd = match u16a(opt)? {
        0x20b => opt + 112,
        0x10b => opt + 96,
        _ => return None,
    };
    let off = |rva: usize| -> Option<usize> {
        (0..nsec).find_map(|i| {
            let s = sec + i * 40;
            let (vs, va, rs, ptr) =
                (u32a(s + 8)? as usize, u32a(s + 12)? as usize, u32a(s + 16)? as usize, u32a(s + 20)? as usize);
            (rva >= va && rva < va + vs.max(rs)).then(|| rva - va + ptr)
        })
    };
    let mut d = off(u32a(dd + 8)? as usize)?;
    let mut out = Vec::new();
    for _ in 0..512 {
        let name = u32a(d + 12)? as usize;
        if name == 0 {
            break;
        }
        let start = off(name)?;
        let mut p = start;
        while *b.get(p)? != 0 && p - start < 260 {
            p += 1;
        }
        out.push(String::from_utf8_lossy(&b[start..p]).into_owned());
        d += 20;
    }
    Some(out)
}
""", 'fn window_files_missing')
