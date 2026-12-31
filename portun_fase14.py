# Fase 14 (2.0.10): mejoras visuales de la ventana de Windows.
#   - Ventana de la sesión: franja «Sesión remota activa» arriba de cada conexión, con «Terminar».
#   - Pantalla principal: estado del equipo en la tarjeta del ID (listo, conectando, sin conexión, sesión activa).
#   - Configuración › General: lo técnico (códec, audio, Wayland, atajos de teclado) bajo «Opciones avanzadas».
#   - Modo oscuro: cobre en lugar del azul genérico, bordes y resaltados del mismo tono que el fondo obsidiana.
# Se ejecuta al final de portun_patch.py, después de la fase 13.

print('72. sesión: franja «Sesión remota activa» con «Terminar» (flutter/lib/desktop/pages/server_page.dart)')
P = 'flutter/lib/desktop/pages/server_page.dart'
once(P, """  @override
  Widget build(BuildContext context) {
    super.build(context);
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(10.0),
        gradient: LinearGradient(""", """  @override
  Widget build(BuildContext context) {
    super.build(context);
    // Portun: mientras la conexión está activa, una franja roja arriba deja claro que alguien está conectado
    // y permite cortarla sin buscar el botón «Desconectar» al pie.
    return Column(mainAxisSize: MainAxisSize.min, children: [
      if (client.authorized && !client.disconnected) _portunLiveBar(),
      _portunHeaderCard(),
    ]);
  }

  Widget _portunLiveBar() {
    final remote = client.type_() == ClientType.remote;
    return Container(
      margin: const EdgeInsets.only(left: 5, right: 5, top: 8),
      padding: const EdgeInsets.only(left: 10, right: 4, top: 4, bottom: 4),
      decoration: BoxDecoration(
          color: const Color(0xFFB42318), // rojo; el texto blanco se lee con contraste AA (6,1:1)
          borderRadius: BorderRadius.circular(8)),
      child: Row(children: [
        const Icon(Icons.fiber_manual_record, size: 12, color: Colors.white),
        const SizedBox(width: 6),
        Expanded(
          child: Text(
              remote
                  ? portunT('Sesión remota activa: pueden ver y controlar este equipo',
                      'Remote session active: they can see and control this computer')
                  : portunT('Conexión remota activa', 'Remote connection active'),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w600)),
        ),
        TextButton(
          onPressed: () => bind.cmCloseConnection(connId: client.id),
          style: TextButton.styleFrom(
              foregroundColor: Colors.white,
              backgroundColor: Colors.white.withOpacity(0.16),
              visualDensity: VisualDensity.compact,
              padding: const EdgeInsets.symmetric(horizontal: 10),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6))),
          child: Text(portunT('Terminar', 'End'),
              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
        ),
      ]),
    );
  }

  Widget _portunHeaderCard() {
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(10.0),
        gradient: LinearGradient(""", 'Widget _portunLiveBar()')

print('73. pantalla principal: estado del equipo en la tarjeta del ID (flutter/lib/desktop/pages/desktop_home_page.dart)')
P = 'flutter/lib/desktop/pages/desktop_home_page.dart'
once(P, """      child: Column(children: [
        buildIDBoard(context),
        Divider(height: 1, indent: 14, endIndent: 14, color: line),""", """      child: Column(children: [
        _portunStatusPill(context),
        buildIDBoard(context),
        Divider(height: 1, indent: 14, endIndent: 14, color: line),""", '_portunStatusPill(context),')
once(P, """  Widget _portunE2E(BuildContext context) {""", """  /// Portun: estado del equipo arriba de la tarjeta del ID: sesión activa, listo, conectando o sin conexión.
  Widget _portunStatusPill(BuildContext context) {
    final dark = _isDark(context);
    final stopped = Get.find<RxBool>(tag: 'stop-service');
    return Obx(() {
      final sessions = stateGlobal.videoConnCount.value;
      final st = stateGlobal.svcStatus.value;
      late final Color c;
      late final String text;
      if (sessions > 0) {
        c = dark ? const Color(0xFFF97066) : const Color(0xFFB42318);
        text = sessions == 1
            ? _pt('Sesión remota activa', 'Remote session active')
            : _pt('$sessions sesiones remotas activas', '$sessions remote sessions active');
      } else if (stopped.value || st == SvcStatus.notReady) {
        c = dark ? const Color(0xFFF97066) : const Color(0xFFB42318);
        text = stopped.value
            ? _pt('Servicio detenido', 'Service stopped')
            : _pt('Sin conexión con el servidor', 'Not connected to the server');
      } else if (st == SvcStatus.connecting) {
        c = dark ? const Color(0xFFFDB022) : const Color(0xFF93370D);
        text = _pt('Conectando…', 'Connecting…');
      } else {
        c = dark ? const Color(0xFF14B8A6) : const Color(0xFF0F766E);
        text = _pt('Listo para recibir ayuda', 'Ready to receive support');
      }
      return Padding(
        padding: const EdgeInsets.only(left: 14, right: 10, top: 12),
        child: Align(
          alignment: Alignment.centerLeft,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
            decoration: BoxDecoration(
                color: c.withOpacity(0.12), borderRadius: BorderRadius.circular(20)),
            child: Row(mainAxisSize: MainAxisSize.min, children: [
              Icon(Icons.circle, size: 8, color: c),
              const SizedBox(width: 6),
              Flexible(
                child: Text(text,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: c)),
              ),
            ]),
          ),
        ),
      );
    });
  }

  Widget _portunE2E(BuildContext context) {""", 'Widget _portunStatusPill(BuildContext context)')

