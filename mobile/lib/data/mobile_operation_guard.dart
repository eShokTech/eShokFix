import 'dart:async';

/// Tracks mobile operations that must finish before an explicit logout.
///
/// The registry is memory-only. It deliberately does not persist an authenticated
/// session: after a process restart SessionGate still displays LoginScreen.
class MobileOperationGuard {
  final Map<int, String> _active = <int, String>{};
  final List<Completer<void>> _idleWaiters = <Completer<void>>[];
  int _nextId = 0;

  bool get hasActiveOperations => _active.isNotEmpty;

  List<String> get activeLabels => List<String>.unmodifiable(_active.values);

  Future<void> waitUntilIdle() async {
    if (!hasActiveOperations) return;
    final waiter = Completer<void>();
    _idleWaiters.add(waiter);
    await waiter.future;
  }

  Future<T> run<T>(
    String label,
    Future<T> Function() operation,
  ) async {
    final id = ++_nextId;
    final cleanLabel = label.trim().isEmpty ? 'Operación en curso' : label.trim();
    _active[id] = cleanLabel;
    try {
      return await operation();
    } finally {
      _active.remove(id);
      if (_active.isEmpty && _idleWaiters.isNotEmpty) {
        final waiters = List<Completer<void>>.from(_idleWaiters);
        _idleWaiters.clear();
        for (final waiter in waiters) {
          if (!waiter.isCompleted) waiter.complete();
        }
      }
    }
  }
}
