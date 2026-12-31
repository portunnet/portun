# Fase 15 (2.0.11): actualización que no deja la ventana rota ni sin bandeja.
#   - Si tras copiar falta data\app.so (un antivirus que analiza el archivo nuevo o un proceso que aún lo
#     tiene abierto; XCOPY /C sigue sin avisar), espera unos segundos y copia de nuevo.
#   - Al terminar, anota en el registro qué archivos de la ventana faltan, si falta alguno.
#   - Si no encontró la bandeja (las consultas por línea de comando vuelven vacías sin wmic, Windows 11 24H2),
#     la vuelve a abrir en la sesión activa: taskkill ya cerró todas, así que no queda duplicada.
# Se ejecuta al final de portun_patch.py, después de la fase 14.

P = 'src/platform/windows.rs'

print('76. actualización: segundo intento si falta data\\app.so (src/platform/windows.rs)')
once(P, """    let main_exe = copy_raw_cmd(src_exe, exe, path)?;
    Ok(format!(
        "
        {main_exe}
""", """    let main_exe = copy_raw_cmd(src_exe, exe, path)?;
    // Portun: XCOPY /C sigue aunque un archivo no se pueda copiar (un antivirus analizándolo, un proceso que
    // aún lo tiene abierto). Sin data\\app.so la ventana se cierra al abrirla, así que se reintenta una vez.
    Ok(format!(
        "
        {main_exe}
        if not exist \\"{path}\\\\data\\\\app.so\\" ping -n 6 127.0.0.1 >nul
        if not exist \\"{path}\\\\data\\\\app.so\\" {main_exe}
""", 'XCOPY /C sigue aunque un archivo')

print('77. actualización: registrar archivos de la ventana que falten (src/platform/windows.rs)')
once(P, """    run_cmds(cmds, debug, "update")?;

    std::thread::sleep(std::time::Duration::from_millis(2000));
    log::info!("Update completed.");
""", """    run_cmds(cmds, debug, "update")?;

    std::thread::sleep(std::time::Duration::from_millis(2000));
    // Portun: el servicio funciona sin estos archivos, pero la ventana no abre; que quede en el registro.
    let portun_missing: Vec<&str> = ["data\\\\app.so", "data\\\\icudtl.dat", "flutter_windows.dll"]
        .into_iter()
        .filter(|f| !std::path::Path::new(&path).join(f).exists())
        .collect();
    if !portun_missing.is_empty() {
        log::error!("Update incomplete, missing files: {:?}", portun_missing);
    }
    log::info!("Update completed.");
""", 'Update incomplete, missing files')

print('78. actualización: reabrir la bandeja en la sesión activa si no se encontró (src/platform/windows.rs)')
once(P, """            let is_root = is_root();
            if tray_sessions.is_empty() {
                log::info!("No tray process found.");
            } else {""", """            let is_root = is_root();
            // Portun: sin wmic la búsqueda por línea de comando vuelve vacía aunque la bandeja estuviera abierta,
            // y el usuario se quedaba sin ícono hasta volver a iniciar sesión. taskkill ya cerró todas las
            // instancias, así que abrirla en la sesión activa no la duplica.
            let tray_sessions = if tray_sessions.is_empty() && is_root {
                let s = get_current_session_id(false);
                if s != 0 && s != u32::MAX {
                    log::info!("No tray process found, restoring it in the active session {}", s);
                    vec![s]
                } else {
                    tray_sessions.clone()
                }
            } else {
                tray_sessions.clone()
            };
            if tray_sessions.is_empty() {
                log::info!("No tray process found.");
            } else {""", 'restoring it in the active session')