print('74. configuración: «Opciones avanzadas» en General (flutter/lib/desktop/pages/desktop_setting_page.dart)')
P = 'flutter/lib/desktop/pages/desktop_setting_page.dart'
once(P, """  final GlobalKey _minToolbarOptionKey = GlobalKey();

  @override
  Widget build(BuildContext context) {
    final scrollController = ScrollController();
    return ListView(
      controller: scrollController,
      children: [
        if (!isWeb) service(),
        theme(),
        _Card(title: 'Language', children: [language()]),
        if (!isWeb) hwcodec(),
        if (!isWeb) audio(context),
        if (!isWeb) record(context),
        if (!isWeb) WaylandCard(),
        other(),
        if (!bind.isIncomingOnly()) keyboardShortcuts(),
      ],
    ).marginOnly(bottom: _kListViewBottomMargin);
  }
""", """  final GlobalKey _minToolbarOptionKey = GlobalKey();
  // Portun: lo técnico (códec, audio, Wayland, atajos) queda oculto hasta pedirlo; se recuerda la elección.
  bool _portunAdvanced =
      bind.mainGetLocalOption(key: 'portun-settings-advanced') == 'Y';

  @override
  Widget build(BuildContext context) {
    final scrollController = ScrollController();
    return ListView(
      controller: scrollController,
      children: [
        if (!isWeb) service(),
        theme(),
        _Card(title: 'Language', children: [language()]),
        if (!isWeb) record(context),
        other(),
        _portunAdvancedToggle(),
        if (_portunAdvanced) ...[
          if (!isWeb) hwcodec(),
          if (!isWeb) audio(context),
          if (!isWeb) WaylandCard(),
          if (!bind.isIncomingOnly()) keyboardShortcuts(),
        ],
      ],
    ).marginOnly(bottom: _kListViewBottomMargin);
  }

  Widget _portunAdvancedToggle() {
    return Align(
      alignment: Alignment.centerLeft,
      child: TextButton.icon(
        onPressed: () async {
          final v = !_portunAdvanced;
          await bind.mainSetLocalOption(key: 'portun-settings-advanced', value: v ? 'Y' : '');
          setState(() => _portunAdvanced = v);
        },
        icon: Icon(_portunAdvanced ? Icons.expand_less : Icons.expand_more, size: 18),
        label: Text(_portunAdvanced
            ? portunT('Ocultar opciones avanzadas', 'Hide advanced options')
            : portunT('Opciones avanzadas (códec, audio, atajos de teclado)',
                'Advanced options (codec, audio, keyboard shortcuts)')),
      ),
    ).marginOnly(left: _kCardLeftMargin, top: 6);
  }
""", 'Widget _portunAdvancedToggle()')

print('75. modo oscuro: cobre y tonos obsidiana (flutter/lib/common.dart)')
P = 'flutter/lib/common.dart'
once(P, """    colorScheme: ColorScheme.dark(
      primary: Colors.blue,
      secondary: accent,""", """    colorScheme: ColorScheme.dark(
      primary: Color(0xFFC8743A), // Portun: cobre claro (5,4:1 sobre obsidiana), no el azul genérico
      secondary: accent,""", 'primary: Color(0xFFC8743A), // Portun')
once(P, """            backgroundColor: MaterialStatePropertyAll(Color(0xFF121212)))),""",
"""            backgroundColor: MaterialStatePropertyAll(Color(0xFF161B22)))), // Portun: obsidiana""",
'MaterialStatePropertyAll(Color(0xFF161B22)))), // Portun')
once(P, """  static final dark = ColorThemeExtension(
    border: Color(0xFF555555),
    border2: Color(0xFFE5E5E5),
    border3: Colors.white24,
    highlight: Color(0xFF3F3F3F),""", """  static final dark = ColorThemeExtension(
    border: Color(0xFF2A313B), // Portun: bordes y resaltados en tonos obsidiana
    border2: Color(0xFFE5E5E5),
    border3: Colors.white24,
    highlight: Color(0xFF1F2630),""", 'border: Color(0xFF2A313B), // Portun')
once(P, """    return Color(0xFFE04F5F);
  }
  return Color(0xFF2C8CFF);
}""", """    return Color(0xFFE04F5F);
  }
  return MyTheme.accent; // Portun: avisos informativos en cobre
}""", 'return MyTheme.accent; // Portun: avisos informativos en cobre')
