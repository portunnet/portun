// Portun: «Pedir ayuda». Abre un ticket en la consola de soporte. Lo envía el servicio (ID + uuid del equipo).
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_hbb/common.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'package:get/get.dart';

Future<void> portunAskHelp(BuildContext context) async {
  final subject = TextEditingController();
  final description = TextEditingController();
  final name = TextEditingController();
  final contact = TextEditingController();
  String? error;
  var sending = false;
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
        await bind.mainSetOption(
            key: 'portun-ticket',
            value: jsonEncode({
              'subject': s,
              'description': description.text.trim(),
              'name': name.text.trim(),
              'contact': contact.text.trim(),
            }));
        for (var i = 0; i < 40; i++) {
          await Future.delayed(const Duration(seconds: 1));
          final r = await bind.mainGetOption(key: 'portun-ticket-result');
          if (r.isEmpty || r == before) continue;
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
                if (error != null)
                  Text(error!,
                      style: TextStyle(color: Theme.of(ctx).colorScheme.error)),
              ],
            ),
          ),
        ),
        actions: [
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
