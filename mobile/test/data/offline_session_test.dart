import 'package:flutter_test/flutter_test.dart';
import 'package:eshokfix_mobile/data/offline_session.dart';

void main() {
  group('OfflineSessionPolicy', () {
    final now = DateTime.utc(2026, 10, 31, 12);

    test('allows a recently verified session', () {
      expect(
        OfflineSessionPolicy.canResume(
          lastVerifiedAt: now.subtract(const Duration(days: 2)),
          now: now,
        ),
        isTrue,
      );
    });

    test('allows the exact grace-period boundary', () {
      expect(
        OfflineSessionPolicy.canResume(
          lastVerifiedAt: now.subtract(OfflineSessionPolicy.gracePeriod),
          now: now,
        ),
        isTrue,
      );
    });

    test('rejects a session older than the grace period', () {
      expect(
        OfflineSessionPolicy.canResume(
          lastVerifiedAt: now.subtract(const Duration(days: 31)),
          now: now,
        ),
        isFalse,
      );
    });

    test('rejects missing verification timestamp', () {
      expect(
        OfflineSessionPolicy.canResume(lastVerifiedAt: null, now: now),
        isFalse,
      );
    });

    test('rejects a clock earlier than the last verification', () {
      expect(
        OfflineSessionPolicy.canResume(
          lastVerifiedAt: now,
          now: now.subtract(const Duration(minutes: 1)),
        ),
        isFalse,
      );
    });
  });
}
