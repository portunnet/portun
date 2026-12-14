// Portun: imprime en el equipo del técnico un trabajo que llega del equipo remoto en PDF
// (la impresora «Portun Printer» de allí usa el controlador «Microsoft Print to PDF» de Windows).
// Cada página se dibuja con el lector de PDF de Windows (Windows.Data.Pdf) y se envía a la impresora
// elegida con GDI, ajustada al área imprimible y centrada. No hace falta ningún controlador propio.

use hbb_common::{bail, log, ResultType};
use windows::{
    core::{HSTRING, PCWSTR},
    Data::Pdf::{PdfDocument, PdfPageRenderOptions},
    Graphics::Imaging::BitmapEncoder,
    Storage::Streams::{DataReader, DataWriter, InMemoryRandomAccessStream},
    Win32::{
        Graphics::Gdi::{
            CreateDCW, DeleteDC, GetDeviceCaps, SetStretchBltMode, StretchDIBits, BITMAPINFO,
            DIB_RGB_COLORS, HALFTONE, HDC, HORZRES, LOGPIXELSX, LOGPIXELSY, SRCCOPY, VERTRES,
        },
        Storage::Xps::{AbortDoc, EndDoc, EndPage, StartDocW, StartPage, DOCINFOW},
        System::Com::{CoInitializeEx, CoUninitialize, COINIT_MULTITHREADED},
    },
};

/// Resolución máxima a la que se dibuja cada página (suficiente para texto nítido sin gastar mucha memoria).
const MAX_RENDER_DPI: f64 = 300.0;
/// Límite de páginas por trabajo, para no bloquear la impresora con un archivo anómalo.
const MAX_PAGES: u32 = 500;

pub fn print_pdf(printer_name: &str, data: &[u8]) -> ResultType<()> {
    unsafe {
        // Se llama desde un hilo propio: COM en modo multihilo para las llamadas a Windows.Data.Pdf.
        let com = CoInitializeEx(None, COINIT_MULTITHREADED);
        let res = print_pdf_inner(printer_name, data);
        if com.is_ok() {
            CoUninitialize();
        }
        res
    }
}

fn load_document(data: &[u8]) -> ResultType<PdfDocument> {
    let stream = InMemoryRandomAccessStream::new()?;
    let writer = DataWriter::CreateDataWriter(&stream.GetOutputStreamAt(0)?)?;
    writer.WriteBytes(data)?;
    writer.StoreAsync()?.get()?;
    writer.FlushAsync()?.get()?;
    writer.DetachStream()?;
    Ok(PdfDocument::LoadFromStreamAsync(&stream)?.get()?)
}

/// Dibuja una página como BMP (cabecera BITMAPINFO + píxeles) del tamaño pedido.
fn render_page(doc: &PdfDocument, index: u32, dpi: f64) -> ResultType<(Vec<u8>, i32, i32)> {
    let page = doc.GetPage(index)?;
    let size = page.Size()?; // en unidades de 1/96 de pulgada
    let w = ((size.Width as f64) / 96.0 * dpi).round().max(1.0) as u32;
    let h = ((size.Height as f64) / 96.0 * dpi).round().max(1.0) as u32;
    let options = PdfPageRenderOptions::new()?;
    options.SetDestinationWidth(w)?;
    options.SetDestinationHeight(h)?;
    options.SetBitmapEncoderId(BitmapEncoder::BmpEncoderId()?)?;
    let out = InMemoryRandomAccessStream::new()?;
    page.RenderWithOptionsToStreamAsync(&out, &options)?.get()?;
    let len = out.Size()? as u32;
    let reader = DataReader::CreateDataReader(&out.GetInputStreamAt(0)?)?;
    reader.LoadAsync(len)?.get()?;
    let mut bmp = vec![0u8; len as usize];
    reader.ReadBytes(&mut bmp)?;
    if bmp.len() < 54 || &bmp[0..2] != b"BM" {
        bail!("la página {} no se pudo dibujar", index + 1);
    }
    Ok((bmp, w as i32, h as i32))
}

