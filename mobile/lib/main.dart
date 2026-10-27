import 'dart:convert';
import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'data/offline_store.dart';
import 'package:http/http.dart' as http;

const Color ink = Color(0xFF25213A);
const Color purple = Color(0xFF6C4AB6);
const Color purpleLight = Color(0xFFCBB9E8);
const Color canvas = Color(0xFFF7F5FB);
const Color muted = Color(0xFF77738B);
const Color borderColor = Color(0xFFE9E4F2);

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const EShokFixMobileApp());
}

class EShokFixMobileApp extends StatelessWidget {
  const EShokFixMobileApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'eShokFix',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        scaffoldBackgroundColor: canvas,
        colorScheme: ColorScheme.fromSeed(seedColor: purple).copyWith(
          primary: purple,
          surface: Colors.white,
        ),
        fontFamily: 'Roboto',
        appBarTheme: const AppBarTheme(
          backgroundColor: canvas,
          foregroundColor: ink,
          elevation: 0,
          centerTitle: false,
        ),
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: Colors.white,
          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
          hintStyle: const TextStyle(color: Color(0xFFA5A0B4)),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(16),
            borderSide: const BorderSide(color: borderColor),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(16),
            borderSide: const BorderSide(color: borderColor),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(16),
            borderSide: const BorderSide(color: purple, width: 1.5),
          ),
        ),
      ),
      home: const SessionGate(),
    );
  }
}

class MobileApi {
  MobileApi(this.baseUrl, {String? token}) : token = token;

  final String baseUrl;
  String? token;
  Future<OfflineStore>? _offlineStoreFuture;
  Future<OfflineStore> get _offlineStore =>
      _offlineStoreFuture ??= OfflineStore.open();
  static const _storage = FlutterSecureStorage();
  static const _tokenKey = 'mobile_access_token';
  static const _urlKey = 'mobile_api_url';

  static Future<String?> savedToken() => _storage.read(key: _tokenKey);

  /// Busca el equipo de escritorio en la red local mediante UDP broadcast.
  /// La autenticación sigue ocurriendo exclusivamente por la API HTTP.
  static Future<String?> discoverServer({
    Duration timeout = const Duration(seconds: 4),
  }) async {
    RawDatagramSocket? socket;
    final completer = Completer<String?>();
    StreamSubscription<RawSocketEvent>? subscription;
    try {
      final boundSocket = await RawDatagramSocket.bind(
        InternetAddress.anyIPv4,
        0,
        reuseAddress: true,
      );
      socket = boundSocket;
      boundSocket.broadcastEnabled = true;
      subscription = boundSocket.listen((event) {
        if (event != RawSocketEvent.read) return;
        Datagram? packet;
        while ((packet = boundSocket.receive()) != null) {
          try {
            final decoded = jsonDecode(utf8.decode(packet!.data));
            if (decoded is! Map ||
                decoded['service'] != 'eshokfix-discovery' ||
                decoded['version'] != 1 ||
                decoded['host'] is! String ||
                decoded['port'] is! int) {
              continue;
            }
            final host = (decoded['host'] as String).trim();
            final port = decoded['port'] as int;
            if (host.isEmpty || port < 1 || port > 65535) continue;
            if (!completer.isCompleted) {
              completer.complete('http://$host:$port');
            }
            break;
          } on FormatException {
            continue;
          } on TypeError {
            continue;
          }
        }
      });
      final request = utf8.encode(jsonEncode({
        'service': 'eshokfix-discovery',
        'action': 'discover',
        'version': 1,
      }));
      boundSocket.send(request, InternetAddress('255.255.255.255'), 45876);
      final discoveredUrl =
          await completer.future.timeout(timeout, onTimeout: () => null);
      if (discoveredUrl == null) return null;

      // UDP only finds a candidate. Confirm that the HTTP API is actually alive
      // before showing the address as discovered.
      try {
        final response = await http
            .get(Uri.parse('$discoveredUrl/health'))
            .timeout(const Duration(seconds: 3));
        if (response.statusCode != 200) return null;
        final health = jsonDecode(response.body);
        if (health is! Map ||
            health['status'] != 'ok' ||
            health['service'] != 'eshokfix-mobile-api') {
          return null;
        }
        return discoveredUrl;
      } on Exception {
        return null;
      }
    } on SocketException {
      return null;
    } finally {
      await subscription?.cancel();
      socket?.close();
    }
  }
  static Future<String?> savedUrl() => _storage.read(key: _urlKey);

  static Future<void> saveSession(String url, String accessToken) async {
    await _storage.write(key: _urlKey, value: _cleanUrl(url));
    await _storage.write(key: _tokenKey, value: accessToken);
  }

  static Future<void> clearSession() async {
    await _storage.delete(key: _tokenKey);
  }

  static String _cleanUrl(String value) =>
      value.trim().replaceFirst(RegExp(r'/+$'), '');

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('${_cleanUrl(baseUrl)}$path').replace(queryParameters: query);

  Map<String, String> get _headers => {
        'Accept': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      };

  Future<Map<String, dynamic>> login(String username, String password) async {
    final response = await http
        .post(
          _uri('/v1/auth/login'),
          headers: const {'Content-Type': 'application/json', 'Accept': 'application/json'},
          body: jsonEncode({'username': username.trim(), 'password': password}),
        )
        .timeout(const Duration(seconds: 12));
    final body = _decode(response);
    if (response.statusCode != 200) {
      throw ApiException(_message(body, 'No se pudo iniciar sesión.'));
    }
    final accessToken = body['access_token'] as String?;
    final user = body['user'];
    if (accessToken == null || user is! Map) {
      throw ApiException('El servidor respondió con un formato inesperado.');
    }
    token = accessToken;
    await saveSession(baseUrl, accessToken);
    return Map<String, dynamic>.from(user);
  }

  Future<Map<String, dynamic>> me() async {
    final response = await http
        .get(_uri('/v1/auth/me'), headers: _headers)
        .timeout(const Duration(seconds: 12));
    final body = _decode(response);
    if (response.statusCode != 200) {
      throw ApiException(_message(body, 'La sesión venció. Inicia sesión de nuevo.'));
    }
    return body;
  }

  Future<List<Map<String, dynamic>>> orders({String query = ''}) async {
    try {
      final response = await http
          .get(
            _uri('/v1/orders', query.isEmpty ? null : {'q': query}),
            headers: _headers,
          )
          .timeout(const Duration(seconds: 15));
      final body = _decode(response);
      if (response.statusCode != 200) {
        throw ApiException(_message(body, 'No se pudieron cargar las órdenes.'));
      }
      final items = body['items'];
      final orders = items is List
          ? items.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
          : <Map<String, dynamic>>[];
      await (await _offlineStore).cacheOrders(orders);
      return orders;
    } on ApiException {
      // Do not bypass authorization or server-side validation with stale data.
      rethrow;
    } catch (_) {
      final cached = await (await _offlineStore).cachedOrders();
      if (cached.isNotEmpty) {
        final needle = query.trim().toLowerCase();
        if (needle.isEmpty) return cached;
        return cached.where((order) => order.values
            .map((value) => value?.toString() ?? '')
            .join(' ')
            .toLowerCase()
            .contains(needle)).toList();
      }
      rethrow;
    }
  }

  Future<Map<String, dynamic>> orderDetail(int id) async {
    try {
      final response = await http
          .get(_uri('/v1/orders/$id'), headers: _headers)
          .timeout(const Duration(seconds: 12));
      final body = _decode(response);
      if (response.statusCode != 200) {
        throw ApiException(_message(body, 'No se pudo abrir el expediente.'));
      }
      final detail = Map<String, dynamic>.from(body);
      await (await _offlineStore).cacheOrders([detail]);
      return detail;
    } on ApiException {
      // Authorization and application errors must never be hidden by the cache.
      rethrow;
    } catch (_) {
      final cached = await (await _offlineStore).cachedOrder(id);
      if (cached != null) return cached;
      rethrow;
    }
  }

  Future<int> syncPendingMutations() async {
    final store = await _offlineStore;
    final pending = await store.pendingMutations(limit: 100);
    var synced = 0;
    for (final mutation in pending) {
      final eventId = mutation['event_id']?.toString() ?? '';
      try {
        final entityType = mutation['entity_type']?.toString();
        final entityId = int.tryParse(mutation['entity_id']?.toString() ?? '');
        final payload = mutation['payload'] is Map
            ? Map<String, dynamic>.from(mutation['payload'] as Map)
            : <String, dynamic>{};
        if (entityId == null) {
          throw const ApiException('La operación pendiente contiene un expediente inválido.');
        }
        if (entityType == 'service_order_diagnosis') {
          await _sendDiagnosisUpdate(entityId, payload['diagnosis']?.toString() ?? '');
        } else if (entityType == 'service_order_action') {
          await _sendOrderAction(entityId, payload['action']?.toString() ?? '',
              notes: payload['notes']?.toString() ?? '', idempotencyKey: eventId);
        } else {
          throw const ApiException('Tipo de cambio local aún no compatible.');
        }
        await store.markMutationSynced(eventId);
        synced++;
      } on SocketException catch (error) {
        await store.recordMutationFailure(eventId, error.message);
        break;
      } on TimeoutException catch (error) {
        await store.recordMutationFailure(eventId, error.toString());
        break;
      } on http.ClientException catch (error) {
        await store.recordMutationFailure(eventId, error.message);
        break;
      } catch (error) {
        await store.recordMutationFailure(eventId, error.toString());
      }
    }
    return synced;
  }

  Future<Map<String, dynamic>> _sendDiagnosisUpdate(int id, String diagnosis) async {
    final response = await http.patch(
      _uri('/v1/orders/$id/diagnosis'),
      headers: {..._headers, 'Content-Type': 'application/json'},
      body: jsonEncode({'diagnosis': diagnosis}),
    ).timeout(const Duration(seconds: 15));
    final body = _decode(response);
    if (response.statusCode != 200) {
      throw ApiException(_message(body, 'No se pudo actualizar el diagnóstico.'));
    }
    final detail = Map<String, dynamic>.from(body);
    await (await _offlineStore).cacheOrders([detail]);
    return detail;
  }

  Future<Map<String, dynamic>> _sendOrderAction(
      int id, String action, {String notes = '', String? idempotencyKey}) async {
    final response = await http.post(
      _uri('/v1/orders/$id/actions'),
      headers: {
        ..._headers,
        'Content-Type': 'application/json',
        if (idempotencyKey != null) 'Idempotency-Key': idempotencyKey,
      },
      body: jsonEncode({'action': action, 'notes': notes}),
    ).timeout(const Duration(seconds: 15));
    final body = _decode(response);
    if (response.statusCode != 200) {
      throw ApiException(_message(body, 'No se pudo actualizar el estado.'));
    }
    final detail = Map<String, dynamic>.from(body);
    await (await _offlineStore).cacheOrders([detail]);
    return detail;
  }

