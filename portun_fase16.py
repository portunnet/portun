# Fase 16 (2.0.12): el inventario informa a la consola los archivos de la ventana que faltan.
#   Sin data\app.so (o icudtl.dat, flutter_windows.dll) el servicio funciona, pero la ventana se cierra al abrirla;
#   a distancia no se notaba. La consola abre la alerta «Ventana» mientras falte alguno.
# Se ejecuta al final de portun_patch.py, después de la fase 15.

P = 'src/portun_monitor.rs'

print('79. inventario: archivos de la ventana que faltan (src/portun_monitor.rs)')
once(P, """    let av = security_antivirus();
    json!({ "software": software, "updates": updates, "av": av })
}
""", """    let av = security_antivirus();
    let ui = window_files_missing();
    json!({ "software": software, "updates": updates, "av": av, "ui": ui })
}

/// Portun: archivos sin los que la ventana no abre, que faltan junto al programa instalado (un antivirus los puso en
/// cuarentena o la actualización no pudo copiarlos). None si no se pudo saber dónde está instalado.
fn window_files_missing() -> Option<Vec<String>> {
    let dir = std::env::current_exe().ok()?.parent()?.to_path_buf();
    if !dir.join("libportun.dll").exists() {
        return None; // no es la carpeta del programa instalado
    }
    Some(
        ["data\\\\app.so", "data\\\\icudtl.dat", "flutter_windows.dll"]
            .into_iter()
            .filter(|f| !dir.join(f).exists())
            .map(String::from)
            .collect(),
    )
}
""", 'fn window_files_missing')
