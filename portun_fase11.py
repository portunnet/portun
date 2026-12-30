# Fase 11: la bandeja de Windows muestra también si el equipo está conectado al servidor de Portun.
#   - Texto al pasar el mouse: «Portun — Conectado al servidor», «Conectando con el servidor…» o «Sin conexión con
#     el servidor», y debajo las sesiones remotas activas. En español salvo que el usuario elija otro idioma.
#   - Icono: punto verde con una sesión abierta (fase 2), punto ámbar sin conexión con el servidor.
#     El ámbar se dibuja sobre el icono normal al arrancar (no hace falta otro archivo de icono).
#   - El estado lo pregunta cada segundo al servicio por la misma conexión IPC que el número de sesiones.
# Se ejecuta al final de portun_patch.py, después de la fase 10.
print('65. bandeja: estado de la conexión con el servidor (src/tray.rs)')
T = 'src/tray.rs'
once(T, """    let icon = tray_icon::Icon::from_rgba(icon_rgba, icon_width, icon_height)
        .context("Failed to open icon")?;
""", """    // Portun: el mismo icono con un punto ámbar (#F59E0B) mientras no hay conexión con el servidor.
    #[cfg(windows)]
    let portun_icon_offline = tray_icon::Icon::from_rgba(
        portun_dot(icon_rgba.clone(), icon_width, icon_height, [0xF5, 0x9E, 0x0B]),
        icon_width,
        icon_height,
    )
    .ok();
    let icon = tray_icon::Icon::from_rgba(icon_rgba, icon_width, icon_height)
        .context("Failed to open icon")?;
""", 'let portun_icon_offline')
once(T, """    let tooltip = |count: usize| {
        if count == 0 {
            format!(
                "{} {}",
                crate::get_app_name(),
                translate("Service is running".to_owned()),
            )
        } else {
            format!(
                "{} - {}\\n{}",
                crate::get_app_name(),
                translate("Ready".to_owned()),
                translate("{".to_string() + &format!("{count}") + "} sessions"),
            )
        }
    };
""", """    // Portun: conexión con el servidor (>0 conectado, 0 conectando, <0 sin conexión) y sesiones remotas abiertas.
    // En español salvo que el usuario haya elegido otro idioma (como portunT en la interfaz).
    let portun_es = {
        let l = hbb_common::config::LocalConfig::get_option("lang");
        l.is_empty() || l.starts_with("es")
    };
    let tooltip = move |count: usize, online: i64| {
        let server = match (online.signum(), portun_es) {
            (1, true) => "Conectado al servidor",
            (1, false) => "Connected to the server",
            (0, true) => "Conectando con el servidor…",
            (0, false) => "Connecting to the server…",
            (_, true) => "Sin conexión con el servidor",
            (_, false) => "No connection to the server",
        };
        let sessions = match (count, portun_es) {
            (0, _) => String::new(),
            (1, true) => "\\n1 sesión remota activa".to_owned(),
            (n, true) => format!("\\n{n} sesiones remotas activas"),
            (1, false) => "\\n1 remote session active".to_owned(),
            (n, false) => format!("\\n{n} remote sessions active"),
        };
        format!("{} — {}{}", crate::get_app_name(), server, sessions)
    };
""", 'let portun_es = {')
once(T, """                .with_tooltip(tooltip(0))""", """                .with_tooltip(tooltip(0, 0))""", '.with_tooltip(tooltip(0, 0))')
once(T, """    #[cfg(windows)]
    let mut last_click = std::time::Instant::now();
""", """    #[cfg(windows)]
    let mut last_click = std::time::Instant::now();
    #[cfg(windows)]
    let (mut portun_count, mut portun_online) = (0usize, 0i64);
""", 'let (mut portun_count, mut portun_online)')
once(T, """            match data {
                Data::ControlledSessionCount(count) => {
                    if let Some(t) = _tray_icon.lock().unwrap().as_mut() {
                        let _ = t.set_tooltip(Some(tooltip(count)));
                        let next = if count > 0 {
                            portun_icon_connected.clone()
                        } else {
                            Some(icon.clone())
                        };
                        if next.is_some() {
                            let _ = t.set_icon(next);
                        }
                    }
                }
                _ => {}
            }
""", """            match data {
                Data::ControlledSessionCount(count) => portun_count = count,
                Data::OnlineStatus(Some((online, _))) => portun_online = online,
                _ => {}
            }
            if let Some(t) = _tray_icon.lock().unwrap().as_mut() {
                let _ = t.set_tooltip(Some(tooltip(portun_count, portun_online)));
                let next = if portun_count > 0 {
                    portun_icon_connected.clone()
                } else if portun_online < 0 {
                    portun_icon_offline.clone()
                } else {
                    Some(icon.clone())
                };
                if next.is_some() {
                    let _ = t.set_icon(next);
                }
            }
""", 'Data::OnlineStatus(Some((online, _))) => portun_online = online,')
once(T, """    let mut last_count = 0;
    loop {""", """    let mut last_count = 0;
    let mut portun_last_online = i64::MIN;
    loop {""", 'let mut portun_last_online')
once(T, """                            Ok(Some(Data::ControlledSessionCount(count))) => {
                                if count != last_count {
                                    last_count = count;
                                    sender.send(Data::ControlledSessionCount(count)).ok();
                                }
                            }
""", """                            Ok(Some(Data::ControlledSessionCount(count))) => {
                                if count != last_count {
                                    last_count = count;
                                    sender.send(Data::ControlledSessionCount(count)).ok();
                                }
                            }

                            Ok(Some(Data::OnlineStatus(Some((online, confirmed))))) => {
                                let online = online.signum();
                                if online != portun_last_online {
                                    portun_last_online = online;
                                    sender.send(Data::OnlineStatus(Some((online, confirmed)))).ok();
                                }
                            }
""", 'Ok(Some(Data::OnlineStatus(Some((online, confirmed))))) => {')
once(T, """                    _ = timer.tick() => {
                        c.send(&Data::ControlledSessionCount(0)).await.ok();
                    }""", """                    _ = timer.tick() => {
                        c.send(&Data::ControlledSessionCount(0)).await.ok();
                        c.send(&Data::OnlineStatus(None)).await.ok();
                    }""", 'c.send(&Data::OnlineStatus(None)).await.ok();')
once(T, """fn load_icon_from_asset() -> Option<image::DynamicImage> {""", """/// Portun: punto de color con borde blanco en la esquina inferior derecha del icono (RGBA sin premultiplicar).
#[cfg(windows)]
fn portun_dot(mut rgba: Vec<u8>, w: u32, h: u32, color: [u8; 3]) -> Vec<u8> {
    let r = w.min(h) as f32 * 0.22;
    let ring = (w.min(h) as f32 / 16.0).max(1.0);
    let (cx, cy) = (w as f32 - r, h as f32 - r);
    for y in 0..h {
        for x in 0..w {
            let d = ((x as f32 + 0.5 - cx).powi(2) + (y as f32 + 0.5 - cy).powi(2)).sqrt();
            if d > r {
                continue;
            }
            let i = ((y * w + x) * 4) as usize;
            if i + 3 >= rgba.len() {
                continue;
            }
            let c = if d > r - ring { [0xFF, 0xFF, 0xFF] } else { color };
            rgba[i..i + 3].copy_from_slice(&c);
            rgba[i + 3] = 0xFF;
        }
    }
    rgba
}

fn load_icon_from_asset() -> Option<image::DynamicImage> {""", 'fn portun_dot(')