  Future<Map<String, dynamic>> updateDiagnosis(int id, String diagnosis) async {
    try {
      return await _sendDiagnosisUpdate(id, diagnosis);
    } on SocketException catch (error) {
      await (await _offlineStore).queueMutation(entityType: 'service_order_diagnosis', entityId: '$id', operation: 'upsert', payload: {'diagnosis': diagnosis});
      throw ApiException('Diagnóstico guardado en la cola local. Se enviará al recuperar conexión. (' + error.message + ')');
    } on TimeoutException {
      await (await _offlineStore).queueMutation(entityType: 'service_order_diagnosis', entityId: '$id', operation: 'upsert', payload: {'diagnosis': diagnosis});
      throw const ApiException('Diagnóstico guardado localmente. Se enviará al recuperar conexión.');
    } on http.ClientException {
      await (await _offlineStore).queueMutation(entityType: 'service_order_diagnosis', entityId: '$id', operation: 'upsert', payload: {'diagnosis': diagnosis});
      throw const ApiException('Diagnóstico guardado localmente. Se enviará al recuperar conexión.');
    }
  }

  Future<Map<String, dynamic>> performOrderAction(int id, String action, {String notes = ''}) async {
    try {
      return await _sendOrderAction(id, action, notes: notes);
    } on SocketException {
      await (await _offlineStore).queueMutation(entityType: 'service_order_action', entityId: '$id', operation: 'upsert', payload: {'action': action, 'notes': notes});
      throw const ApiException('Acción guardada en la cola local. Se enviará al recuperar conexión.');
    } on TimeoutException {
      await (await _offlineStore).queueMutation(entityType: 'service_order_action', entityId: '$id', operation: 'upsert', payload: {'action': action, 'notes': notes});
      throw const ApiException('Acción guardada localmente. Se enviará al recuperar conexión.');
    } on http.ClientException {
      await (await _offlineStore).queueMutation(entityType: 'service_order_action', entityId: '$id', operation: 'upsert', payload: {'action': action, 'notes': notes});
      throw const ApiException('Acción guardada localmente. Se enviará al recuperar conexión.');
    }
  }

  Future<List<Map<String, dynamic>>> evidence(int id) async {
    final response = await http
        .get(_uri('/v1/orders/$id/evidence'), headers: _headers)
        .timeout(const Duration(seconds: 12));
    final body = _decode(response);
    if (response.statusCode != 200) {
      throw ApiException(_message(body, 'No se pudo cargar la evidencia.'));
    }
    final items = body['items'];
    if (items is! List) return [];
    return items.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList();
  }

  static Map<String, dynamic> _decode(http.Response response) {
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      if (decoded is Map) return Map<String, dynamic>.from(decoded);
      return {};
    } on FormatException {
      return {};
    }
  }

  static String _message(Map<String, dynamic> body, String fallback) =>
      body['detail']?.toString() ?? fallback;
}

class ApiException implements Exception {
  const ApiException(this.message);
  final String message;
  @override
  String toString() => message;
}

class SessionGate extends StatefulWidget {
  const SessionGate({super.key});

  @override
  State<SessionGate> createState() => _SessionGateState();
}

class _SessionGateState extends State<SessionGate> {
  bool _loading = true;
  MobileApi? _api;
  Map<String, dynamic>? _user;

  @override
  void initState() {
    super.initState();
    _restoreSession();
  }

  Future<void> _restoreSession() async {
    try {
      final token = await MobileApi.savedToken();
      final url = await MobileApi.savedUrl();
      if (token != null && url != null && url.isNotEmpty) {
        final api = MobileApi(url, token: token);
        final user = await api.me();
        if (mounted) setState(() { _api = api; _user = user; });
      }
    } catch (_) {
      await MobileApi.clearSession();
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _onLogin(MobileApi api, Map<String, dynamic> user) {
    setState(() { _api = api; _user = user; });
  }

  Future<void> _logout() async {
    await MobileApi.clearSession();
    if (mounted) setState(() { _api = null; _user = null; });
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator(color: purple)));
    }
    if (_api != null && _user != null) {
      return MobileShell(api: _api!, user: _user!, onLogout: _logout);
    }
    return LoginScreen(onLogin: _onLogin);
  }
}

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.onLogin});
  final void Function(MobileApi, Map<String, dynamic>) onLogin;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _url = TextEditingController();
  final _username = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  bool _discovering = false;
  bool _showManualConnection = false;
  bool _hidePassword = true;
  String? _error;
  String _connectionStatus = 'Buscando tu equipo automáticamente…';

  @override
  void initState() {
    super.initState();
    _prepareConnection();
  }

  Future<void> _prepareConnection() async {
    final saved = await MobileApi.savedUrl();
    if (!mounted) return;
    if (saved != null && saved.isNotEmpty) {
      _url.text = saved;
      final reachable = await _checkServer(saved);
      if (reachable) {
        if (mounted) setState(() => _connectionStatus = 'Equipo encontrado');
        return;
      }
    }
    await _discover(silent: true);
  }

  Future<bool> _checkServer(String url) async {
    try {
      final response = await http.get(Uri.parse('${url.replaceFirst(RegExp(r'/+

  @override
  void dispose() {
    _url.dispose();
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _discover({bool silent = false}) async {
    if (mounted) {
      setState(() {
        _discovering = true;
        if (!silent) _error = null;
        _connectionStatus = 'Buscando tu equipo en la red…';
      });
    }
    final url = await MobileApi.discoverServer();
    if (!mounted) return;
    setState(() {
      _discovering = false;
      if (url != null) {
        _url.text = url;
        _connectionStatus = 'Equipo encontrado y listo para iniciar sesión';
      } else {
        _connectionStatus = 'No se encontró automáticamente el equipo';
        if (!silent) {
          _error = 'No encontré el equipo. Verifica que ambos dispositivos estén en la misma Wi-Fi. Puedes usar la conexión manual como alternativa.';
        }
      }
    });
  }

  Future<void> _submit() async {
    FocusScope.of(context).unfocus();
    if (_username.text.trim().isEmpty || _password.text.isEmpty) {
      setState(() => _error = 'Escribe tu usuario y contraseña.');
      return;
    }
    setState(() { _busy = true; _error = null; });
    try {
      var serverUrl = _url.text.trim();
      if (serverUrl.isEmpty || !await _checkServer(serverUrl)) {
        final discovered = await MobileApi.discoverServer();
        if (discovered != null) {
          serverUrl = discovered;
          _url.text = discovered;
          _connectionStatus = 'Equipo encontrado';
        }
      }
      if (serverUrl.isEmpty || !await _checkServer(serverUrl)) {
        throw const ApiException('No pude encontrar el servidor del taller. Comprueba que tu PC esté encendida y conectada a la misma Wi-Fi, o abre “Conexión manual”.');
      }
      final api = MobileApi(serverUrl);
      final user = await api.login(_username.text, _password.text);
      widget.onLogin(api, user);
    } catch (error) {
      setState(() => _error = error is ApiException
          ? error.message
          : 'No se pudo conectar. Revisa la dirección y que el servidor esté encendido.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 20, 24, 28),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: 12),
                  Center(
                    child: Container(
                      width: 78,
                      height: 78,
                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          colors: [Color(0xFF8768CF), purple],
                          begin: Alignment.topLeft,
                          end: Alignment.bottomRight,
                        ),
                        borderRadius: BorderRadius.circular(26),
                        boxShadow: const [BoxShadow(color: Color(0x2C6C4AB6), blurRadius: 26, offset: Offset(0, 12))],
                      ),
                      child: const Icon(Icons.handyman_rounded, color: Colors.white, size: 38),
                    ),
                  ),
                  const SizedBox(height: 22),
                  const Text('eShokFix', textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 30, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.8)),
                  const SizedBox(height: 7),
                  const Text('Tu taller, contigo.', textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 15, color: muted)),
                  const SizedBox(height: 34),
                  const Text('Bienvenido de vuelta', style: TextStyle(fontSize: 23, fontWeight: FontWeight.w700, color: ink)),
                  const SizedBox(height: 7),
                  const Text('Inicia sesión para consultar tus órdenes y expedientes.',
                    style: TextStyle(fontSize: 14, color: muted, height: 1.4)),
                  const SizedBox(height: 24),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      if (_discovering)
                        const SizedBox(width: 14, height: 14,
                          child: CircularProgressIndicator(strokeWidth: 2, color: purple)),
                      if (_discovering) const SizedBox(width: 9),
                      Flexible(
                        child: Text(_connectionStatus,
                          textAlign: TextAlign.center,
                          style: const TextStyle(fontSize: 12, color: muted)),
                      ),
                    ],
                  ),
                  const SizedBox(height: 22),
                  const FieldLabel('Usuario'),
                  TextField(
                    controller: _username,
                    textInputAction: TextInputAction.next,
                    autocorrect: false,
                    decoration: const InputDecoration(prefixIcon: Icon(Icons.person_outline), hintText: 'Tu usuario'),
                  ),
                  const SizedBox(height: 16),
                  const FieldLabel('Contraseña'),
                  TextField(
                    controller: _password,
                    obscureText: _hidePassword,
                    onSubmitted: (_) => _submit(),
                    decoration: InputDecoration(
                      prefixIcon: const Icon(Icons.lock_outline),
                      hintText: 'Tu contraseña',
                      suffixIcon: IconButton(
                        onPressed: () => setState(() => _hidePassword = !_hidePassword),
                        icon: Icon(_hidePassword ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                      ),
                    ),
                  ),
                  if (_error != null) ...[
                    const SizedBox(height: 14),
                    InlineNotice(message: _error!, isError: true),
                  ],
                  const SizedBox(height: 22),
                  FilledButton(
                    onPressed: _busy ? null : _submit,
                    style: FilledButton.styleFrom(
                      minimumSize: const Size.fromHeight(54),
                      backgroundColor: purple,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                    ),
                    child: _busy
                        ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Text('Iniciar sesión', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                  ),
                  const SizedBox(height: 18),
                  Center(
                    child: TextButton.icon(
                      onPressed: (_busy || _discovering) ? null : () {
                        setState(() => _showManualConnection = !_showManualConnection);
                      },
                      icon: Icon(_showManualConnection ? Icons.expand_less : Icons.tune_rounded),
                      label: Text(_showManualConnection
                          ? 'Ocultar conexión manual'
                          : 'Problemas para conectar? Conexión manual'),
                      style: TextButton.styleFrom(foregroundColor: muted),
                    ),
                  ),
                  if (_showManualConnection) ...[
                    const SizedBox(height: 6),
                    const FieldLabel('Dirección del servidor'),
                    TextField(
                      controller: _url,
                      keyboardType: TextInputType.url,
                      decoration: const InputDecoration(
                        prefixIcon: Icon(Icons.dns_outlined),
                        hintText: 'http://IP-DE-TU-PC:8765',
                      ),
                    ),
                    const SizedBox(height: 8),
                    OutlinedButton.icon(
                      onPressed: (_busy || _discovering) ? null : () => _discover(),
                      icon: _discovering
                          ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.wifi_find_rounded),
                      label: Text(_discovering ? 'Buscando equipo...' : 'Buscar PC en mi red'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: purple,
                        minimumSize: const Size.fromHeight(46),
                        side: const BorderSide(color: purpleLight),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                      ),
                    ),
                  ],
                  const SizedBox(height: 8),
                  const Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.shield_outlined, size: 18, color: purple),
                      SizedBox(width: 9),
                      Expanded(child: Text('Tu sesión se guarda de forma segura en este dispositivo. La conexión manual queda disponible como alternativa.',
                        style: TextStyle(fontSize: 12, color: muted, height: 1.45))),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class MobileShell extends StatefulWidget {
  const MobileShell({super.key, required this.api, required this.user, required this.onLogout});
  final MobileApi api;
  final Map<String, dynamic> user;
  final Future<void> Function() onLogout;

  @override
  State<MobileShell> createState() => _MobileShellState();
}

class _MobileShellState extends State<MobileShell> with WidgetsBindingObserver {
  int _index = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _retryPendingOnResume();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _retryPendingOnResume();
  }

  Future<void> _retryPendingOnResume() async {
    try {
      await widget.api.syncPendingMutations();
    } catch (_) {
      // The durable queue remains available for the next resume or manual retry.
    }
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      HomeTab(api: widget.api, user: widget.user, onOrders: () => setState(() => _index = 1)),
      OrdersTab(api: widget.api),
      ProfileTab(api: widget.api, user: widget.user, baseUrl: widget.api.baseUrl, onLogout: widget.onLogout),
    ];
    return Scaffold(
      body: SafeArea(child: IndexedStack(index: _index, children: pages)),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (value) => setState(() => _index = value),
        backgroundColor: Colors.white,
        indicatorColor: const Color(0xFFECE4FA),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.grid_view_rounded), selectedIcon: Icon(Icons.grid_view_rounded), label: 'Inicio'),
          NavigationDestination(icon: Icon(Icons.receipt_long_outlined), selectedIcon: Icon(Icons.receipt_long_rounded), label: 'Órdenes'),
          NavigationDestination(icon: Icon(Icons.person_outline_rounded), selectedIcon: Icon(Icons.person_rounded), label: 'Cuenta'),
        ],
      ),
    );
  }
}

