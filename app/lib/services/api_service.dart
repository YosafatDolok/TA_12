import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import '../models/check_result.dart';
import 'auth_service.dart';

class HistoryPage {
  final List<CheckResult> items;
  final int page;
  final int lastPage;
  final int total;

  HistoryPage({required this.items, required this.page, required this.lastPage, required this.total});

  bool get hasMore => page < lastPage;
}

// foto ditolak sebelum diperiksa (no_ulos / low_resolution)
class PhotoRejectedException implements Exception {
  final String code;
  final String message;
  PhotoRejectedException(this.code, this.message);
  @override
  String toString() => message;
}

class ApiService {
  // IP laptop, HP harus satu Wi-Fi
  static const String baseUrl = 'http://172.22.128.229:8001';

  static Future<CheckResult> check(File image) async {
    final request = http.MultipartRequest('POST', Uri.parse('$baseUrl/api/check'))
      ..headers.addAll(AuthService.headers)
      ..files.add(await http.MultipartFile.fromPath('image', image.path));

    final streamed = await request.send().timeout(const Duration(seconds: 90));
    final res = await http.Response.fromStream(streamed);

    if (res.statusCode == 401) await AuthService.expire();
    if (res.statusCode == 201) {
      return CheckResult.fromJson(jsonDecode(res.body));
    }
    String msg = 'Gagal memeriksa foto';
    String? code;
    try {
      final body = jsonDecode(res.body) as Map;
      msg = body['message'] ?? msg;
      code = body['code'];
    } catch (_) {}
    if (code == 'no_ulos' || code == 'low_resolution') throw PhotoRejectedException(code!, msg);
    throw Exception(msg);
  }

  static Future<List<CheckResult>> history() async {
    final res = await http.get(
      Uri.parse('$baseUrl/api/checks'),
      headers: AuthService.headers,
    );
    if (res.statusCode == 401) await AuthService.expire();
    if (res.statusCode != 200) throw Exception('Gagal memuat riwayat');
    return (jsonDecode(res.body) as List)
        .map((j) => CheckResult.fromJson(j))
        .toList();
  }

  // riwayat per halaman, bisa difilter status
  static Future<HistoryPage> historyPage({int page = 1, int perPage = 20, String? status}) async {
    final params = {'page': '$page', 'per_page': '$perPage'};
    if (status != null) params['status'] = status;
    final uri = Uri.parse('$baseUrl/api/checks').replace(queryParameters: params);
    final res = await http.get(uri, headers: AuthService.headers);
    if (res.statusCode == 401) await AuthService.expire();
    if (res.statusCode != 200) throw Exception('Gagal memuat riwayat');
    final body = jsonDecode(res.body) as Map<String, dynamic>;
    return HistoryPage(
      items: (body['data'] as List).map((j) => CheckResult.fromJson(j)).toList(),
      page: body['current_page'],
      lastPage: body['last_page'],
      total: body['total'],
    );
  }
}