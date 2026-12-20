# Fase 6 de Portun: instalador MSI (res/msi, WiX 4). Lo ejecuta portun_patch.py (exec), con root, rd, wr y once.
# El MSI instala con las tablas y acciones estándar de Windows Installer: sin scripts .bat en carpetas temporales.

MSI = 'res/msi'

def rtf(texto):
    """Texto plano (párrafos separados por línea en blanco) a RTF con caracteres de Windows-1252 escapados."""
    def esc(s):
        out = []
        for ch in s:
            if ch in '\\{}': out.append('\\' + ch)
            elif ord(ch) < 128: out.append(ch)
            else: out.append("\\'%02x" % ch.encode('cp1252')[0])
        return ''.join(out)
    pars = [p.strip().replace('\n', ' ') for p in texto.strip().split('\n\n')]
    cuerpo = '\n'.join(('\\b ' + esc(p[2:]) + '\\b0\\par\\par' if p.startswith('# ') else esc(p) + '\\par\\par') for p in pars)
    return ('{\\rtf1\\ansi\\ansicpg1252\\deff0{\\fonttbl{\\f0\\fswiss\\fcharset0 Segoe UI;}}\n'
            '\\viewkind4\\uc1\\pard\\sa60\\f0\\fs18\n' + cuerpo + '\n}\n')

print('60. instalador MSI de Portun (res/msi)')

# Textos de las ventanas del instalador en español (WiX trae es-ES para sus diálogos estándar).
wr(f'{MSI}/Package/Language/Package.es-es.wxl', '''<?xml version="1.0" encoding="utf-8"?>
<!-- Textos del instalador de Portun (español). -->
<WixLocalization Culture="es-es" Codepage="1252"
	xmlns="http://wixtoolset.org/schemas/v4/wxl">

	<String Id="SummaryCodepage" Value="1252" />
	<String Id="ProductLanguage" Value="3082" />

	<String Id="DowngradeError" Value="Ya hay instalada una versión más nueva de [ProductName]." />

	<String Id="AR_Comment" Value="Portun: escritorio remoto y soporte técnico." />

	<String Id="F_App" Value="Portun" />
	<String Id="F_App_Desc" Value="Programa principal de Portun." />

	<String Id="SC_Uninstall" Value="Desinstalar Portun" />
	<String Id="SC_Uninstall_Desc" Value="Quita Portun de este equipo." />

	<String Id="F_Client" Value="Cliente" />
	<String Id="F_Client_Desc" Value="La ventana de Portun." />
	<String Id="F_LAVFilters" Value="LAV Filters" />
	<String Id="F_LAVFilters_Desc" Value="No se usa." />

	<String Id="SC_Client" Value="Portun" />
	<String Id="SC_Client_Desc" Value="Abre Portun." />

	<String Id="SC_Client_Tray" Value="Portun Tray" />
	<String Id="SC_Client_Tray_Desc" Value="Icono de Portun junto al reloj." />

	<String Id="F_Server" Value="Servicio" />
	<String Id="F_Server_Desc" Value="Servicio de Portun." />

	<String Id="Service_DisplayName" Value="Portun" />
	<String Id="Service_Description" Value="Permite el acceso remoto con Portun." />

	<String Id="LC_OS" Value="[ProductName] necesita Windows 7 / Windows Server 2008 R2 o posterior." />
	<String Id="LC_ADMIN" Value="Para instalar [ProductName] hacen falta permisos de administrador." />

	<String Id="AnotherAppDialogTitle" Value="Instalación cancelada."/>
	<String Id="AnotherAppDialogDescription" Value="Portun ya está instalado de otra forma. Desinstálelo primero."/>

	<String Id="MyInstallDirDlgDesktopShortcuts" Value="Crear un acceso directo en el escritorio" />
	<String Id="MyInstallDirDlgStartMenuShortcuts" Value="Crear accesos directos en el menú Inicio" />
	<String Id="MyInstallDirDlgPrinter" Value="Instalar la impresora remota «Portun Printer»" />

</WixLocalization>
''')
wr(f'{MSI}/Package/Language/WixExt_es-es.wxl', '''<?xml version="1.0" encoding="utf-8"?>
<!-- Textos de las extensiones de WiX (firewall y permisos) en español. -->
<WixLocalization Culture="es-es"
	xmlns="http://wixtoolset.org/schemas/v4/wxl">
	<String Id="msierrFirewallCannotConnect" Overridable="yes" Value="No se puede conectar con el Firewall de Windows. ([2]   [3]   [4]   [5])" />
	<String Id="WixSchedFirewallExceptionsInstall" Overridable="yes" Value="Configurando el Firewall de Windows" />
	<String Id="WixSchedFirewallExceptionsUninstall" Overridable="yes" Value="Configurando el Firewall de Windows" />
	<String Id="WixRollbackFirewallExceptionsInstall" Overridable="yes" Value="Deshaciendo la configuración del Firewall de Windows" />
	<String Id="WixExecFirewallExceptionsInstall" Overridable="yes" Value="Configurando el Firewall de Windows" />
	<String Id="WixRollbackFirewallExceptionsUninstall" Overridable="yes" Value="Deshaciendo la configuración del Firewall de Windows" />
	<String Id="WixExecFirewallExceptionsUninstall" Overridable="yes" Value="Quitando la configuración del Firewall de Windows" />
	<String Id="msierrSecureObjectsFailedCreateSD" Overridable="yes" Value="No se pudo crear el descriptor de seguridad [3]\\[4], error: [2]" />
	<String Id="msierrSecureObjectsFailedSet" Overridable="yes" Value="No se pudo aplicar el descriptor de seguridad [3], error: [2]" />
	<String Id="msierrSecureObjectsUnknownType" Overridable="yes" Value="Tipo de objeto desconocido [3], error: [2]" />
</WixLocalization>
''')
once(f'{MSI}/Package/Package.wixproj', '''    <Platforms>x64;ARM64</Platforms>
''', '''    <Platforms>x64;ARM64</Platforms>
    <!-- Portun: instalador en español -->
    <Cultures>es-ES</Cultures>
''', '<Cultures>es-ES</Cultures>')