class HomeTab extends StatefulWidget {
  const HomeTab({super.key, required this.api, required this.user, required this.onOrders});
  final MobileApi api;
  final Map<String, dynamic> user;
  final VoidCallback onOrders;

  @override
  State<HomeTab> createState() => _HomeTabState();
}

class _HomeTabState extends State<HomeTab> {
  late Future<List<Map<String, dynamic>>> _orders;

  @override
  void initState() {
    super.initState();
    _orders = widget.api.orders();
  }

  Future<void> _refresh() async {
    final future = widget.api.orders();
    setState(() => _orders = future);
    await future;
  }

  @override
  Widget build(BuildContext context) {
    final username = widget.user['username']?.toString() ?? 'equipo';
    return RefreshIndicator(
      color: purple,
      onRefresh: _refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 18, 20, 28),
        children: [
          Row(
            children: [
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('ESHKFIX · TALLER', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: purple, letterSpacing: 1.3)),
                const SizedBox(height: 5),
                Text('Hola, $username 👋', style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.7)),
              ])),
              Container(
                width: 46, height: 46,
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), border: Border.all(color: borderColor)),
                child: const Icon(Icons.notifications_none_rounded, color: ink),
              ),
            ],
          ),
          const SizedBox(height: 22),
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: const LinearGradient(colors: [Color(0xFF7956C5), Color(0xFF57379C)], begin: Alignment.topLeft, end: Alignment.bottomRight),
              borderRadius: BorderRadius.circular(24),
              boxShadow: const [BoxShadow(color: Color(0x246C4AB6), blurRadius: 22, offset: Offset(0, 10))],
            ),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Row(children: [
                Icon(Icons.bolt_rounded, color: Color(0xFFE6D9FF), size: 19),
                SizedBox(width: 7),
                Text('PANEL DE OPERACIONES', style: TextStyle(fontSize: 10, color: Color(0xFFE6D9FF), fontWeight: FontWeight.w800, letterSpacing: 1.1)),
              ]),
              const SizedBox(height: 17),
              const Text('Todo tu taller.\nEn la palma de tu mano.', style: TextStyle(fontSize: 23, height: 1.15, fontWeight: FontWeight.w800, color: Colors.white, letterSpacing: -0.4)),
              const SizedBox(height: 12),
              const Text('Consulta órdenes y mantente al día desde donde estés.', style: TextStyle(fontSize: 13, color: Color(0xFFE9E2F8), height: 1.4)),
              const SizedBox(height: 18),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: widget.onOrders,
                  style: TextButton.styleFrom(backgroundColor: Colors.white, foregroundColor: purple, padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 11)),
                  icon: const Icon(Icons.arrow_forward_rounded, size: 18),
                  label: const Text('Ver órdenes', style: TextStyle(fontWeight: FontWeight.w800)),
                ),
              ),
            ]),
          ),
          const SizedBox(height: 26),
          const SectionHeading(title: 'Resumen', subtitle: 'Actividad de tus expedientes'),
          const SizedBox(height: 13),
          FutureBuilder<List<Map<String, dynamic>>>(
            future: _orders,
            builder: (context, snapshot) {
              if (snapshot.hasError) return InlineNotice(message: _errorText(snapshot.error), isError: true);
              if (!snapshot.hasData) return const Center(child: Padding(padding: EdgeInsets.all(20), child: CircularProgressIndicator(color: purple)));
              final orders = snapshot.data!;
              final active = orders.where((o) => !['ENTREGADO', 'CANCELADO'].contains(o['status'])).length;
              final ready = orders.where((o) => o['status'] == 'LISTO').length;
              return Row(children: [
                Expanded(child: MetricCard(label: 'Órdenes activas', value: '$active', icon: Icons.handyman_outlined, tint: const Color(0xFFEDE6FC))),
                const SizedBox(width: 11),
                Expanded(child: MetricCard(label: 'Listas para entregar', value: '$ready', icon: Icons.task_alt_rounded, tint: const Color(0xFFE0F5ED))),
              ]);
            },
          ),
          const SizedBox(height: 26),
          SectionHeading(title: 'Órdenes recientes', subtitle: 'Tus últimos movimientos', actionLabel: 'Ver todas', onAction: widget.onOrders),
          const SizedBox(height: 12),
          FutureBuilder<List<Map<String, dynamic>>>(
            future: _orders,
            builder: (context, snapshot) {
              if (snapshot.hasError) return const EmptyCard(icon: Icons.cloud_off_outlined, title: 'Sin conexión', subtitle: 'Desliza hacia abajo para intentar de nuevo.');
              if (!snapshot.hasData) return const LinearProgressIndicator(color: purple);
              final orders = snapshot.data!.take(4).toList();
              if (orders.isEmpty) return const EmptyCard(icon: Icons.inbox_outlined, title: 'Todavía no hay órdenes', subtitle: 'Cuando el servidor tenga expedientes, aparecerán aquí.');
              return Column(children: orders.map((order) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: OrderTile(order: order, onTap: () => _openOrder(order)),
              )).toList());
            },
          ),
        ],
      ),
    );
  }

  void _openOrder(Map<String, dynamic> order) {
    Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => OrderDetailScreen(api: widget.api, orderId: order['id'] as int),
    ));
  }
}

class OrdersTab extends StatefulWidget {
  const OrdersTab({super.key, required this.api});
  final MobileApi api;

  @override
  State<OrdersTab> createState() => _OrdersTabState();
}

class _OrdersTabState extends State<OrdersTab> {
  final _search = TextEditingController();
  late Future<List<Map<String, dynamic>>> _orders;

