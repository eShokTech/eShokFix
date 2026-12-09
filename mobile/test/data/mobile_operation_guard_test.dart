import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:eshokfix_mobile/data/mobile_operation_guard.dart';

void main() {
  group('MobileOperationGuard', () {
    test('protects an operation until its Future completes', () async {
      final guard = MobileOperationGuard();
      final completer = Completer<void>();

      final pending = guard.run('Captura de evidencia', () => completer.future);
      expect(guard.hasActiveOperations, isTrue);
      expect(guard.activeLabels, ['Captura de evidencia']);

      completer.complete();
      await pending;

      expect(guard.hasActiveOperations, isFalse);
      expect(guard.activeLabels, isEmpty);
    });

    test('supports overlapping protected operations', () async {
      final guard = MobileOperationGuard();
      final first = Completer<void>();
      final second = Completer<void>();

      final firstFuture = guard.run('Cámara', () => first.future);
      final secondFuture = guard.run('Compartir evidencia', () => second.future);

      expect(guard.activeLabels, ['Cámara', 'Compartir evidencia']);

      first.complete();
      await firstFuture;
      expect(guard.activeLabels, ['Compartir evidencia']);

      second.complete();
      await secondFuture;
      expect(guard.hasActiveOperations, isFalse);
    });

    test('releases its guard after an exception', () async {
      final guard = MobileOperationGuard();

      await expectLater(
        guard.run<void>('Imprimir ticket', () async {
          throw StateError('printer unavailable');
        }),
        throwsA(isA<StateError>()),
      );

      expect(guard.hasActiveOperations, isFalse);
    });

    test('waitUntilIdle completes only after every operation is released', () async {
      final guard = MobileOperationGuard();
      final first = Completer<void>();
      final second = Completer<void>();

      final firstFuture = guard.run('Cámara', () => first.future);
      final secondFuture = guard.run('Exportar', () => second.future);
      var idleReached = false;
      final idleFuture = guard.waitUntilIdle().then((_) => idleReached = true);

      first.complete();
      await firstFuture;
      expect(idleReached, isFalse);

      second.complete();
      await secondFuture;
      await idleFuture;
      expect(idleReached, isTrue);
      expect(guard.hasActiveOperations, isFalse);
    });
  });
}
