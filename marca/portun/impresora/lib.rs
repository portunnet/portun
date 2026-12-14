// Portun: impresora remota sin controlador propio. «<nombre> Printer» usa el controlador «Microsoft Print to PDF»
// que trae Windows y un puerto local que es un archivo: cada trabajo queda como PDF en ese archivo, el servicio
// de Portun lo recoge, lo borra y lo envía al técnico, que lo imprime en su equipo.
#[cfg(target_os = "windows")]
mod setup;
#[cfg(target_os = "windows")]
pub use setup::{
    is_rd_printer_installed,
    setup::{install_update_printer, uninstall_printer},
};

/// Controlador de impresora de Microsoft incluido en Windows 10 y 11 (característica «Microsoft Print to PDF»).
#[cfg(target_os = "windows")]
const PDF_DRIVER_NAME: &str = "Microsoft Print To PDF";
/// Controlador de versiones anteriores, que se quita al actualizar si sigue instalado.
#[cfg(target_os = "windows")]
const OLD_DRIVER_NAME: &str = "RustDesk v4 Printer Driver";

#[cfg(target_os = "windows")]
fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(Some(0)).collect()
}

#[cfg(target_os = "windows")]
fn get_printer_name(app_name: &str) -> Vec<u16> {
    wide(&format!("{} Printer", app_name))
}

#[cfg(target_os = "windows")]
fn get_driver_name() -> Vec<u16> {
    wide(PDF_DRIVER_NAME)
}

#[cfg(target_os = "windows")]
fn get_old_driver_name() -> Vec<u16> {
    wide(OLD_DRIVER_NAME)
}

/// Carpeta de los trabajos: %ProgramData%\<nombre>\printer
#[cfg(target_os = "windows")]
pub fn get_spool_dir(app_name: &str) -> std::path::PathBuf {
    let base = std::env::var("ProgramData").unwrap_or_else(|_| "C:\\ProgramData".to_owned());
    std::path::Path::new(&base).join(app_name).join("printer")
}

/// Archivo donde Windows deja cada trabajo (es el «puerto» de la impresora).
#[cfg(target_os = "windows")]
pub fn get_spool_file(app_name: &str) -> std::path::PathBuf {
    get_spool_dir(app_name).join(format!("{}-print.pdf", app_name.to_lowercase()))
}

#[cfg(target_os = "windows")]
fn get_port_name(app_name: &str) -> Vec<u16> {
    wide(&get_spool_file(app_name).to_string_lossy())
}

/// Puerto de versiones anteriores («<nombre> Printer»), que se quita al actualizar.
#[cfg(target_os = "windows")]
fn get_old_port_name(app_name: &str) -> Vec<u16> {
    wide(&format!("{} Printer", app_name))
}