  @override
  void initState() {
    super.initState();
    _orders = widget.api.orders();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _load() {
    setState(() => _orders = widget.api.orders(query: _search.text.trim()));
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('Órdenes', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.8)),
            const SizedBox(height: 5),
            const Text('Busca folio, cliente o servicio.', style: TextStyle(color: muted, fontSize: 14)),
            const SizedBox(height: 17),
            TextField(
              controller: _search,
              onSubmitted: (_) => _load(),
              decoration: InputDecoration(
                hintText: 'Ej. ORD-00025 o pantalla',
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: IconButton(onPressed: _load, icon: const Icon(Icons.arrow_forward_rounded)),
              ),
            ),
          ]),
        ),
        Expanded(
          child: FutureBuilder<List<Map<String, dynamic>>>(
            future: _orders,
            builder: (context, snapshot) {
              if (snapshot.hasError) return Center(child: Padding(
                padding: const EdgeInsets.all(24),
                child: EmptyCard(icon: Icons.cloud_off_outlined, title: 'No se pudo conectar', subtitle: _errorText(snapshot.error), actionLabel: 'Reintentar', onAction: _load),
              ));
              if (!snapshot.hasData) return const Center(child: CircularProgressIndicator(color: purple));
              final orders = snapshot.data!;
              if (orders.isEmpty) return const Center(child: Padding(
                padding: EdgeInsets.all(24),
                child: EmptyCard(icon: Icons.search_off_rounded, title: 'No encontramos órdenes', subtitle: 'Prueba con otro folio, nombre o descripción.'),
              ));
              return RefreshIndicator(
                color: purple,
                onRefresh: () async => _load(),
                child: ListView.separated(
                  padding: const EdgeInsets.fromLTRB(20, 2, 20, 24),
                  itemCount: orders.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 10),
                  itemBuilder: (context, index) => OrderTile(
                    order: orders[index],
                    onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                      builder: (_) => OrderDetailScreen(api: widget.api, orderId: orders[index]['id'] as int),
                    )),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}

class OrderDetailScreen extends StatefulWidget {
  const OrderDetailScreen({super.key, required this.api, required this.orderId});
  final MobileApi api;
  final int orderId;

  @override
  State<OrderDetailScreen> createState() => _OrderDetailScreenState();
}

class _OrderDetailScreenState extends State<OrderDetailScreen> {
  late Future<Map<String, dynamic>> _detail;
  late Future<List<Map<String, dynamic>>> _evidence;

  @override
  void initState() {
    super.initState();
    _detail = widget.api.orderDetail(widget.orderId);
    _evidence = widget.api.evidence(widget.orderId);
  }

  Future<void> _editDiagnosis(Map<String, dynamic> order) async {
    final controller = TextEditingController(text: order['diagnosis']?.toString() ?? '');
    final diagnosis = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Editar diagnóstico'),
        content: TextField(
          controller: controller,
          autofocus: true,
          maxLines: 5,
          maxLength: 10000,
          decoration: const InputDecoration(hintText: 'Describe el diagnóstico técnico'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Cancelar')),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, controller.text.trim()),
            child: const Text('Guardar'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (diagnosis == null || diagnosis.trim().isEmpty || !mounted) return;
    try {
      final updated = await widget.api.updateDiagnosis(widget.orderId, diagnosis.trim());
      if (!mounted) return;
      setState(() => _detail = Future.value(updated));
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Diagnóstico actualizado en eShokFix.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(_errorText(error))),
      );
    }
  }

  Future<void> _applyAction(String action) async {
    try {
      final updated = await widget.api.performOrderAction(widget.orderId, action);
      if (!mounted) return;
      setState(() => _detail = Future.value(updated));
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Expediente actualizado en eShokFix.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(_errorText(error))),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(onPressed: () => Navigator.of(context).pop(), icon: const Icon(Icons.arrow_back_rounded)),
        title: const Text('Detalle del expediente', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
      ),
      body: FutureBuilder<Map<String, dynamic>>(
        future: _detail,
        builder: (context, snapshot) {
          if (snapshot.hasError) return Center(child: Padding(
            padding: const EdgeInsets.all(24),
            child: EmptyCard(icon: Icons.error_outline_rounded, title: 'No se pudo abrir', subtitle: _errorText(snapshot.error), actionLabel: 'Reintentar', onAction: () => setState(() => _detail = widget.api.orderDetail(widget.orderId))),
          ));
          if (!snapshot.hasData) return const Center(child: CircularProgressIndicator(color: purple));
          final order = snapshot.data!;
          final client = order['client'] is Map ? Map<String, dynamic>.from(order['client'] as Map) : <String, dynamic>{};
          final device = order['device'] is Map ? Map<String, dynamic>.from(order['device'] as Map) : <String, dynamic>{};
          return ListView(
            padding: const EdgeInsets.fromLTRB(20, 8, 20, 30),
            children: [
              Container(
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(colors: [Color(0xFF7654C2), Color(0xFF55369A)], begin: Alignment.topLeft, end: Alignment.bottomRight),
                  borderRadius: BorderRadius.circular(24),
                ),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [
                    const Icon(Icons.confirmation_number_outlined, color: Color(0xFFE2D7FF), size: 18),
                    const SizedBox(width: 8),
                    Expanded(child: Text(order['folio']?.toString() ?? 'Expediente', style: const TextStyle(color: Color(0xFFE2D7FF), fontWeight: FontWeight.w800, letterSpacing: 0.5))),
                    StatusBadge(status: order['status']?.toString() ?? ''),
                  ]),
                  const SizedBox(height: 17),
                  Text(order['failure_description']?.toString().isNotEmpty == true ? order['failure_description'].toString() : 'Sin descripción del servicio',
                    style: const TextStyle(color: Colors.white, fontSize: 23, fontWeight: FontWeight.w800, height: 1.18)),
                  const SizedBox(height: 14),
                  Row(children: [
                    const Icon(Icons.person_outline, color: Color(0xFFD9CFFC), size: 18),
                    const SizedBox(width: 7),
                    Expanded(child: Text(client['name']?.toString() ?? order['client_name']?.toString() ?? 'Cliente', style: const TextStyle(color: Colors.white, fontSize: 14))),
                  ]),
                  const SizedBox(height: 8),
                  Row(children: [
                    const Icon(Icons.phone_iphone_rounded, color: Color(0xFFD9CFFC), size: 18),
                    const SizedBox(width: 7),
                    Expanded(child: Text('${device['brand'] ?? ''} ${device['model'] ?? ''}'.trim(), style: const TextStyle(color: Colors.white, fontSize: 14))),
                  ]),
                ]),
              ),
              const SizedBox(height: 24),
              Row(
                children: [
                  const Expanded(child: SectionHeading(title: 'Información técnica', subtitle: 'Datos registrados en el taller')),
                  IconButton(
                    tooltip: 'Editar diagnóstico',
                    onPressed: () => _editDiagnosis(order),
                    icon: const Icon(Icons.edit_note_rounded, color: purple),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              DetailInfoCard(children: [
                DetailLine(icon: Icons.search_rounded, label: 'Diagnóstico', value: _emptyAsDash(order['diagnosis'])),
                DetailLine(icon: Icons.person_pin_outlined, label: 'Técnico', value: _emptyAsDash(order['technician'])),
                DetailLine(icon: Icons.event_available_outlined, label: 'Recepción', value: _formatDate(order['received_at'])),
                DetailLine(icon: Icons.event_outlined, label: 'Entrega estimada', value: _formatDate(order['estimated_delivery_at'])),
                if ((order['notes']?.toString() ?? '').trim().isNotEmpty)
                  DetailLine(icon: Icons.notes_rounded, label: 'Notas', value: order['notes'].toString()),
              ]),
              const SizedBox(height: 20),
              const SectionHeading(title: 'Acciones del expediente', subtitle: 'Los cambios se aplican en el eShokFix del taller'),
              const SizedBox(height: 12),
              _OrderActionsPanel(
                status: order['status']?.toString() ?? '',
                onAction: (action) => _applyAction(action),
              ),
              const SizedBox(height: 24),
              const SectionHeading(title: 'Evidencia', subtitle: 'Archivos asociados al expediente'),
              const SizedBox(height: 12),
              FutureBuilder<List<Map<String, dynamic>>>(
                future: _evidence,
                builder: (context, evidenceSnapshot) {
                  if (evidenceSnapshot.hasError) return InlineNotice(message: _errorText(evidenceSnapshot.error), isError: true);
                  if (!evidenceSnapshot.hasData) return const Padding(padding: EdgeInsets.all(16), child: Center(child: CircularProgressIndicator(color: purple)));
                  final items = evidenceSnapshot.data!;
                  if (items.isEmpty) return const EmptyCard(icon: Icons.photo_library_outlined, title: 'Sin evidencia registrada', subtitle: 'Las fotos y archivos de este expediente aparecerán aquí.');
                  return Column(children: items.map((item) => EvidenceTile(item: item)).toList());
                },
              ),
              const SizedBox(height: 18),
              const InlineNotice(message: 'Los cambios se aplican al recuperar conexión. Si no hay red, se guardan como pendientes para reintento.', isError: false),
            ],
          );
        },
      ),
    );
  }
}


class _OrderActionsPanel extends StatelessWidget {
  const _OrderActionsPanel({required this.status, required this.onAction});

  final String status;
  final ValueChanged<String> onAction;

  List<String> get _actions {
    switch (status.trim().toUpperCase()) {
      case 'REGISTRADO':
      case 'RECIBIDO':
        return ['INICIAR DIAGNÓSTICO', 'CANCELAR'];
      case 'DIAGNÓSTICO':
        return ['INICIAR REPARACIÓN', 'SOLICITAR AUTORIZACIÓN', 'CANCELAR'];
      case 'ESPERANDO AUTORIZACIÓN':
        return ['INICIAR REPARACIÓN', 'CANCELAR'];
      case 'EN REPARACIÓN':
        return ['MARCAR LISTO', 'CANCELAR'];
      case 'LISTO':
        return ['INICIAR REPARACIÓN', 'CANCELAR'];
      case 'ENTREGADO':
        return ['REGRESAR A LISTO'];
      default:
        return [];
    }
  }

  @override
  Widget build(BuildContext context) {
    final actions = _actions;
    if (actions.isEmpty) {
      return const EmptyCard(
        icon: Icons.lock_outline_rounded,
        title: 'Sin acciones disponibles',
        subtitle: 'Este estado no tiene transiciones operativas disponibles.',
      );
    }
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: borderColor),
        borderRadius: BorderRadius.circular(18),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: actions.map((action) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: OutlinedButton.icon(
            onPressed: () => onAction(action),
            icon: Icon(action == 'CANCELAR' ? Icons.cancel_outlined : Icons.arrow_forward_rounded),
            label: Text(action),
            style: OutlinedButton.styleFrom(
              foregroundColor: action == 'CANCELAR' ? const Color(0xFFB42318) : purple,
              side: BorderSide(color: action == 'CANCELAR' ? const Color(0xFFF2C6C3) : purpleLight),
              minimumSize: const Size.fromHeight(46),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(13)),
            ),
          ),
        )).toList(),
      ),
    );
  }
}

class ProfileTab extends StatefulWidget {
  const ProfileTab({super.key, required this.api, required this.user, required this.baseUrl, required this.onLogout});
  final MobileApi api;
  final Map<String, dynamic> user;
  final String baseUrl;
  final Future<void> Function() onLogout;

  @override
  State<ProfileTab> createState() => _ProfileTabState();
}

class _ProfileTabState extends State<ProfileTab> {
  bool _syncing = false;

  Future<void> _syncPending() async {
    setState(() => _syncing = true);
    try {
      final count = await widget.api.syncPendingMutations();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(count == 0 ? 'No se sincronizaron cambios. Revisa si hay operaciones pendientes o errores de permisos.' : 'Se sincronizaron $count cambio(s) con eShokFix.')));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_errorText(error))));
    } finally {
      if (mounted) setState(() => _syncing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 22, 20, 28),
      children: [
        const Text('Cuenta', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.8)),
        const SizedBox(height: 6),
        const Text('Tu sesión y conexión.', style: TextStyle(color: muted, fontSize: 14)),
        const SizedBox(height: 24),
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(22), border: Border.all(color: borderColor)),
          child: Row(children: [
            Container(width: 54, height: 54, decoration: BoxDecoration(color: const Color(0xFFECE4FA), borderRadius: BorderRadius.circular(18)),
              child: const Icon(Icons.person_rounded, color: purple, size: 28)),
            const SizedBox(width: 14),
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(widget.user['username']?.toString() ?? 'Usuario', style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: ink)),
              const SizedBox(height: 4),
              Text(widget.user['role']?.toString() ?? 'USER', style: const TextStyle(color: purple, fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 0.8)),
            ])),
            const Icon(Icons.verified_user_outlined, color: Color(0xFF369B7A)),
          ]),
        ),
        const SizedBox(height: 14),
        Container(
          padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('SERVIDOR CONECTADO', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: muted, letterSpacing: 1)),
            const SizedBox(height: 9),
            Row(children: [
              const Icon(Icons.dns_outlined, color: purple, size: 20),
              const SizedBox(width: 10),
              Expanded(child: Text(widget.baseUrl, style: const TextStyle(fontSize: 13, color: ink, fontWeight: FontWeight.w600))),
            ]),
          ]),
        ),
        const SizedBox(height: 18),
        FilledButton.icon(
          onPressed: _syncing ? null : _syncPending,
          icon: _syncing ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.sync_rounded),
          label: Text(_syncing ? 'Sincronizando cambios...' : 'Sincronizar cambios pendientes'),
          style: FilledButton.styleFrom(backgroundColor: purple, minimumSize: const Size.fromHeight(50), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(15))),
        ),
        const SizedBox(height: 24),
        OutlinedButton.icon(
          onPressed: () async {
            final confirm = await showDialog<bool>(
              context: context,
              builder: (context) => AlertDialog(
                title: const Text('Cerrar sesión'),
                content: const Text('Se eliminará la sesión guardada en este dispositivo.'),
                actions: [
                  TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancelar')),
                  FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Cerrar sesión')),
                ],
              ),
            );
            if (confirm == true) await widget.onLogout();
          },
          icon: const Icon(Icons.logout_rounded),
          label: const Text('Cerrar sesión'),
          style: OutlinedButton.styleFrom(foregroundColor: const Color(0xFFB13D59), minimumSize: const Size.fromHeight(52), side: const BorderSide(color: Color(0xFFF0CBD4)), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16))),
        ),
        const SizedBox(height: 24),
        const Center(child: Text('eShokFix Mobile · Primera versión', style: TextStyle(fontSize: 12, color: muted))),
      ],
    );
  }
}

