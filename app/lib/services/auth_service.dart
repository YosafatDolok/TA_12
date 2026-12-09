import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'api_service.dart';
import '../screens/login_screen.dart';

// dipakai untuk pindah ke halaman login dari mana saja (mis. token kedaluwarsa)
final appNavigatorKey = GlobalKey<NavigatorState>();

// sesi habis / token tidak berlaku (HTTP 401)
class SessionExpiredException implements Exception {
  @override
  String toString() => 'Sesi berakhir. Silakan masuk kembali.';
}

class AuthService {
  static const _kToken = 'auth_token';
  static const _kName = 'auth_name';
  static const _kEmail = 'auth_email';

  static String? token;
  static String? name;
  static String? email;

  static bool get isLoggedIn => token != null;

  // baca token tersimpan saat aplikasi dibuka
  static Future<void> load() async {
    final p = await SharedPreferences.getInstance();
    token = p.getString(_kToken);
    name = p.getString(_kName);
    email = p.getString(_kEmail);
  }

  static Map<String, String> get headers => {
        'Accept': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      };

  static Future<void> login(String email, String password) =>
      _auth('/api/login', {'email': email, 'password': password});

  static Future<void> register(String name, String email, String password, String confirm) =>
      _auth('/api/register', {
        'name': name,
        'email': email,
        'password': password,
        'password_confirmation': confirm,
      });

  static Future<void> _auth(String path, Map<String, String> body) async {
    final res = await http
        .post(Uri.parse('${ApiService.baseUrl}$path'),
            headers: {'Accept': 'application/json'}, body: body)
        .timeout(const Duration(seconds: 20));

    final data = _decode(res.body);
    if (res.statusCode == 200 || res.statusCode == 201) {
      final user = data['user'] as Map<String, dynamic>;
      await _save(data['token'] as String, user['name'] as String, user['email'] as String);
      return;
    }
    if (res.statusCode == 429) {
      throw Exception('Terlalu banyak percobaan. Tunggu satu menit lalu coba lagi.');
    }
    // ambil pesan validasi pertama dari Laravel
    final errors = data['errors'];
    if (errors is Map && errors.isNotEmpty) {
      final first = errors.values.first;
      if (first is List && first.isNotEmpty) throw Exception(first.first.toString());
    }
    throw Exception(data['message'] ?? 'Gagal masuk. Coba lagi.');
  }

  static Future<void> logout() async {
    try {
      await http
          .post(Uri.parse('${ApiService.baseUrl}/api/logout'), headers: headers)
          .timeout(const Duration(seconds: 10));
    } catch (_) {
      // server tidak terjangkau, token lokal tetap dihapus
    }
    await clear();
  }

  static Future<void> clear() async {
    final p = await SharedPreferences.getInstance();
    await p.remove(_kToken);
    await p.remove(_kName);
    await p.remove(_kEmail);
    token = name = email = null;
  }

  // dipanggil ApiService saat server membalas 401
  static Future<Never> expire() async {
    await clear();
    appNavigatorKey.currentState?.pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const LoginScreen(sessionExpired: true)),
      (_) => false,
    );
    throw SessionExpiredException();
  }

  static Future<void> _save(String t, String n, String e) async {
    final p = await SharedPreferences.getInstance();
    await p.setString(_kToken, t);
    await p.setString(_kName, n);
    await p.setString(_kEmail, e);
    token = t;
    name = n;
    email = e;
  }

  static Map<String, dynamic> _decode(String body) {
    try {
      final d = jsonDecode(body);
      return d is Map<String, dynamic> ? d : {};
    } catch (_) {
      return {};
    }
  }
}
