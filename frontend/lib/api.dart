import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

/// Change for a real device: Android emulator = 10.0.2.2, web/desktop = localhost.
const String baseUrl = String.fromEnvironment('API_URL', defaultValue: 'http://localhost:8000');

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

class Api {
  static String? token;

  static Future<void> loadToken() async {
    token = (await SharedPreferences.getInstance()).getString('token');
  }

  static Future<void> _save(String? t) async {
    token = t;
    final p = await SharedPreferences.getInstance();
    t == null ? await p.remove('token') : await p.setString('token', t);
  }

  static Map<String, String> get _h => {
        'Content-Type': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      };

  static dynamic _handle(http.Response r) {
    final body = r.body.isEmpty ? null : jsonDecode(r.body);
    if (r.statusCode >= 400) {
      final d = body is Map ? body['detail'] : null;
      throw ApiException(d is String ? d : 'Request failed (${r.statusCode})');
    }
    return body;
  }

  static Future<dynamic> get(String path) async =>
      _handle(await http.get(Uri.parse('$baseUrl$path'), headers: _h));

  static Future<dynamic> post(String path, [Map<String, dynamic>? body]) async =>
      _handle(await http.post(Uri.parse('$baseUrl$path'), headers: _h, body: jsonEncode(body ?? {})));

  static Future<dynamic> delete(String path) async =>
      _handle(await http.delete(Uri.parse('$baseUrl$path'), headers: _h));

  static Future<void> login(String email, String password) async {
    final r = await post('/auth/login', {'email': email, 'password': password});
    await _save(r['token']);
  }

  static Future<void> register(String name, String email, String password) async {
    final r = await post('/auth/register', {'name': name, 'email': email, 'password': password});
    await _save(r['token']);
  }

  static Future<void> logout() => _save(null);
}
