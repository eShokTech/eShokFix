import 'dart:convert';
import 'dart:math';

import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

/// Persistent local cache and mutation queue for the mobile client.
///
/// This store does not perform network requests or apply queued mutations to
/// the server. The sync coordinator must validate and acknowledge each event.
class OfflineStore {
  OfflineStore._(this._database);

  final Database _database;

  static const int _schemaVersion = 1;

  static Future<OfflineStore> open() async {
    final root = await getDatabasesPath();
    final database = await openDatabase(
      p.join(root, 'eshokfix_mobile.db'),
      version: _schemaVersion,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE cached_orders (
            order_id INTEGER PRIMARY KEY,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
          )
        ''');
        await db.execute('''
          CREATE TABLE local_mutations (
            event_id TEXT PRIMARY KEY,
            entity_type TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            operation TEXT NOT NULL CHECK (operation IN ('upsert', 'delete')),
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            synced_at TEXT
          )
        ''');
        await db.execute('''
          CREATE INDEX idx_local_mutations_pending
          ON local_mutations(synced_at, created_at)
        ''');
      },
    );
    return OfflineStore._(database);
  }

  Future<void> cacheOrders(List<Map<String, dynamic>> orders) async {
    final now = DateTime.now().toUtc().toIso8601String();
    final batch = _database.batch();
    for (final order in orders) {
      final rawId = order['id'];
      final id = rawId is int ? rawId : int.tryParse('$rawId');
      if (id == null || id <= 0) {
        continue;
      }
      batch.insert(
        'cached_orders',
        {
          'order_id': id,
          'payload_json': jsonEncode(order),
          'updated_at': now,
        },
        conflictAlgorithm: ConflictAlgorithm.replace,
      );
    }
    await batch.commit(noResult: true);
  }

  Future<List<Map<String, dynamic>>> cachedOrders() async {
    final rows = await _database.query(
      'cached_orders',
      orderBy: 'updated_at DESC, order_id DESC',
    );
    return rows
        .map((row) => Map<String, dynamic>.from(
              jsonDecode(row['payload_json']! as String) as Map,
            ))
        .toList(growable: false);
  }

  Future<Map<String, dynamic>?> cachedOrder(int id) async {
    final rows = await _database.query(
      'cached_orders',
      where: 'order_id = ?',
      whereArgs: [id],
      limit: 1,
    );
    if (rows.isEmpty) return null;
    return Map<String, dynamic>.from(
      jsonDecode(rows.first['payload_json']! as String) as Map,
    );
  }

  Future<String> queueMutation({
    required String entityType,
    required String entityId,
    required String operation,
    required Map<String, dynamic> payload,
  }) async {
    if (entityType.trim().isEmpty || entityId.trim().isEmpty) {
      throw ArgumentError('entityType y entityId son obligatorios.');
    }
    if (operation != 'upsert' && operation != 'delete') {
      throw ArgumentError.value(operation, 'operation', 'Debe ser upsert o delete.');
    }
    final random = Random.secure();
    final eventId =
        '${DateTime.now().toUtc().microsecondsSinceEpoch}-${_randomHex(random)}';
    await _database.insert('local_mutations', {
      'event_id': eventId,
      'entity_type': entityType,
      'entity_id': entityId,
      'operation': operation,
      'payload_json': jsonEncode(payload),
      'created_at': DateTime.now().toUtc().toIso8601String(),
    });
    return eventId;
  }

  Future<List<Map<String, dynamic>>> pendingMutations({int limit = 100}) async {
    if (limit < 1 || limit > 500) {
      throw ArgumentError.value(limit, 'limit', 'Debe estar entre 1 y 500.');
    }
    final rows = await _database.query(
      'local_mutations',
      where: 'synced_at IS NULL',
      orderBy: 'created_at ASC, event_id ASC',
      limit: limit,
    );
    return rows.map((row) {
      final result = Map<String, dynamic>.from(row);
      result['payload'] =
          jsonDecode(result.remove('payload_json')! as String);
      return result;
    }).toList(growable: false);
  }

  Future<void> markMutationSynced(String eventId) async {
    await _database.update(
      'local_mutations',
      {
        'synced_at': DateTime.now().toUtc().toIso8601String(),
        'last_error': null,
      },
      where: 'event_id = ? AND synced_at IS NULL',
      whereArgs: [eventId],
    );
  }

  Future<void> recordMutationFailure(String eventId, String message) async {
    await _database.rawUpdate(
      '''
      UPDATE local_mutations
      SET attempts = attempts + 1, last_error = ?
      WHERE event_id = ? AND synced_at IS NULL
      ''',
      [message, eventId],
    );
  }

  Future<void> close() => _database.close();

  static String _randomHex(Random random) {
    return List<int>.generate(8, (_) => random.nextInt(16))
        .map((digit) => digit.toRadixString(16))
        .join();
  }
}
