// Portun: recoge los trabajos de la impresora remota. Windows deja cada trabajo como PDF en el archivo que hace de
// puerto de «<nombre> Printer» (ver libs/remote_printer); aquí se lee cuando Windows termina de escribirlo, se borra
// y se envía al técnico conectado que tenga permiso de impresión.
use super::service::{EmptyExtraFieldService, GenericService, Service};
use hbb_common::{bail, log, ResultType};
use std::{
    io::Read,
    os::windows::fs::OpenOptionsExt,
    path::PathBuf,
    sync::Mutex,
    thread,
    time::{Duration, SystemTime},
};

pub const NAME: &'static str = "remote-printer";

/// Tamaño máximo de un trabajo (un PDF más grande se descarta).
const MAX_JOB_BYTES: u64 = 200 * 1024 * 1024;

lazy_static::lazy_static! {
    static ref SPOOL_FILE: Mutex<Option<PathBuf>> = Mutex::new(None);
}

pub fn init(app_name: &str) -> ResultType<()> {
    // Si la impresora se instala después (desde Ajustes), el archivo aparece sin reiniciar nada.
    *SPOOL_FILE.lock().unwrap() = Some(remote_printer::get_spool_file(app_name));
    Ok(())
}

pub fn uninit() {}

pub fn new(name: String) -> GenericService {
    let svc = EmptyExtraFieldService::new(name, false);
    GenericService::run(&svc.clone(), run);
    svc.sp
}

/// Lee el trabajo si Windows ya terminó de escribirlo: mientras lo escribe, el archivo no se puede abrir en exclusiva.
fn take_job(file: &PathBuf, skip: &mut Option<(u64, SystemTime)>) -> Option<Vec<u8>> {
    let meta = std::fs::metadata(file).ok()?;
    let stamp = (meta.len(), meta.modified().ok()?);
    if meta.len() == 0 || skip.as_ref() == Some(&stamp) {
        return None;
    }
    let mut f = std::fs::OpenOptions::new().read(true).share_mode(0).open(file).ok()?;
    if meta.len() > MAX_JOB_BYTES {
        log::warn!("Portun: trabajo de impresión descartado por tamaño ({} bytes)", meta.len());
        drop(f);
        if std::fs::remove_file(file).is_err() {
            *skip = Some(stamp);
        }
        return None;
    }
    let mut data = Vec::with_capacity(meta.len() as usize);
    f.read_to_end(&mut data).ok()?;
    drop(f);
    if !data.starts_with(b"%PDF") {
        log::warn!("Portun: el trabajo de impresión no es un PDF; se descarta");
        data.clear();
    }
    if std::fs::remove_file(file).is_err() {
        // Si no se puede borrar, no se vuelve a enviar mientras no cambie.
        *skip = Some(stamp);
    }
    if data.is_empty() {
        None
    } else {
        Some(data)
    }
}

fn run(sp: EmptyExtraFieldService) -> ResultType<()> {
    let Some(file) = SPOOL_FILE.lock().unwrap().clone() else {
        bail!("Portun: impresora remota sin inicializar");
    };
    let mut skip = None;
    while sp.ok() {
        if let Some(bytes) = take_job(&file, &mut skip) {
            log::info!("Portun: trabajo de impresión recibido, {} bytes", bytes.len());
            crate::server::on_printer_data(bytes);
        }
        thread::sleep(Duration::from_millis(300));
    }
    Ok(())
}
