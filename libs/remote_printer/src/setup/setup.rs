use super::{
    driver::{get_installed_driver_version, uninstall_driver},
    port::{check_add_local_port, check_delete_local_port},
    printer::{add_printer, delete_printer},
};
use hbb_common::{allow_err, bail, lazy_static, log, ResultType};
use std::sync::Mutex;
use windows_strings::PCWSTR;

lazy_static::lazy_static!(
    static ref SETUP_MTX: Mutex<()> = Mutex::new(());
);

// Portun: la impresora usa el controlador «Microsoft Print to PDF» de Windows (no se instala ningún controlador)
// y un puerto local que es un archivo de %ProgramData%\<nombre>\printer.
// Debe llamarse en un hilo aparte: las funciones de la cola de impresión pueden tardar.
// Pasos:
// 1. Comprobar que el controlador de Microsoft está disponible.
// 2. Quitar la impresora existente con el mismo nombre (y el controlador y el puerto de versiones anteriores).
// 3. Crear la carpeta de trabajos y el puerto, y añadir la impresora.
pub fn install_update_printer(app_name: &str) -> ResultType<()> {
    let printer_name = crate::get_printer_name(app_name);
    let driver_name = crate::get_driver_name();
    let old_driver_name = crate::get_old_driver_name();
    let port = crate::get_port_name(app_name);
    let old_port = crate::get_old_port_name(app_name);
    let rd_printer_name = PCWSTR::from_raw(printer_name.as_ptr());
    let pdf_driver = PCWSTR::from_raw(driver_name.as_ptr());
    let old_driver = PCWSTR::from_raw(old_driver_name.as_ptr());
    let rd_printer_port = PCWSTR::from_raw(port.as_ptr());
    let rd_old_port = PCWSTR::from_raw(old_port.as_ptr());

    let _lock = SETUP_MTX.lock().unwrap();

    if get_installed_driver_version(&pdf_driver)?.is_none() {
        bail!("El controlador «Microsoft Print to PDF» no está instalado. Actívelo en «Características de Windows» y vuelva a intentarlo.");
    }

    delete_printer(&rd_printer_name)?;
    if get_installed_driver_version(&old_driver)?.is_some() {
        allow_err!(uninstall_driver(&old_driver));
    }
    allow_err!(check_delete_local_port(&rd_old_port));

    let dir = crate::get_spool_dir(app_name);
    if let Err(e) = std::fs::create_dir_all(&dir) {
        bail!("No se pudo crear la carpeta de impresión {}: {}", dir.display(), e);
    }
    check_add_local_port(&rd_printer_port)?;
    add_printer(&rd_printer_name, &pdf_driver, &rd_printer_port)?;
    log::info!("Portun: impresora remota instalada (puerto {})", crate::get_spool_file(app_name).display());
    Ok(())
}

pub fn uninstall_printer(app_name: &str) {
    let printer_name = crate::get_printer_name(app_name);
    let old_driver_name = crate::get_old_driver_name();
    let port = crate::get_port_name(app_name);
    let old_port = crate::get_old_port_name(app_name);
    let rd_printer_name = PCWSTR::from_raw(printer_name.as_ptr());
    let old_driver = PCWSTR::from_raw(old_driver_name.as_ptr());
    let rd_printer_port = PCWSTR::from_raw(port.as_ptr());
    let rd_old_port = PCWSTR::from_raw(old_port.as_ptr());

    let _lock = SETUP_MTX.lock().unwrap();

    allow_err!(delete_printer(&rd_printer_name));
    // El controlador de Microsoft es de Windows: no se toca. Solo se quita el de versiones anteriores.
    if let Ok(Some(_)) = get_installed_driver_version(&old_driver) {
        allow_err!(uninstall_driver(&old_driver));
    }
    allow_err!(check_delete_local_port(&rd_printer_port));
    allow_err!(check_delete_local_port(&rd_old_port));
    allow_err!(std::fs::remove_dir_all(crate::get_spool_dir(app_name)));
}