/// Gira 90° una página de 32 bits (cabecera de 40 bytes y píxeles sin relleno) y la devuelve de arriba abajo.
fn rotate_bmp_90(bmp: &[u8], offset: usize, bw: i32, bh_signed: i32) -> Option<Vec<u8>> {
    let bpp = u16::from_le_bytes([bmp[28], bmp[29]]);
    let (w, h) = (bw as usize, bh_signed.unsigned_abs() as usize);
    if bpp != 32 || bmp.len() < offset + w * h * 4 {
        return None;
    }
    let bottom_up = bh_signed > 0;
    let src = &bmp[offset..];
    let (nw, nh) = (h, w);
    let mut out = Vec::with_capacity(54 + nw * nh * 4);
    out.extend_from_slice(&bmp[..54]);
    out[10..14].copy_from_slice(&54u32.to_le_bytes());
    out[14..18].copy_from_slice(&40u32.to_le_bytes());
    out[18..22].copy_from_slice(&(nw as i32).to_le_bytes());
    out[22..26].copy_from_slice(&(-(nh as i32)).to_le_bytes());
    out[30..34].copy_from_slice(&0u32.to_le_bytes());
    out[34..38].copy_from_slice(&((nw * nh * 4) as u32).to_le_bytes());
    out.resize(54 + nw * nh * 4, 0);
    let dst = &mut out[54..];
    for ny in 0..nh {
        for nx in 0..nw {
            // giro a la izquierda: el borde superior de la página queda a la izquierda de la hoja
            let (x, y) = (w - 1 - ny, nx);
            let row = if bottom_up { h - 1 - y } else { y };
            let s = (row * w + x) * 4;
            let d = (ny * nw + nx) * 4;
            dst[d..d + 4].copy_from_slice(&src[s..s + 4]);
        }
    }
    Some(out)
}

unsafe fn print_page(hdc: HDC, bmp: &[u8]) -> ResultType<()> {
    let mut offset = u32::from_le_bytes([bmp[10], bmp[11], bmp[12], bmp[13]]) as usize;
    let mut bw = i32::from_le_bytes([bmp[18], bmp[19], bmp[20], bmp[21]]);
    let bh_signed = i32::from_le_bytes([bmp[22], bmp[23], bmp[24], bmp[25]]);
    let mut bh = bh_signed.abs();
    if offset >= bmp.len() || bw <= 0 || bh <= 0 {
        bail!("imagen de página no válida");
    }
    // Área imprimible de la hoja, en píxeles de la impresora.
    let pw = GetDeviceCaps(Some(hdc), HORZRES);
    let ph = GetDeviceCaps(Some(hdc), VERTRES);
    // Página horizontal en hoja vertical (o al revés): se gira para aprovechar la hoja.
    let rotated = if (bw > bh) != (pw > ph) { rotate_bmp_90(bmp, offset, bw, bh_signed) } else { None };
    let bmp: &[u8] = match &rotated {
        Some(r) => {
            offset = 54;
            std::mem::swap(&mut bw, &mut bh);
            r
        }
        None => bmp,
    };
    // La página se ajusta sin deformarse y se centra.
    let scale = f64::min(pw as f64 / bw as f64, ph as f64 / bh as f64);
    let dw = (bw as f64 * scale) as i32;
    let dh = (bh as f64 * scale) as i32;
    let (dx, dy) = ((pw - dw) / 2, (ph - dh) / 2);
    if StartPage(hdc) <= 0 {
        bail!("la impresora no aceptó una página nueva");
    }
    SetStretchBltMode(hdc, HALFTONE);
    let bmi = bmp[14..].as_ptr() as *const BITMAPINFO;
    let bits = bmp[offset..].as_ptr() as *const core::ffi::c_void;
    let lines = StretchDIBits(hdc, dx, dy, dw, dh, 0, 0, bw, bh, Some(bits), bmi, DIB_RGB_COLORS, SRCCOPY);
    if EndPage(hdc) <= 0 || lines == 0 {
        bail!("no se pudo enviar la página a la impresora");
    }
    Ok(())
}

