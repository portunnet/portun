// Portun: «Pedir ayuda». Abre un ticket en la consola de soporte. Lo envía el servicio (ID + uuid del equipo).
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_hbb/common.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'package:get/get.dart';
import 'package:window_manager/window_manager.dart';

Future<void> portunAskHelp(BuildContext context) async {
  final subject = TextEditingController();
  final description = TextEditingController();
  final name = TextEditingController();
  final contact = TextEditingController();
  String? error;
  var sending = false;
  var shot = false; // Portun: adjuntar una captura de la pantalla (desmarcado por defecto)
  await showDialog<void>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) => StatefulBuilder(builder: (ctx, setState) {
      Future<void> send() async {
        final s = subject.text.trim();
        if (s.length < 3) {
          setState(() => error = portunT('Escriba en pocas palabras qué necesita.',
              'Briefly describe what you need.'));
          return;
        }
        setState(() {
          sending = true;
          error = null;
        });
        final before = await bind.mainGetOption(key: 'portun-ticket-result');
        // con captura: el programa se aparta para no tapar lo que el usuario quiere mostrar
        if (shot) await windowManager.minimize();
        await bind.mainSetOption(
            key: 'portun-ticket',
            value: jsonEncode({
              'subject': s,
              'description': description.text.trim(),
              'name': name.text.trim(),
              'contact': contact.text.trim(),
              'screenshot': shot,
            }));
        Future<void> back() async {
          if (shot) {
            await windowManager.restore();
            await windowManager.focus();
          }
        }
        for (var i = 0; i < 60; i++) {
          await Future.delayed(const Duration(seconds: 1));
          final r = await bind.mainGetOption(key: 'portun-ticket-result');
          if (r.isEmpty || r == before) continue;
          await back();
          final parts = r.split(' ');
          if (parts.length >= 3 && parts[1] == 'ok') {
            if (ctx.mounted) Navigator.of(ctx).pop();
            showToast(portunT(
                'Pedido enviado. Número de ticket: ${parts[2]}. El equipo de soporte se pondrá en contacto.',
                'Request sent. Ticket number: ${parts[2]}. Support will contact you.'));
            return;
          }
          setState(() {
            sending = false;
            error = parts.length >= 3
                ? parts.sublist(2).join(' ')
                : portunT('No se pudo enviar.', 'Could not send.');
          });
          return;
        }
        await back();
        setState(() {
          sending = false;
          error = portunT('El servicio de Portun no respondió. Inténtelo de nuevo.',
              'The Portun service did not respond. Please try again.');
        });
      }

      Widget field(TextEditingController c, String label,
              {int lines = 1, int max = 200, bool autofocus = false}) =>
          TextField(
            controller: c,
            autofocus: autofocus,
            enabled: !sending,
            minLines: lines,
            maxLines: lines,
            maxLength: max,
            decoration: InputDecoration(labelText: label, counterText: ''),
          ).marginOnly(bottom: 10);

      return AlertDialog(
        title: Text(portunT('Pedir ayuda', 'Ask for help')),
        content: SizedBox(
          width: 420,
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(portunT(
                        'Su pedido llega al equipo de soporte junto con los datos de este equipo.',
                        'Your request reaches the support team with this computer\'s details.'))
                    .marginOnly(bottom: 12),
                field(subject, portunT('¿Qué necesita?', 'What do you need?'),
                    autofocus: true),
                field(description,
                    portunT('Detalles (opcional)', 'Details (optional)'),
                    lines: 4, max: 2000),
                field(name, portunT('Su nombre', 'Your name'), max: 120),
                field(contact,
                    portunT('Teléfono, anexo o correo', 'Phone or email'),
                    max: 200),
                CheckboxListTile(
                  value: shot,
                  onChanged: sending ? null : (v) => setState(() => shot = v ?? false),
                  contentPadding: EdgeInsets.zero,
                  controlAffinity: ListTileControlAffinity.leading,
                  dense: true,
                  title: Text(portunT('Adjuntar una captura de mi pantalla',
                      'Attach a screenshot of my screen')),
                  subtitle: Text(portunT(
                      'La ven solo los técnicos de soporte. Cierre antes lo que no quiera mostrar.',
                      'Only support technicians see it. Close anything you do not want to show first.')),
                ),
                if (error != null)
                  Text(error!,
                      style: TextStyle(color: Theme.of(ctx).colorScheme.error)),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: sending ? null : () => portunMyTickets(ctx),
            child: Text(portunT('Mis pedidos', 'My requests')),
          ),
          TextButton(
            onPressed: sending ? null : () => Navigator.of(ctx).pop(),
            child: Text(portunT('Cancelar', 'Cancel')),
          ),
          ElevatedButton(
            onPressed: sending ? null : send,
            child: Text(sending
                ? portunT('Enviando…', 'Sending…')
                : portunT('Enviar', 'Send')),
          ),
        ],
      );
    }),
  );
  subject.dispose();
  description.dispose();
  name.dispose();
  contact.dispose();
}