class SectionHeading extends StatelessWidget {
  const SectionHeading({super.key, required this.title, required this.subtitle, this.actionLabel, this.onAction});
  final String title;
  final String subtitle;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
      Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.35)),
        const SizedBox(height: 4),
        Text(subtitle, style: const TextStyle(fontSize: 12, color: muted)),
      ])),
      if (actionLabel != null)
        TextButton(onPressed: onAction, style: TextButton.styleFrom(foregroundColor: purple, padding: EdgeInsets.zero), child: Text(actionLabel!, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12))),
    ]);
  }
}

class MetricCard extends StatelessWidget {
  const MetricCard({super.key, required this.label, required this.value, required this.icon, required this.tint});
  final String label;
  final String value;
  final IconData icon;
  final Color tint;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Container(width: 38, height: 38, decoration: BoxDecoration(color: tint, borderRadius: BorderRadius.circular(13)), child: Icon(icon, color: purple, size: 20)),
        const SizedBox(height: 15),
        Text(value, style: const TextStyle(fontSize: 27, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.7)),
        const SizedBox(height: 4),
        Text(label, style: const TextStyle(fontSize: 12, color: muted, height: 1.25)),
      ]),
    );
  }
}

class OrderTile extends StatelessWidget {
  const OrderTile({super.key, required this.order, required this.onTap});
  final Map<String, dynamic> order;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final folio = order['folio']?.toString() ?? 'Sin folio';
    final description = order['failure_description']?.toString() ?? '';
    final client = order['client_name']?.toString() ?? 'Cliente';
    final status = order['status']?.toString() ?? '';
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(19),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(19),
        child: Container(
          padding: const EdgeInsets.all(15),
          decoration: BoxDecoration(borderRadius: BorderRadius.circular(19), border: Border.all(color: borderColor)),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Container(width: 44, height: 44, decoration: BoxDecoration(color: const Color(0xFFF0EAFB), borderRadius: BorderRadius.circular(14)), child: const Icon(Icons.phone_iphone_rounded, color: purple, size: 23)),
            const SizedBox(width: 12),
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Expanded(child: Text(folio, style: const TextStyle(fontSize: 12, color: purple, fontWeight: FontWeight.w800, letterSpacing: 0.3))),
                StatusBadge(status: status),
              ]),
              const SizedBox(height: 6),
              Text(description.isEmpty ? 'Servicio sin descripción' : description, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 14, color: ink, fontWeight: FontWeight.w700, height: 1.3)),
              const SizedBox(height: 6),
              Text(client, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: muted)),
            ])),
            const SizedBox(width: 5),
            const Icon(Icons.chevron_right_rounded, color: Color(0xFFAAA4BA)),
          ]),
        ),
      ),
    );
  }
}

class StatusBadge extends StatelessWidget {
  const StatusBadge({super.key, required this.status});
  final String status;

  @override
  Widget build(BuildContext context) {
    final normalized = status.toUpperCase();
    final Color foreground;
    final Color background;
    if (normalized == 'LISTO' || normalized == 'ENTREGADO') {
      foreground = const Color(0xFF267A60);
      background = const Color(0xFFE1F5EC);
    } else if (normalized.contains('CANCEL')) {
      foreground = const Color(0xFFAD3B53);
      background = const Color(0xFFFBE8EC);
    } else if (normalized.contains('REPARACIÓN')) {
      foreground = const Color(0xFF7250B6);
      background = const Color(0xFFEFE8FC);
    } else {
      foreground = const Color(0xFF8C641D);
      background = const Color(0xFFFFF3D9);
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
      decoration: BoxDecoration(color: background, borderRadius: BorderRadius.circular(9)),
      child: Text(status, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(color: foreground, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 0.15)),
    );
  }
}

class DetailInfoCard extends StatelessWidget {
  const DetailInfoCard({super.key, required this.children});
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
      child: Column(children: [
        for (var i = 0; i < children.length; i++) ...[
          if (i > 0) const Divider(height: 1, color: borderColor),
          children[i],
        ],
      ]),
    );
  }
}

class DetailLine extends StatelessWidget {
  const DetailLine({super.key, required this.icon, required this.label, required this.value});
  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 14),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, color: purple, size: 19),
        const SizedBox(width: 11),
        SizedBox(width: 108, child: Text(label, style: const TextStyle(fontSize: 12, color: muted))),
        Expanded(child: Text(value, style: const TextStyle(fontSize: 13, color: ink, fontWeight: FontWeight.w600, height: 1.35))),
      ]),
    );
  }
}

class EvidenceTile extends StatelessWidget {
  const EvidenceTile({super.key, required this.item});
  final Map<String, dynamic> item;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 9),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(17), border: Border.all(color: borderColor)),
      child: Row(children: [
        Container(width: 42, height: 42, decoration: BoxDecoration(color: const Color(0xFFEDE6FB), borderRadius: BorderRadius.circular(13)), child: const Icon(Icons.attach_file_rounded, color: purple)),
        const SizedBox(width: 12),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(item['file_name']?.toString() ?? 'Archivo adjunto', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: ink, fontSize: 13, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          Text(item['description']?.toString().isNotEmpty == true ? item['description'].toString() : item['evidence_type']?.toString() ?? 'Evidencia',
            maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(color: muted, fontSize: 11)),
        ])),
      ]),
    );
  }
}

class EmptyCard extends StatelessWidget {
  const EmptyCard({super.key, required this.icon, required this.title, required this.subtitle, this.actionLabel, this.onAction});
  final IconData icon;
  final String title;
  final String subtitle;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 25),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
      child: Column(children: [
        Container(width: 50, height: 50, decoration: BoxDecoration(color: const Color(0xFFF0EAFB), borderRadius: BorderRadius.circular(17)), child: Icon(icon, color: purple, size: 25)),
        const SizedBox(height: 12),
        Text(title, textAlign: TextAlign.center, style: const TextStyle(color: ink, fontSize: 15, fontWeight: FontWeight.w800)),
        const SizedBox(height: 6),
        Text(subtitle, textAlign: TextAlign.center, style: const TextStyle(color: muted, fontSize: 12, height: 1.4)),
        if (actionLabel != null) ...[
          const SizedBox(height: 12),
          TextButton(onPressed: onAction, child: Text(actionLabel!, style: const TextStyle(color: purple, fontWeight: FontWeight.w800))),
        ],
      ]),
    );
  }
}

class InlineNotice extends StatelessWidget {
  const InlineNotice({super.key, required this.message, required this.isError});
  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    final foreground = isError ? const Color(0xFFAC3B53) : const Color(0xFF66528F);
    final background = isError ? const Color(0xFFFFEEF1) : const Color(0xFFF0EBFA);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(color: background, borderRadius: BorderRadius.circular(14)),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(isError ? Icons.error_outline_rounded : Icons.info_outline_rounded, size: 18, color: foreground),
        const SizedBox(width: 9),
        Expanded(child: Text(message, style: TextStyle(fontSize: 12, color: foreground, height: 1.4))),
      ]),
    );
  }
}

class FieldLabel extends StatelessWidget {
  const FieldLabel(this.label, {super.key});
  final String label;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Text(label, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: ink)),
  );
}

String _emptyAsDash(dynamic value) {
  final text = value?.toString().trim() ?? '';
  return text.isEmpty ? 'Sin registrar' : text;
}

String _formatDate(dynamic value) {
  final text = value?.toString().trim() ?? '';
  if (text.isEmpty) return 'Sin fecha';
  final normalized = text.replaceFirst('T', ' ');
  return normalized.length >= 16 ? normalized.substring(0, 16) : normalized;
}

