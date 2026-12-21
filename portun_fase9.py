# Fase 9 de Portun: aplicación de iOS. Lo ejecuta portun_patch.py (exec), con root, rd, wr y once.
# Portun (net.portun.ios) con el icono de Portun. Sin cuenta de Apple Developer todavía: la compilación genera un .ipa
# sin firmar solo como artefacto de prueba (no se publica; para instalarlo hace falta firmarlo y subirlo a TestFlight).
import json
from PIL import Image

print('63. iOS: Portun, identificador e icono')
P = 'flutter/ios/Runner/Info.plist'
s = rd(P)
if '<string>RustDesk</string>' in s:
    s = s.replace('\t<key>CFBundleDisplayName</key>\n\t<string>RustDesk</string>', '\t<key>CFBundleDisplayName</key>\n\t<string>Portun</string>')
    s = s.replace('\t<key>CFBundleName</key>\n\t<string>RustDesk</string>', '\t<key>CFBundleName</key>\n\t<string>Portun</string>')
    wr(P, s)
once(P, '\t\t\t<string>com.carriez.rustdesk</string>\n', '\t\t\t<string>net.portun.ios</string>\n', '<string>net.portun.ios</string>')
once(P, '\t\t\t\t<string>rustdesk</string>\n', '\t\t\t\t<string>portun</string>\n', '\t\t\t\t<string>portun</string>\n')
if 'RustDesk' in rd(P) or 'rustdesk' in rd(P): sys.exit('ERROR: iOS Info.plist aún dice RustDesk')
X = 'flutter/ios/Runner.xcodeproj/project.pbxproj'
s = rd(X)
if 'com.carriez.flutterHbb' in s: wr(X, s.replace('PRODUCT_BUNDLE_IDENTIFIER = com.carriez.flutterHbb;', 'PRODUCT_BUNDLE_IDENTIFIER = net.portun.ios;'))
# iconos: cada tamaño de Contents.json desde el de 1024 (iOS no admite transparencia: se guarda RGB)
d = root / 'flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset'
src = Image.open(root / 'marca/portun/assets/ios/AppIcon-1024.png').convert('RGB')
n = 0
for im in json.loads((d / 'Contents.json').read_text(encoding='utf-8'))['images']:
    if not im.get('filename'): continue
    px = round(float(im['size'].split('x')[0]) * int(im['scale'].rstrip('x')))
    out = d / im['filename']
    new = src if px == 1024 else src.resize((px, px), Image.LANCZOS)
    import io
    b = io.BytesIO(); new.save(b, 'PNG', optimize=True); b = b.getvalue()
    if not out.exists() or out.read_bytes() != b: out.write_bytes(b); n += 1
if n: print(f'  iconos de iOS: {n}')
