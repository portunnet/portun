# Fase 7 de Portun: aplicación de Android. Lo ejecuta portun_patch.py (exec), con root, rd, wr y once.
# Identidad propia (net.portun.app, «Portun»), textos en español, iconos de marca/portun y la librería libportun.so.
import shutil

AND = 'flutter/android/app'
print('61. Android: identidad, textos, iconos y librería de Portun')

# Identificador propio de la aplicación (el espacio de nombres del código Kotlin no cambia: no lo ve el usuario).
once(f'{AND}/build.gradle', '        applicationId "com.carriez.flutter_hbb"\n', '        applicationId "net.portun.app"\n', 'applicationId "net.portun.app"')

# La librería se llama libportun.so (fase 5): Kotlin debe cargar la misma que abre Flutter.
once(f'{AND}/src/main/kotlin/ffi.kt', '        System.loadLibrary("rustdesk")\n', '        System.loadLibrary("portun")\n', 'System.loadLibrary("portun")')

# Nombres visibles.
M = f'{AND}/src/main/AndroidManifest.xml'
once(M, '        android:label="RustDesk"\n        android:roundIcon="@mipmap/ic_launcher"\n',
     '        android:label="@string/app_name"\n        android:roundIcon="@mipmap/ic_launcher_round"\n', 'android:roundIcon="@mipmap/ic_launcher_round"')
once(M, '            android:label="RustDesk Input"\n', '            android:label="@string/input_service_name"\n', '@string/input_service_name')
once(M, '                <data android:scheme="rustdesk" />\n', '                <data android:scheme="portun" />\n', 'android:scheme="portun"')
K = f'{AND}/src/main/kotlin/com/carriez/flutter_hbb'
once(f'{K}/BootReceiver.kt', 'Toast.makeText(context, "RustDesk is Open", Toast.LENGTH_LONG).show()',
     'Toast.makeText(context, context.getString(R.string.boot_toast), Toast.LENGTH_LONG).show()', 'R.string.boot_toast')
once(f'{K}/MainService.kt', 'const val DEFAULT_NOTIFY_TITLE = "RustDesk"', 'const val DEFAULT_NOTIFY_TITLE = "Portun"', 'DEFAULT_NOTIFY_TITLE = "Portun"')
once(f'{K}/MainService.kt', '''            val channelName = "RustDesk Service"''', '''            val channelName = "Portun"''', 'val channelName = "Portun"')
once(f'{K}/MainService.kt', '''                description = "RustDesk Service Channel"''', '''                description = "Portun"''', 'description = "Portun"')

wr(f'{AND}/src/main/res/values/strings.xml', '''<resources>
    <string name="app_name">Portun</string>
    <string name="input_service_name">Portun: remote control</string>
    <string name="boot_toast">Portun is running</string>
    <string name="accessibility_service_description">Lets the support technician control this device with virtual touches, only while a Portun session you accepted is open.</string>
    <string name="foreground_service_special_use_subtype">Keeps Portun available for remote support sessions authorized on this device and shows their notifications. Screen capture only starts after the user accepts.</string>
</resources>
''')
(root / AND / 'src/main/res/values-es').mkdir(exist_ok=True)
wr(f'{AND}/src/main/res/values-es/strings.xml', '''<resources>
    <string name="app_name">Portun</string>
    <string name="input_service_name">Portun: control remoto</string>
    <string name="boot_toast">Portun está en marcha</string>
    <string name="accessibility_service_description">Permite que el técnico de soporte controle este equipo con toques virtuales, solo mientras haya una sesión de Portun que usted aceptó.</string>
    <string name="foreground_service_special_use_subtype">Mantiene Portun disponible para las sesiones de soporte autorizadas en este equipo y muestra sus avisos. La captura de pantalla empieza solo después de que el usuario la acepta.</string>
</resources>
''')
wr(f'{AND}/src/main/res/values/ic_launcher_background.xml', '''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#0E1116</color>
</resources>
''')

# Iconos (marca/portun/android_iconos.py).
n = 0
for d in (root / 'marca/portun/assets/android').iterdir():
    for f in d.glob('*.png'):
        dst = root / AND / 'src/main/res' / d.name / f.name
        if not dst.exists() or dst.read_bytes() != f.read_bytes():
            shutil.copyfile(f, dst); n += 1
print(f'  iconos copiados: {n}')