String _errorText(Object? error) {
  if (error is ApiException) return error.message;
  return 'No se pudo conectar con el servidor. Revisa la red y vuelve a intentarlo.';
}
), '')}/health'))
          .timeout(const Duration(seconds: 3));
      if (response.statusCode != 200) return false;
      final body = jsonDecode(response.body);
      return body is Map && body['status'] == 'ok' &&
          body['service'] == 'eshokfix-mobile-api';
    } catch (_) {
      return false;
    }
  }

  @override
  void dispose() {
    _url.dispose();
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _discover() async {
    setState(() { _discovering = true; _error = null; });
    final url = await MobileApi.discoverServer();
    if (!mounted) return;
    setState(() {
      _discovering = false;
      if (url != null) {
        _url.text = url;
      } else {
        _error = 'No encontré el equipo. Verifica que eShokFix esté abierto, ambos equipos estén en la misma Wi-Fi y el firewall permita la búsqueda local.';
      }
    });
  }

  Future<void> _submit() async {
    FocusScope.of(context).unfocus();
    if (_url.text.trim().isEmpty || _username.text.trim().isEmpty || _password.text.isEmpty) {
      setState(() => _error = 'Completa la dirección del servidor y tus credenciales.');
      return;
    }
    setState(() { _busy = true; _error = null; });
    try {
      final api = MobileApi(_url.text);
      final user = await api.login(_username.text, _password.text);
      widget.onLogin(api, user);
    } catch (error) {
      setState(() => _error = error is ApiException
          ? error.message
          : 'No se pudo conectar. Revisa la dirección y que el servidor esté encendido.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 20, 24, 28),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: 12),
                  Center(
                    child: Container(
                      width: 78,
                      height: 78,
                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          colors: [Color(0xFF8768CF), purple],
                          begin: Alignment.topLeft,
                          end: Alignment.bottomRight,
                        ),
                        borderRadius: BorderRadius.circular(26),
                        boxShadow: const [BoxShadow(color: Color(0x2C6C4AB6), blurRadius: 26, offset: Offset(0, 12))],
                      ),
                      child: const Icon(Icons.handyman_rounded, color: Colors.white, size: 38),
                    ),
                  ),
                  const SizedBox(height: 22),
                  const Text('eShokFix', textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 30, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.8)),
                  const SizedBox(height: 7),
                  const Text('Tu taller, contigo.', textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 15, color: muted)),
                  const SizedBox(height: 34),
                  const Text('Bienvenido de vuelta', style: TextStyle(fontSize: 23, fontWeight: FontWeight.w700, color: ink)),
                  const SizedBox(height: 7),
                  const Text('Inicia sesión para consultar tus órdenes y expedientes.',
                    style: TextStyle(fontSize: 14, color: muted, height: 1.4)),
                  const SizedBox(height: 24),
                  const FieldLabel('Servidor eShokFix'),
                  TextField(
                    controller: _url,
                    keyboardType: TextInputType.url,
                    decoration: const InputDecoration(
                      prefixIcon: Icon(Icons.dns_outlined),
                      hintText: 'http://192.168.1.20:8765',
                    ),
                  ),
                  const SizedBox(height: 10),
                  OutlinedButton.icon(
                    onPressed: (_busy || _discovering) ? null : _discover,
                    icon: _discovering
                        ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.wifi_find_rounded),
                    label: Text(_discovering ? 'Buscando equipo...' : 'Buscar PC en mi red'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: purple,
                      minimumSize: const Size.fromHeight(48),
                      side: const BorderSide(color: purpleLight),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                    ),
                  ),
                  const SizedBox(height: 16),
                  const FieldLabel('Usuario'),
                  TextField(
                    controller: _username,
                    textInputAction: TextInputAction.next,
                    autocorrect: false,
                    decoration: const InputDecoration(prefixIcon: Icon(Icons.person_outline), hintText: 'Tu usuario'),
                  ),
                  const SizedBox(height: 16),
                  const FieldLabel('Contraseña'),
                  TextField(
                    controller: _password,
                    obscureText: _hidePassword,
                    onSubmitted: (_) => _submit(),
                    decoration: InputDecoration(
                      prefixIcon: const Icon(Icons.lock_outline),
                      hintText: 'Tu contraseña',
                      suffixIcon: IconButton(
                        onPressed: () => setState(() => _hidePassword = !_hidePassword),
                        icon: Icon(_hidePassword ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                      ),
                    ),
                  ),
                  if (_error != null) ...[
                    const SizedBox(height: 14),
                    InlineNotice(message: _error!, isError: true),
                  ],
                  const SizedBox(height: 22),
                  FilledButton(
                    onPressed: _busy ? null : _submit,
                    style: FilledButton.styleFrom(
                      minimumSize: const Size.fromHeight(54),
                      backgroundColor: purple,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                    ),
                    child: _busy
                        ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Text('Iniciar sesión', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                  ),
                  const SizedBox(height: 18),
                  const Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.shield_outlined, size: 18, color: purple),
                      SizedBox(width: 9),
                      Expanded(child: Text('Tu sesión se guarda de forma segura en este dispositivo. Usa la conexión de confianza de tu taller.',
                        style: TextStyle(fontSize: 12, color: muted, height: 1.45))),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class MobileShell extends StatefulWidget {
  const MobileShell({super.key, required this.api, required this.user, required this.onLogout});
  final MobileApi api;
  final Map<String, dynamic> user;
  final Future<void> Function() onLogout;

  @override
  State<MobileShell> createState() => _MobileShellState();
}

class _MobileShellState extends State<MobileShell> with WidgetsBindingObserver {
  int _index = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _retryPendingOnResume();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _retryPendingOnResume();
  }

  Future<void> _retryPendingOnResume() async {
    try {
      await widget.api.syncPendingMutations();
    } catch (_) {
      // The durable queue remains available for the next resume or manual retry.
    }
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      HomeTab(api: widget.api, user: widget.user, onOrders: () => setState(() => _index = 1)),
      OrdersTab(api: widget.api),
      ProfileTab(api: widget.api, user: widget.user, baseUrl: widget.api.baseUrl, onLogout: widget.onLogout),
    ];
    return Scaffold(
      body: SafeArea(child: IndexedStack(index: _index, children: pages)),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (value) => setState(() => _index = value),
        backgroundColor: Colors.white,
        indicatorColor: const Color(0xFFECE4FA),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.grid_view_rounded), selectedIcon: Icon(Icons.grid_view_rounded), label: 'Inicio'),
          NavigationDestination(icon: Icon(Icons.receipt_long_outlined), selectedIcon: Icon(Icons.receipt_long_rounded), label: 'Órdenes'),
          NavigationDestination(icon: Icon(Icons.person_outline_rounded), selectedIcon: Icon(Icons.person_rounded), label: 'Cuenta'),
        ],
      ),
    );
  }
}

class HomeTab extends StatefulWidget {
  const HomeTab({super.key, required this.api, required this.user, required this.onOrders});
  final MobileApi api;
  final Map<String, dynamic> user;
  final VoidCallback onOrders;

  @override
  State<HomeTab> createState() => _HomeTabState();
}

class _HomeTabState extends State<HomeTab> {
  late Future<List<Map<String, dynamic>>> _orders;

  @override
  void initState() {
    super.initState();
    _orders = widget.api.orders();
  }

  Future<void> _refresh() async {
    final future = widget.api.orders();
    setState(() => _orders = future);
    await future;
  }

  @override
  Widget build(BuildContext context) {
    final username = widget.user['username']?.toString() ?? 'equipo';
    return RefreshIndicator(
      color: purple,
      onRefresh: _refresh,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 18, 20, 28),
        children: [
          Row(
            children: [
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('ESHKFIX · TALLER', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: purple, letterSpacing: 1.3)),
                const SizedBox(height: 5),
                Text('Hola, $username 👋', style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.7)),
              ])),
              Container(
                width: 46, height: 46,
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), border: Border.all(color: borderColor)),
                child: const Icon(Icons.notifications_none_rounded, color: ink),
              ),
            ],
          ),
          const SizedBox(height: 22),
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: const LinearGradient(colors: [Color(0xFF7956C5), Color(0xFF57379C)], begin: Alignment.topLeft, end: Alignment.bottomRight),
              borderRadius: BorderRadius.circular(24),
              boxShadow: const [BoxShadow(color: Color(0x246C4AB6), blurRadius: 22, offset: Offset(0, 10))],
            ),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Row(children: [
                Icon(Icons.bolt_rounded, color: Color(0xFFE6D9FF), size: 19),
                SizedBox(width: 7),
                Text('PANEL DE OPERACIONES', style: TextStyle(fontSize: 10, color: Color(0xFFE6D9FF), fontWeight: FontWeight.w800, letterSpacing: 1.1)),
              ]),
              const SizedBox(height: 17),
              const Text('Todo tu taller.\nEn la palma de tu mano.', style: TextStyle(fontSize: 23, height: 1.15, fontWeight: FontWeight.w800, color: Colors.white, letterSpacing: -0.4)),
              const SizedBox(height: 12),
              const Text('Consulta órdenes y mantente al día desde donde estés.', style: TextStyle(fontSize: 13, color: Color(0xFFE9E2F8), height: 1.4)),
              const SizedBox(height: 18),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: widget.onOrders,
                  style: TextButton.styleFrom(backgroundColor: Colors.white, foregroundColor: purple, padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 11)),
                  icon: const Icon(Icons.arrow_forward_rounded, size: 18),
                  label: const Text('Ver órdenes', style: TextStyle(fontWeight: FontWeight.w800)),
                ),
              ),
            ]),
          ),
          const SizedBox(height: 26),
          const SectionHeading(title: 'Resumen', subtitle: 'Actividad de tus expedientes'),
          const SizedBox(height: 13),
          FutureBuilder<List<Map<String, dynamic>>>(
            future: _orders,
            builder: (context, snapshot) {
              if (snapshot.hasError) return InlineNotice(message: _errorText(snapshot.error), isError: true);
              if (!snapshot.hasData) return const Center(child: Padding(padding: EdgeInsets.all(20), child: CircularProgressIndicator(color: purple)));
              final orders = snapshot.data!;
              final active = orders.where((o) => !['ENTREGADO', 'CANCELADO'].contains(o['status'])).length;
              final ready = orders.where((o) => o['status'] == 'LISTO').length;
              return Row(children: [
                Expanded(child: MetricCard(label: 'Órdenes activas', value: '$active', icon: Icons.handyman_outlined, tint: const Color(0xFFEDE6FC))),
                const SizedBox(width: 11),
                Expanded(child: MetricCard(label: 'Listas para entregar', value: '$ready', icon: Icons.task_alt_rounded, tint: const Color(0xFFE0F5ED))),
              ]);
            },
          ),
          const SizedBox(height: 26),
          SectionHeading(title: 'Órdenes recientes', subtitle: 'Tus últimos movimientos', actionLabel: 'Ver todas', onAction: widget.onOrders),
          const SizedBox(height: 12),
          FutureBuilder<List<Map<String, dynamic>>>(
            future: _orders,
            builder: (context, snapshot) {
              if (snapshot.hasError) return const EmptyCard(icon: Icons.cloud_off_outlined, title: 'Sin conexión', subtitle: 'Desliza hacia abajo para intentar de nuevo.');
              if (!snapshot.hasData) return const LinearProgressIndicator(color: purple);
              final orders = snapshot.data!.take(4).toList();
              if (orders.isEmpty) return const EmptyCard(icon: Icons.inbox_outlined, title: 'Todavía no hay órdenes', subtitle: 'Cuando el servidor tenga expedientes, aparecerán aquí.');
              return Column(children: orders.map((order) => Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: OrderTile(order: order, onTap: () => _openOrder(order)),
              )).toList());
            },
          ),
        ],
      ),
    );
  }

  void _openOrder(Map<String, dynamic> order) {
    Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => OrderDetailScreen(api: widget.api, orderId: order['id'] as int),
    ));
  }
}

class OrdersTab extends StatefulWidget {
  const OrdersTab({super.key, required this.api});
  final MobileApi api;

  @override
  State<OrdersTab> createState() => _OrdersTabState();
}

class _OrdersTabState extends State<OrdersTab> {
  final _search = TextEditingController();
  late Future<List<Map<String, dynamic>>> _orders;

