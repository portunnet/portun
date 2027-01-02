# Fase 18: el aviso «no se pudo publicar en GitHub» sale también cuando falla la publicación en GitLab.
#   El paso «Publicar» (GitHub) puede fallar sin detener el flujo (continue-on-error) y entonces sale en verde;
#   el aviso era la única señal, pero sin always() se saltaba si después fallaba GitLab.
# Se ejecuta al final de portun_patch.py, después de la fase 17 (la fase 10 escribe este paso).

print('81. publicar: aviso si GitHub no la publicó, siempre (.github/workflows/portun-release.yml)')
once('.github/workflows/portun-release.yml', '      - name: Aviso si GitHub no la publicó\n        if: steps.github.outcome == \'failure\'\n        run: echo "::warning::La versión no se pudo publicar en GitHub (ver el paso «Publicar»); sí quedó en GitLab."\n', '      - name: Aviso si GitHub no la publicó\n        # always(): también cuando falla la publicación en GitLab (sin él, este aviso se saltaba).\n        if: always() && steps.github.outcome == \'failure\'\n        run: echo "::warning::La versión no se pudo publicar en GitHub (el error está en el paso «Publicar», que sale en verde porque puede fallar sin detener la publicación en GitLab)."\n', "always() && steps.github.outcome")