fn print_pdf_inner(printer_name: &str, data: &[u8]) -> ResultType<()> {
    let doc = load_document(data)?;
    let pages = doc.PageCount()?.min(MAX_PAGES);
    if pages == 0 {
        bail!("el documento no tiene páginas");
    }
    let device = HSTRING::from(printer_name);
    unsafe {
        let hdc = CreateDCW(PCWSTR::null(), &device, PCWSTR::null(), None);
        if hdc.is_invalid() {
            bail!("no se pudo abrir la impresora «{}»", printer_name);
        }
        let dpi = (GetDeviceCaps(Some(hdc), LOGPIXELSX).max(GetDeviceCaps(Some(hdc), LOGPIXELSY)) as f64)
            .clamp(96.0, MAX_RENDER_DPI);
        let title = HSTRING::from("Portun - impresión remota");
        let info = DOCINFOW {
            cbSize: std::mem::size_of::<DOCINFOW>() as i32,
            lpszDocName: PCWSTR(title.as_ptr()),
            ..Default::default()
        };
        if StartDocW(hdc, &info) <= 0 {
            let _ = DeleteDC(hdc);
            bail!("la impresora «{}» no aceptó el trabajo", printer_name);
        }
        for i in 0..pages {
            let res = render_page(&doc, i, dpi).and_then(|(bmp, _, _)| print_page(hdc, &bmp));
            if let Err(e) = res {
                AbortDoc(hdc);
                let _ = DeleteDC(hdc);
                bail!("página {} de {}: {}", i + 1, pages, e);
            }
        }
        EndDoc(hdc);
        let _ = DeleteDC(hdc);
    }
    log::info!("Portun: trabajo de impresión remota enviado a «{}» ({} páginas)", printer_name, pages);
    Ok(())
}

/// Instala «<nombre> Printer» desde Ajustes. Crear la impresora y su puerto necesita permisos de administrador:
/// si el programa no los tiene, se ejecuta «--install-remote-printer» con el aviso de Windows (UAC) y se espera.
pub fn install_printer_from_settings(app_name: &str) -> ResultType<()> {
    if crate::platform::is_elevated(None).unwrap_or(false) {
        return remote_printer::install_update_printer(app_name);
    }
    use windows::Win32::{
        Foundation::CloseHandle,
        System::Threading::WaitForSingleObject,
        UI::{
            Shell::{ShellExecuteExW, SEE_MASK_NOCLOSEPROCESS, SHELLEXECUTEINFOW},
            WindowsAndMessaging::SW_HIDE,
        },
    };
    let exe = HSTRING::from(std::env::current_exe()?.as_os_str());
    let verb = HSTRING::from("runas");
    let args = HSTRING::from("--install-remote-printer");
    let mut info = SHELLEXECUTEINFOW {
        cbSize: std::mem::size_of::<SHELLEXECUTEINFOW>() as u32,
        fMask: SEE_MASK_NOCLOSEPROCESS,
        lpVerb: PCWSTR(verb.as_ptr()),
        lpFile: PCWSTR(exe.as_ptr()),
        lpParameters: PCWSTR(args.as_ptr()),
        nShow: SW_HIDE.0,
        ..Default::default()
    };
    unsafe {
        if ShellExecuteExW(&mut info).is_err() {
            bail!("Se necesita permiso de administrador para instalar la impresora");
        }
        if !info.hProcess.is_invalid() {
            WaitForSingleObject(info.hProcess, 120_000);
            let _ = CloseHandle(info.hProcess);
        }
    }
    if remote_printer::is_rd_printer_installed(app_name).unwrap_or(false) {
        Ok(())
    } else {
        bail!("La impresora no se instaló. Revise que «Microsoft Print to PDF» esté activado en «Características de Windows».")
    }
}