  @override
  void initState() {
    super.initState();
    _orders = widget.api.orders();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _load() {
    setState(() => _orders = widget.api.orders(query: _search.text.trim()));
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('Órdenes', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.8)),
            const SizedBox(height: 5),
            const Text('Busca folio, cliente o servicio.', style: TextStyle(color: muted, fontSize: 14)),
            const SizedBox(height: 17),
            TextField(
              controller: _search,
              onSubmitted: (_) => _load(),
              decoration: InputDecoration(
                hintText: 'Ej. ORD-00025 o pantalla',
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: IconButton(onPressed: _load, icon: const Icon(Icons.arrow_forward_rounded)),
              ),
            ),
          ]),
        ),
        Expanded(
          child: FutureBuilder<List<Map<String, dynamic>>>(
            future: _orders,
            builder: (context, snapshot) {
              if (snapshot.hasError) return Center(child: Padding(
                padding: const EdgeInsets.all(24),
                child: EmptyCard(icon: Icons.cloud_off_outlined, title: 'No se pudo conectar', subtitle: _errorText(snapshot.error), actionLabel: 'Reintentar', onAction: _load),
              ));
              if (!snapshot.hasData) return const Center(child: CircularProgressIndicator(color: purple));
              final orders = snapshot.data!;
              if (orders.isEmpty) return const Center(child: Padding(
                padding: EdgeInsets.all(24),
                child: EmptyCard(icon: Icons.search_off_rounded, title: 'No encontramos órdenes', subtitle: 'Prueba con otro folio, nombre o descripción.'),
              ));
              return RefreshIndicator(
                color: purple,
                onRefresh: () async => _load(),
                child: ListView.separated(
                  padding: const EdgeInsets.fromLTRB(20, 2, 20, 24),
                  itemCount: orders.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 10),
                  itemBuilder: (context, index) => OrderTile(
                    order: orders[index],
                    onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                      builder: (_) => OrderDetailScreen(api: widget.api, orderId: orders[index]['id'] as int),
                    )),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}

class OrderDetailScreen extends StatefulWidget {
  const OrderDetailScreen({super.key, required this.api, required this.orderId});
  final MobileApi api;
  final int orderId;

  @override
  State<OrderDetailScreen> createState() => _OrderDetailScreenState();
}

class _OrderDetailScreenState extends State<OrderDetailScreen> {
  late Future<Map<String, dynamic>> _detail;
  late Future<List<Map<String, dynamic>>> _evidence;

  @override
  void initState() {
    super.initState();
    _detail = widget.api.orderDetail(widget.orderId);
    _evidence = widget.api.evidence(widget.orderId);
  }

  Future<void> _editDiagnosis(Map<String, dynamic> order) async {
    final controller = TextEditingController(text: order['diagnosis']?.toString() ?? '');
    final diagnosis = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Editar diagnóstico'),
        content: TextField(
          controller: controller,
          autofocus: true,
          maxLines: 5,
          maxLength: 10000,
          decoration: const InputDecoration(hintText: 'Describe el diagnóstico técnico'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Cancelar')),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, controller.text.trim()),
            child: const Text('Guardar'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (diagnosis == null || diagnosis.trim().isEmpty || !mounted) return;
    try {
      final updated = await widget.api.updateDiagnosis(widget.orderId, diagnosis.trim());
      if (!mounted) return;
      setState(() => _detail = Future.value(updated));
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Diagnóstico actualizado en eShokFix.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(_errorText(error))),
      );
    }
  }

  Future<void> _applyAction(String action) async {
    try {
      final updated = await widget.api.performOrderAction(widget.orderId, action);
      if (!mounted) return;
      setState(() => _detail = Future.value(updated));
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Expediente actualizado en eShokFix.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(_errorText(error))),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(onPressed: () => Navigator.of(context).pop(), icon: const Icon(Icons.arrow_back_rounded)),
        title: const Text('Detalle del expediente', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
      ),
      body: FutureBuilder<Map<String, dynamic>>(
        future: _detail,
        builder: (context, snapshot) {
          if (snapshot.hasError) return Center(child: Padding(
            padding: const EdgeInsets.all(24),
            child: EmptyCard(icon: Icons.error_outline_rounded, title: 'No se pudo abrir', subtitle: _errorText(snapshot.error), actionLabel: 'Reintentar', onAction: () => setState(() => _detail = widget.api.orderDetail(widget.orderId))),
          ));
          if (!snapshot.hasData) return const Center(child: CircularProgressIndicator(color: purple));
          final order = snapshot.data!;
          final client = order['client'] is Map ? Map<String, dynamic>.from(order['client'] as Map) : <String, dynamic>{};
          final device = order['device'] is Map ? Map<String, dynamic>.from(order['device'] as Map) : <String, dynamic>{};
          return ListView(
            padding: const EdgeInsets.fromLTRB(20, 8, 20, 30),
            children: [
              Container(
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(colors: [Color(0xFF7654C2), Color(0xFF55369A)], begin: Alignment.topLeft, end: Alignment.bottomRight),
                  borderRadius: BorderRadius.circular(24),
                ),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Row(children: [
                    const Icon(Icons.confirmation_number_outlined, color: Color(0xFFE2D7FF), size: 18),
                    const SizedBox(width: 8),
                    Expanded(child: Text(order['folio']?.toString() ?? 'Expediente', style: const TextStyle(color: Color(0xFFE2D7FF), fontWeight: FontWeight.w800, letterSpacing: 0.5))),
                    StatusBadge(status: order['status']?.toString() ?? ''),
                  ]),
                  const SizedBox(height: 17),
                  Text(order['failure_description']?.toString().isNotEmpty == true ? order['failure_description'].toString() : 'Sin descripción del servicio',
                    style: const TextStyle(color: Colors.white, fontSize: 23, fontWeight: FontWeight.w800, height: 1.18)),
                  const SizedBox(height: 14),
                  Row(children: [
                    const Icon(Icons.person_outline, color: Color(0xFFD9CFFC), size: 18),
                    const SizedBox(width: 7),
                    Expanded(child: Text(client['name']?.toString() ?? order['client_name']?.toString() ?? 'Cliente', style: const TextStyle(color: Colors.white, fontSize: 14))),
                  ]),
                  const SizedBox(height: 8),
                  Row(children: [
                    const Icon(Icons.phone_iphone_rounded, color: Color(0xFFD9CFFC), size: 18),
                    const SizedBox(width: 7),
                    Expanded(child: Text('${device['brand'] ?? ''} ${device['model'] ?? ''}'.trim(), style: const TextStyle(color: Colors.white, fontSize: 14))),
                  ]),
                ]),
              ),
              const SizedBox(height: 24),
              Row(
                children: [
                  const Expanded(child: SectionHeading(title: 'Información técnica', subtitle: 'Datos registrados en el taller')),
                  IconButton(
                    tooltip: 'Editar diagnóstico',
                    onPressed: () => _editDiagnosis(order),
                    icon: const Icon(Icons.edit_note_rounded, color: purple),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              DetailInfoCard(children: [
                DetailLine(icon: Icons.search_rounded, label: 'Diagnóstico', value: _emptyAsDash(order['diagnosis'])),
                DetailLine(icon: Icons.person_pin_outlined, label: 'Técnico', value: _emptyAsDash(order['technician'])),
                DetailLine(icon: Icons.event_available_outlined, label: 'Recepción', value: _formatDate(order['received_at'])),
                DetailLine(icon: Icons.event_outlined, label: 'Entrega estimada', value: _formatDate(order['estimated_delivery_at'])),
                if ((order['notes']?.toString() ?? '').trim().isNotEmpty)
                  DetailLine(icon: Icons.notes_rounded, label: 'Notas', value: order['notes'].toString()),
              ]),
              const SizedBox(height: 20),
              const SectionHeading(title: 'Acciones del expediente', subtitle: 'Los cambios se aplican en el eShokFix del taller'),
              const SizedBox(height: 12),
              _OrderActionsPanel(
                status: order['status']?.toString() ?? '',
                onAction: (action) => _applyAction(action),
              ),
              const SizedBox(height: 24),
              const SectionHeading(title: 'Evidencia', subtitle: 'Archivos asociados al expediente'),
              const SizedBox(height: 12),
              FutureBuilder<List<Map<String, dynamic>>>(
                future: _evidence,
                builder: (context, evidenceSnapshot) {
                  if (evidenceSnapshot.hasError) return InlineNotice(message: _errorText(evidenceSnapshot.error), isError: true);
                  if (!evidenceSnapshot.hasData) return const Padding(padding: EdgeInsets.all(16), child: Center(child: CircularProgressIndicator(color: purple)));
                  final items = evidenceSnapshot.data!;
                  if (items.isEmpty) return const EmptyCard(icon: Icons.photo_library_outlined, title: 'Sin evidencia registrada', subtitle: 'Las fotos y archivos de este expediente aparecerán aquí.');
                  return Column(children: items.map((item) => EvidenceTile(item: item)).toList());
                },
              ),
              const SizedBox(height: 18),
              const InlineNotice(message: 'Los cambios se aplican al recuperar conexión. Si no hay red, se guardan como pendientes para reintento.', isError: false),
            ],
          );
        },
      ),
    );
  }
}


class _OrderActionsPanel extends StatelessWidget {
  const _OrderActionsPanel({required this.status, required this.onAction});

  final String status;
  final ValueChanged<String> onAction;

  List<String> get _actions {
    switch (status.trim().toUpperCase()) {
      case 'REGISTRADO':
      case 'RECIBIDO':
        return ['INICIAR DIAGNÓSTICO', 'CANCELAR'];
      case 'DIAGNÓSTICO':
        return ['INICIAR REPARACIÓN', 'SOLICITAR AUTORIZACIÓN', 'CANCELAR'];
      case 'ESPERANDO AUTORIZACIÓN':
        return ['INICIAR REPARACIÓN', 'CANCELAR'];
      case 'EN REPARACIÓN':
        return ['MARCAR LISTO', 'CANCELAR'];
      case 'LISTO':
        return ['INICIAR REPARACIÓN', 'CANCELAR'];
      case 'ENTREGADO':
        return ['REGRESAR A LISTO'];
      default:
        return [];
    }
  }

  @override
  Widget build(BuildContext context) {
    final actions = _actions;
    if (actions.isEmpty) {
      return const EmptyCard(
        icon: Icons.lock_outline_rounded,
        title: 'Sin acciones disponibles',
        subtitle: 'Este estado no tiene transiciones operativas disponibles.',
      );
    }
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: borderColor),
        borderRadius: BorderRadius.circular(18),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: actions.map((action) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: OutlinedButton.icon(
            onPressed: () => onAction(action),
            icon: Icon(action == 'CANCELAR' ? Icons.cancel_outlined : Icons.arrow_forward_rounded),
            label: Text(action),
            style: OutlinedButton.styleFrom(
              foregroundColor: action == 'CANCELAR' ? const Color(0xFFB42318) : purple,
              side: BorderSide(color: action == 'CANCELAR' ? const Color(0xFFF2C6C3) : purpleLight),
              minimumSize: const Size.fromHeight(46),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(13)),
            ),
          ),
        )).toList(),
      ),
    );
  }
}

class ProfileTab extends StatefulWidget {
  const ProfileTab({super.key, required this.api, required this.user, required this.baseUrl, required this.onLogout});
  final MobileApi api;
  final Map<String, dynamic> user;
  final String baseUrl;
  final Future<void> Function() onLogout;

  @override
  State<ProfileTab> createState() => _ProfileTabState();
}

class _ProfileTabState extends State<ProfileTab> {
  bool _syncing = false;

