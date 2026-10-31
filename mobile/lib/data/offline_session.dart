/// Rules for reopening a previously authenticated local workspace offline.
class OfflineSessionPolicy {
  /// Offline access is a bounded grace period, not a replacement for server auth.
  static const Duration gracePeriod = Duration(days: 30);

  static bool canResume({
    required DateTime? lastVerifiedAt,
    DateTime? now,
  }) {
    if (lastVerifiedAt == null) return false;
    final current = (now ?? DateTime.now()).toUtc();
    final verified = lastVerifiedAt.toUtc();
    final elapsed = current.difference(verified);

    // A clock moved backwards should not extend an offline session.
    return !elapsed.isNegative && elapsed <= gracePeriod;
  }
}
