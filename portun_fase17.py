# Fase 17 (2.0.12): la compilación deja de hacer el DMG para Mac con procesador Intel.
#   El trabajo x86_64-apple-darwin fallaba siempre en «flutter pub get» (código 134) en macos-15-intel, y GitHub
#   retira esos equipos de compilación en 2027. Queda el DMG de Apple Silicon (aarch64). La publicación y la consola
#   ya toleran que falte portun-<versión>-x86_64.dmg.
# Se ejecuta al final de portun_patch.py, después de la fase 16 (la fase 10 cambia esta misma entrada de la matriz).

print('80. compilación: sin el trabajo de macOS Intel (.github/workflows/portun-windows.yml)')
once('.github/workflows/portun-windows.yml', '        job:\n          - {\n              target: x86_64-apple-darwin,\n              os: macos-15-intel, #macos-latest or macos-14 use M1 now, https://docs.github.com/en/actions/using-github-hosted-runners/about-github-hosted-runners/about-github-hosted-runners#:~:text=14%20GB-,macos%2Dlatest%20or%20macos%2D14,-The%20macos%2Dlatestlabel\n              extra-build-args: "",\n              extra-cargo-features: "",\n              arch: x86_64,\n              vcpkg-triplet: x64-osx,\n            }\n', '        job:\n          # Portun: sin Mac Intel (GitHub retira esos equipos de compilación en 2027 y Apple ya no les da soporte).\n', 'sin Mac Intel')