  Future<void> _syncPending() async {
    setState(() => _syncing = true);
    try {
      final count = await widget.api.syncPendingMutations();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(count == 0 ? 'No se sincronizaron cambios. Revisa si hay operaciones pendientes o errores de permisos.' : 'Se sincronizaron $count cambio(s) con eShokFix.')));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_errorText(error))));
    } finally {
      if (mounted) setState(() => _syncing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 22, 20, 28),
      children: [
        const Text('Cuenta', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.8)),
        const SizedBox(height: 6),
        const Text('Tu sesión y conexión.', style: TextStyle(color: muted, fontSize: 14)),
        const SizedBox(height: 24),
        Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(22), border: Border.all(color: borderColor)),
          child: Row(children: [
            Container(width: 54, height: 54, decoration: BoxDecoration(color: const Color(0xFFECE4FA), borderRadius: BorderRadius.circular(18)),
              child: const Icon(Icons.person_rounded, color: purple, size: 28)),
            const SizedBox(width: 14),
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(widget.user['username']?.toString() ?? 'Usuario', style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: ink)),
              const SizedBox(height: 4),
              Text(widget.user['role']?.toString() ?? 'USER', style: const TextStyle(color: purple, fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 0.8)),
            ])),
            const Icon(Icons.verified_user_outlined, color: Color(0xFF369B7A)),
          ]),
        ),
        const SizedBox(height: 14),
        Container(
          padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('SERVIDOR CONECTADO', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: muted, letterSpacing: 1)),
            const SizedBox(height: 9),
            Row(children: [
              const Icon(Icons.dns_outlined, color: purple, size: 20),
              const SizedBox(width: 10),
              Expanded(child: Text(widget.baseUrl, style: const TextStyle(fontSize: 13, color: ink, fontWeight: FontWeight.w600))),
            ]),
          ]),
        ),
        const SizedBox(height: 18),
        FilledButton.icon(
          onPressed: _syncing ? null : _syncPending,
          icon: _syncing ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.sync_rounded),
          label: Text(_syncing ? 'Sincronizando cambios...' : 'Sincronizar cambios pendientes'),
          style: FilledButton.styleFrom(backgroundColor: purple, minimumSize: const Size.fromHeight(50), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(15))),
        ),
        const SizedBox(height: 24),
        OutlinedButton.icon(
          onPressed: () async {
            final confirm = await showDialog<bool>(
              context: context,
              builder: (context) => AlertDialog(
                title: const Text('Cerrar sesión'),
                content: const Text('Se eliminará la sesión guardada en este dispositivo.'),
                actions: [
                  TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancelar')),
                  FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Cerrar sesión')),
                ],
              ),
            );
            if (confirm == true) await widget.onLogout();
          },
          icon: const Icon(Icons.logout_rounded),
          label: const Text('Cerrar sesión'),
          style: OutlinedButton.styleFrom(foregroundColor: const Color(0xFFB13D59), minimumSize: const Size.fromHeight(52), side: const BorderSide(color: Color(0xFFF0CBD4)), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16))),
        ),
        const SizedBox(height: 24),
        const Center(child: Text('eShokFix Mobile · Primera versión', style: TextStyle(fontSize: 12, color: muted))),
      ],
    );
  }
}

class SectionHeading extends StatelessWidget {
  const SectionHeading({super.key, required this.title, required this.subtitle, this.actionLabel, this.onAction});
  final String title;
  final String subtitle;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
      Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.35)),
        const SizedBox(height: 4),
        Text(subtitle, style: const TextStyle(fontSize: 12, color: muted)),
      ])),
      if (actionLabel != null)
        TextButton(onPressed: onAction, style: TextButton.styleFrom(foregroundColor: purple, padding: EdgeInsets.zero), child: Text(actionLabel!, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12))),
    ]);
  }
}

class MetricCard extends StatelessWidget {
  const MetricCard({super.key, required this.label, required this.value, required this.icon, required this.tint});
  final String label;
  final String value;
  final IconData icon;
  final Color tint;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Container(width: 38, height: 38, decoration: BoxDecoration(color: tint, borderRadius: BorderRadius.circular(13)), child: Icon(icon, color: purple, size: 20)),
        const SizedBox(height: 15),
        Text(value, style: const TextStyle(fontSize: 27, fontWeight: FontWeight.w800, color: ink, letterSpacing: -0.7)),
        const SizedBox(height: 4),
        Text(label, style: const TextStyle(fontSize: 12, color: muted, height: 1.25)),
      ]),
    );
  }
}

class OrderTile extends StatelessWidget {
  const OrderTile({super.key, required this.order, required this.onTap});
  final Map<String, dynamic> order;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final folio = order['folio']?.toString() ?? 'Sin folio';
    final description = order['failure_description']?.toString() ?? '';
    final client = order['client_name']?.toString() ?? 'Cliente';
    final status = order['status']?.toString() ?? '';
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(19),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(19),
        child: Container(
          padding: const EdgeInsets.all(15),
          decoration: BoxDecoration(borderRadius: BorderRadius.circular(19), border: Border.all(color: borderColor)),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Container(width: 44, height: 44, decoration: BoxDecoration(color: const Color(0xFFF0EAFB), borderRadius: BorderRadius.circular(14)), child: const Icon(Icons.phone_iphone_rounded, color: purple, size: 23)),
            const SizedBox(width: 12),
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Expanded(child: Text(folio, style: const TextStyle(fontSize: 12, color: purple, fontWeight: FontWeight.w800, letterSpacing: 0.3))),
                StatusBadge(status: status),
              ]),
              const SizedBox(height: 6),
              Text(description.isEmpty ? 'Servicio sin descripción' : description, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 14, color: ink, fontWeight: FontWeight.w700, height: 1.3)),
              const SizedBox(height: 6),
              Text(client, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: muted)),
            ])),
            const SizedBox(width: 5),
            const Icon(Icons.chevron_right_rounded, color: Color(0xFFAAA4BA)),
          ]),
        ),
      ),
    );
  }
}

class StatusBadge extends StatelessWidget {
  const StatusBadge({super.key, required this.status});
  final String status;

  @override
  Widget build(BuildContext context) {
    final normalized = status.toUpperCase();
    final Color foreground;
    final Color background;
    if (normalized == 'LISTO' || normalized == 'ENTREGADO') {
      foreground = const Color(0xFF267A60);
      background = const Color(0xFFE1F5EC);
    } else if (normalized.contains('CANCEL')) {
      foreground = const Color(0xFFAD3B53);
      background = const Color(0xFFFBE8EC);
    } else if (normalized.contains('REPARACIÓN')) {
      foreground = const Color(0xFF7250B6);
      background = const Color(0xFFEFE8FC);
    } else {
      foreground = const Color(0xFF8C641D);
      background = const Color(0xFFFFF3D9);
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
      decoration: BoxDecoration(color: background, borderRadius: BorderRadius.circular(9)),
      child: Text(status, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(color: foreground, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 0.15)),
    );
  }
}

class DetailInfoCard extends StatelessWidget {
  const DetailInfoCard({super.key, required this.children});
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
      child: Column(children: [
        for (var i = 0; i < children.length; i++) ...[
          if (i > 0) const Divider(height: 1, color: borderColor),
          children[i],
        ],
      ]),
    );
  }
}

class DetailLine extends StatelessWidget {
  const DetailLine({super.key, required this.icon, required this.label, required this.value});
  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 14),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, color: purple, size: 19),
        const SizedBox(width: 11),
        SizedBox(width: 108, child: Text(label, style: const TextStyle(fontSize: 12, color: muted))),
        Expanded(child: Text(value, style: const TextStyle(fontSize: 13, color: ink, fontWeight: FontWeight.w600, height: 1.35))),
      ]),
    );
  }
}

class EvidenceTile extends StatelessWidget {
  const EvidenceTile({super.key, required this.item});
  final Map<String, dynamic> item;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 9),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(17), border: Border.all(color: borderColor)),
      child: Row(children: [
        Container(width: 42, height: 42, decoration: BoxDecoration(color: const Color(0xFFEDE6FB), borderRadius: BorderRadius.circular(13)), child: const Icon(Icons.attach_file_rounded, color: purple)),
        const SizedBox(width: 12),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(item['file_name']?.toString() ?? 'Archivo adjunto', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: ink, fontSize: 13, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          Text(item['description']?.toString().isNotEmpty == true ? item['description'].toString() : item['evidence_type']?.toString() ?? 'Evidencia',
            maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(color: muted, fontSize: 11)),
        ])),
      ]),
    );
  }
}

class EmptyCard extends StatelessWidget {
  const EmptyCard({super.key, required this.icon, required this.title, required this.subtitle, this.actionLabel, this.onAction});
  final IconData icon;
  final String title;
  final String subtitle;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 25),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), border: Border.all(color: borderColor)),
      child: Column(children: [
        Container(width: 50, height: 50, decoration: BoxDecoration(color: const Color(0xFFF0EAFB), borderRadius: BorderRadius.circular(17)), child: Icon(icon, color: purple, size: 25)),
        const SizedBox(height: 12),
        Text(title, textAlign: TextAlign.center, style: const TextStyle(color: ink, fontSize: 15, fontWeight: FontWeight.w800)),
        const SizedBox(height: 6),
        Text(subtitle, textAlign: TextAlign.center, style: const TextStyle(color: muted, fontSize: 12, height: 1.4)),
        if (actionLabel != null) ...[
          const SizedBox(height: 12),
          TextButton(onPressed: onAction, child: Text(actionLabel!, style: const TextStyle(color: purple, fontWeight: FontWeight.w800))),
        ],
      ]),
    );
  }
}

class InlineNotice extends StatelessWidget {
  const InlineNotice({super.key, required this.message, required this.isError});
  final String message;
  final bool isError;

  @override
  Widget build(BuildContext context) {
    final foreground = isError ? const Color(0xFFAC3B53) : const Color(0xFF66528F);
    final background = isError ? const Color(0xFFFFEEF1) : const Color(0xFFF0EBFA);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(color: background, borderRadius: BorderRadius.circular(14)),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(isError ? Icons.error_outline_rounded : Icons.info_outline_rounded, size: 18, color: foreground),
        const SizedBox(width: 9),
        Expanded(child: Text(message, style: TextStyle(fontSize: 12, color: foreground, height: 1.4))),
      ]),
    );
  }
}

class FieldLabel extends StatelessWidget {
  const FieldLabel(this.label, {super.key});
  final String label;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Text(label, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: ink)),
  );
}

String _emptyAsDash(dynamic value) {
  final text = value?.toString().trim() ?? '';
  return text.isEmpty ? 'Sin registrar' : text;
}

String _formatDate(dynamic value) {
  final text = value?.toString().trim() ?? '';
  if (text.isEmpty) return 'Sin fecha';
  final normalized = text.replaceFirst('T', ' ');
  return normalized.length >= 16 ? normalized.substring(0, 16) : normalized;
}

String _errorText(Object? error) {
  if (error is ApiException) return error.message;
  return 'No se pudo conectar con el servidor. Revisa la red y vuelve a intentarlo.';
}
