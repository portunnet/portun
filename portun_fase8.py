# Fase 8 de Portun: aplicación de macOS. Lo ejecuta portun_patch.py (exec), con root, rd, wr y once.
# Portun.app (net.portun.mac) con el icono de Portun. Sin firma de Apple todavía: la compilación genera un .dmg
# sin notarizar (macOS pide confirmarlo la primera vez: clic derecho > Abrir).
import shutil

print('62. macOS: Portun.app, identificador e icono')
X = 'flutter/macos/Runner/Configs/AppInfo.xcconfig'
once(X, 'PRODUCT_NAME = RustDesk\n', 'PRODUCT_NAME = Portun\n', 'PRODUCT_NAME = Portun')
once(X, 'PRODUCT_BUNDLE_IDENTIFIER = com.carriez.flutterHbb\n', 'PRODUCT_BUNDLE_IDENTIFIER = net.portun.mac\n', 'net.portun.mac')
once(X, 'PRODUCT_COPYRIGHT = Copyright © 2026 Purslane Tech Pte. Ltd. All rights reserved.\n',
     'PRODUCT_COPYRIGHT = Copyright © 2026 BITNET. Licencia AGPL-3.0.\n', 'Copyright © 2026 BITNET.')
P = 'flutter/macos/Runner/Info.plist'
once(P, '\t\t\t<string>com.carriez.rustdesk</string>\n', '\t\t\t<string>net.portun.mac</string>\n', '<string>net.portun.mac</string>')
once(P, '\t\t\t\t<string>rustdesk</string>\n', '\t\t\t\t<string>portun</string>\n', '\t\t\t\t<string>portun</string>\n')
src, dst = root / 'marca/portun/assets/portun.icns', root / 'flutter/macos/Runner/AppIcon.icns'
if dst.read_bytes() != src.read_bytes():
    shutil.copyfile(src, dst); print('  icono copiado: flutter/macos/Runner/AppIcon.icns')