# Licencia que muestra el instalador: la de Portun (AGPL-3.0), no la política de privacidad de RustDesk.
wr(f'{MSI}/Package/License.rtf', rtf('''
# Portun: licencia

Portun es un programa de BITNET S.A.C. (portun.net) para el acceso remoto y el soporte técnico.

Portun es software libre: puede redistribuirlo y modificarlo bajo los términos de la GNU Affero General Public License, versión 3 (AGPL-3.0), publicada por la Free Software Foundation. Se distribuye sin ninguna garantía, ni siquiera la implícita de comerciabilidad o idoneidad para un propósito particular. Texto completo de la licencia: https://www.gnu.org/licenses/agpl-3.0.html

Portun es una versión modificada de RustDesk 1.5.5. El código fuente de cada versión publicada, los avisos de copyright y los componentes de terceros que incluye están en https://gitlab.com/portun/portun (archivo NOTICE).

# Uso del servicio

El uso del servicio de Portun (servidores de conexión y consola de soporte) se rige por los términos publicados en https://portun.net/terms/

# Datos

Para conectar los equipos, Portun envía a los servidores de Portun el ID del equipo, su nombre, su sistema operativo y su dirección IP. Las sesiones remotas van cifradas de extremo a extremo. Contacto: https://portun.net/contacto/
'''))

# Enlaces y empresa en «Programas y características»; nombre y descripción del instalador.
once(f'{MSI}/preprocess.py', '''    "Contact": {
        "msi": "ARPCONTACT",
        "v": "https://github.com/rustdesk/rustdesk",
    },
    "HelpLink": {
        "msi": "ARPHELPLINK",
        "v": "https://github.com/rustdesk/rustdesk/issues/",
    },
    "ReadMe": {
        "msi": "ARPREADME",
        "v": "https://github.com/rustdesk/rustdesk",
    },''', '''    # Portun: enlaces propios
    "Contact": {
        "msi": "ARPCONTACT",
        "v": "https://portun.net/contacto/",
    },
    "HelpLink": {
        "msi": "ARPHELPLINK",
        "v": "https://portun.net/docs/",
    },
    "ReadMe": {
        "msi": "ARPREADME",
        "v": "https://portun.net/novedades/",
    },
    "UrlInfoAbout": {
        "msi": "ARPURLINFOABOUT",
        "v": "https://portun.net/",
    },''', 'Portun: enlaces propios')
once(f'{MSI}/preprocess.py', '''        "--app-name", type=str, default="RustDesk", help="The app name."''',
     '''        "--app-name", type=str, default="Portun", help="The app name."''', 'default="Portun"')
once(f'{MSI}/preprocess.py', '''        default="Purslane Tech Pte. Ltd.",''', '''        default="BITNET S.A.C.",''', 'default="BITNET S.A.C."')
once(f'{MSI}/preprocess.py', '''f'{indent}<?define Description="{args.app_name} Installer" ?>\\n',''',
     '''f'{indent}<?define Description="Instalador de {args.app_name}" ?>\\n',''', 'Instalador de {args.app_name}')