// Portun: «Mis pedidos». El servicio consulta la consola (ID + uuid) y deja el resultado en las opciones.
Future<String> _portunQueryTickets() async {
  final before = await bind.mainGetOption(key: 'portun-tickets-result');
  await bind.mainSetOption(
      key: 'portun-tickets-query',
      value: DateTime.now().millisecondsSinceEpoch.toString());
  for (var i = 0; i < 20; i++) {
    await Future.delayed(const Duration(seconds: 1));
    final r = await bind.mainGetOption(key: 'portun-tickets-result');
    if (r.isNotEmpty && r != before) return r;
  }
  return '';
}

String _portunWhen(String iso) {
  final d = DateTime.tryParse(iso)?.toLocal();
  if (d == null) return '';
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(d.day)}/${two(d.month)}/${d.year} ${two(d.hour)}:${two(d.minute)}';
}

const _portunStatus = {
  'open': ['Abierto', 'Open'],
  'in_progress': ['En curso', 'In progress'],
  'closed': ['Cerrado', 'Closed'],
};

Widget _portunTicketsBody(BuildContext ctx, String r) {
  final sp = r.indexOf(' ');
  final rest = sp < 0 ? '' : r.substring(sp + 1);
  List<dynamic>? list;
  String? error;
  if (rest.startsWith('ok ')) {
    try {
      list = jsonDecode(rest.substring(3)) as List<dynamic>;
    } catch (_) {
      error = portunT('Respuesta no válida.', 'Invalid response.');
    }
  } else if (rest.startsWith('error ')) {
    error = rest.substring(6);
  } else {
    error = portunT('El servicio de Portun no respondió. Inténtelo de nuevo.',
        'The Portun service did not respond. Please try again.');
  }
  if (error != null || list == null) {
    return Text(error ?? '',
        style: TextStyle(color: Theme.of(ctx).colorScheme.error));
  }
  if (list.isEmpty) {
    return Text(
        portunT('No tiene pedidos recientes.', 'You have no recent requests.'));
  }
  return ConstrainedBox(
    constraints: const BoxConstraints(maxHeight: 360),
    child: ListView(
      shrinkWrap: true,
      children: list.map((k) {
        final m = k as Map<String, dynamic>;
        final code = (m['status'] ?? '').toString();
        final st = _portunStatus[code] ?? [code, code];
        final who = (m['technician'] ?? '').toString();
        final sub = [
          portunT(st[0], st[1]),
          if (who.isNotEmpty) portunT('Lo atiende $who', 'Handled by $who'),
          _portunWhen((m['updated_at'] ?? '').toString()),
        ].where((x) => x.isNotEmpty).join(' · ');
        final reply = (m['reply'] ?? '').toString().trim();
        return ListTile(
          dense: true,
          contentPadding: EdgeInsets.zero,
          leading: Icon(
              code == 'closed' ? Icons.check_circle_outline : Icons.schedule,
              size: 20),
          title: Text('#${m['number']} · ${m['subject']}'),
          subtitle: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(sub),
              // Portun: última respuesta del equipo de soporte (los comentarios internos no llegan aquí)
              if (reply.isNotEmpty)
                Container(
                  width: double.infinity,
                  margin: const EdgeInsets.only(top: 6),
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: Theme.of(ctx).colorScheme.surfaceContainerHighest,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                          portunT('Respuesta de soporte', 'Support reply') +
                              (_portunWhen((m['reply_at'] ?? '').toString()).isEmpty
                                  ? ''
                                  : ' · ${_portunWhen((m['reply_at'] ?? '').toString())}'),
                          style: Theme.of(ctx).textTheme.labelSmall),
                      const SizedBox(height: 2),
                      SelectableText(reply),
                    ],
                  ),
                ),
            ],
          ),
        );
      }).toList(),
    ),
  );
}

Future<void> portunMyTickets(BuildContext context) async {
  final query = _portunQueryTickets();
  await showDialog<void>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: Text(portunT('Mis pedidos', 'My requests')),
      content: SizedBox(
        width: 440,
        child: FutureBuilder<String>(
          future: query,
          builder: (ctx, snap) => snap.hasData
              ? _portunTicketsBody(ctx, snap.data!)
              : const SizedBox(
                  height: 80, child: Center(child: CircularProgressIndicator())),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(ctx).pop(),
          child: Text(portunT('Cerrar', 'Close')),
        ),
      ],
    ),
  );
}
