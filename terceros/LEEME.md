# Componentes de terceros

Copias de lo que la compilación de Windows antes descargaba de los repositorios de RustDesk. Así la
compilación no depende de esos repositorios y cada archivo queda fijado por su huella SHA-256.
Copiados el 15 de diciembre de 2026.

| Carpeta o archivo | Qué es | Origen | Licencia |
| --- | --- | --- | --- |
| `flutter-engine-windows-x64/` | Motor de Flutter 3.24 para Windows x64 con el arreglo de RustDesk (flutter/flutter#155685) | `windows-x64-release.zip` de la versión `main` de github.com/rustdesk/engine (SHA-256 del zip: `ec8cabf36ee4ff24c8d98de25b00e70781eb03876265aee84d0fe554a110036e`). Copiado sin `flutter_windows.dll.pdb` (símbolos de depuración, 230 MB, no se usan). Huellas de cada archivo en `SHA256SUMS`. | BSD de 3 cláusulas, `LICENSE-flutter-engine` |
| `usbmmidd_v2.zip` | Controlador de pantalla virtual de Amyuni Technologies | versión `usbmmidd_v2` de github.com/rustdesk-org/rdev, sin cambios (SHA-256 `629b51e9944762bae73948171c65d09a79595cf4c771a82ebc003fbba5b24f51`) | la de Amyuni, en `License.txt` dentro del zip |
| `TempTopMostWindow/` | Código de `WindowInjection.dll`, la ventana que tapa la pantalla en el modo privacidad | github.com/rustdesk-org/RustDeskTempTopMostWindow, commit `ecd8d6a139eee76845ea66423fb739af450fda90`, sin su README ni sus flujos de GitHub | MIT, `TempTopMostWindow/LICENSE` |

Cambio propio: en `TempTopMostWindow` la ventana se llama `PortunPrivacyWindow` (clase
`PortunPrivacyWindowClass`), igual que en `src/privacy_mode/win_topmost_window.rs`.

Fuera de esta carpeta: `libs/hbb_common/` es la librería base de RustDesk (github.com/rustdesk/hbb_common,
commit `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`), antes un submódulo de git que cada compilación descargaba.
Copiada sin cambios el 16 de diciembre de 2026; forma parte de RustDesk y comparte su licencia, AGPL-3.0.

`.gitattributes` evita que git cambie los fines de línea, para que las huellas sigan coincidiendo.