# La licencia ya es la de Portun: no se reescribe.
once(f'{MSI}/preprocess.py', '''def update_license_file(app_name):
    if app_name == "RustDesk":
        return''', '''def update_license_file(app_name):
    if app_name in ("RustDesk", "Portun"):  # Portun: License.rtf ya es la de Portun
        return''', 'License.rtf ya es la de Portun')

# Procesos y archivos con el nombre de Portun.
once(f'{MSI}/Package/Components/RustDesk.wxs', 'Value="RuntimeBroker_rustdesk.exe"', 'Value="RuntimeBroker_portun.exe"', 'RuntimeBroker_portun.exe')
once(f'{MSI}/CustomActions/CustomActions.cpp', 'L"RuntimeBroker_rustdesk.exe"', 'L"RuntimeBroker_portun.exe"', 'L"RuntimeBroker_portun.exe"')

# Impresora remota: la instala y la quita el propio Portun («Portun Printer» con «Microsoft Print to PDF», paso 45).
once(f'{MSI}/Package/Fragments/CustomActions.wxs',
     '''		<CustomAction Id="InstallPrinter" DllEntry="InstallPrinter" Impersonate="no" Execute="deferred" Return="ignore" BinaryRef="Custom_Actions_Dll"/>
		<CustomAction Id="UninstallPrinter" DllEntry="UninstallPrinter" Impersonate="no" Execute="deferred" Return="ignore" BinaryRef="Custom_Actions_Dll"/>''',
     '''		<!-- Portun: la impresora remota la instala y la quita el propio programa -->
		<CustomAction Id="InstallPrinter" FileRef="App.exe" ExeCommand="--install-remote-printer" Impersonate="no" Execute="deferred" Return="ignore"/>
		<CustomAction Id="UninstallPrinter" FileRef="App.exe" ExeCommand="--uninstall-remote-printer" Impersonate="no" Execute="deferred" Return="ignore"/>''',
     'ExeCommand="--install-remote-printer"')

# Si Portun se instaló antes con el .exe, el MSI lo reemplaza en la misma carpeta (mismo servicio, mismo ID y
# configuración) en vez de pedir que se desinstale: para el servicio, cierra los procesos y quita la entrada vieja
# de «Programas y características».
once(f'{MSI}/Package/Package.wxs',
     '''		<InstallUISequence>
			<Show Dialog="UI_AnotherAppDialog" Before="WelcomeDlg" Condition="NOT Installed AND (APP_WINDOWS_INSTALLER=&quot;#0&quot; OR APP_WINDOWS_INSTALLER32=&quot;#0&quot;)"/>
		</InstallUISequence>
''', '''		<!-- Portun: una instalación anterior hecha con el .exe se reemplaza (no se bloquea) -->
''', 'una instalación anterior hecha con el .exe se reemplaza')
_pk = rd(f'{MSI}/Package/Package.wxs')
_bl = '''			<Custom Action="BlockSelfInstalledApp" After="AppSearch" Condition="NOT Installed AND (APP_WINDOWS_INSTALLER=&quot;#0&quot; OR APP_WINDOWS_INSTALLER32=&quot;#0&quot;)" />
'''
if _bl in _pk: wr(f'{MSI}/Package/Package.wxs', _pk.replace(_bl, '', 1)); print(f'  cambiado: {MSI}/Package/Package.wxs')
once(f'{MSI}/Package/Components/Regs.wxs',
     '''Bitness="always64" KeyPath="yes" Condition="APP_WINDOWS_INSTALLER=&quot;#1&quot;">''',
     '''Bitness="always64" KeyPath="yes" Condition="APP_WINDOWS_INSTALLER=&quot;#1&quot; OR APP_WINDOWS_INSTALLER=&quot;#0&quot;">''',
     'APP_WINDOWS_INSTALLER=&quot;#1&quot; OR APP_WINDOWS_INSTALLER=&quot;#0&quot;')
once(f'{MSI}/Package/Components/Regs.wxs',
     '''Bitness="always32" KeyPath="yes" Condition="APP_WINDOWS_INSTALLER32=&quot;#1&quot;">''',
     '''Bitness="always32" KeyPath="yes" Condition="APP_WINDOWS_INSTALLER32=&quot;#1&quot; OR APP_WINDOWS_INSTALLER32=&quot;#0&quot;">''',
     'APP_WINDOWS_INSTALLER32=&quot;#1&quot; OR APP_WINDOWS_INSTALLER32=&quot;#0&quot;')
