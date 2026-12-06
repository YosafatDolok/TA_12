import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import '../models/check_result.dart';

class ApiService {
  // Real phone on the same Wi-Fi: your laptop's IPv4 address
  static const String baseUrl = 'http://10.130.40.229:8001';

  static Future<CheckResult> check(File image) async {
    final request = http.MultipartRequest('POST', Uri.parse('$baseUrl/api/check'))
      ..headers['Accept'] = 'application/json'
      ..files.add(await http.MultipartFile.fromPath('image', image.path));

    final streamed = await request.send().timeout(const Duration(seconds: 90));
    final res = await http.Response.fromStream(streamed);

    if (res.statusCode == 201) {
      return CheckResult.fromJson(jsonDecode(res.body));
    }
    String msg = 'Gagal memeriksa foto';
    try {
      msg = (jsonDecode(res.body) as Map)['message'] ?? msg;
    } catch (_) {}
    throw Exception(msg);
  }

  static Future<List<CheckResult>> history() async {
    final res = await http.get(
      Uri.parse('$baseUrl/api/checks'),
      headers: {'Accept': 'application/json'},
    );
    if (res.statusCode != 200) throw Exception('Gagal memuat riwayat');
    return (jsonDecode(res.body) as List)
        .map((j) => CheckResult.fromJson(j))
        .toList();
  }
}