// Komponen bersama halaman Masuk dan Daftar.
import 'package:flutter/material.dart';
import 'batak_ornament.dart';

/// Kepala kartu: logo, nama aplikasi, dan pita gorga (sama dengan beranda).
class AuthHeader extends StatelessWidget {
  const AuthHeader({super.key, required this.title, required this.subtitle});
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Container(
      color: BatakColors.black,
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 18, 16, 14),
            child: Row(
              children: [
                const UlosLogo(size: 52),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: const TextStyle(
                          color: BatakColors.white,
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        subtitle,
                        style: const TextStyle(color: Colors.white70, fontSize: 12.5, height: 1.3),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const GorgaBand(height: 10),
        ],
      ),
    );
  }
}

/// Kartu putih berisi kepala + formulir.
class AuthCard extends StatelessWidget {
  const AuthCard({super.key, required this.header, required this.children});
  final Widget header;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(maxWidth: 440),
      decoration: BoxDecoration(
        color: BatakColors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: BatakColors.border),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          header,
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 20, 18, 18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: children,
            ),
          ),
        ],
      ),
    );
  }
}

InputDecoration authInput(String label, IconData icon, {Widget? suffix}) {
  OutlineInputBorder border(Color c, [double w = 1.2]) => OutlineInputBorder(
        borderRadius: BorderRadius.circular(8),
        borderSide: BorderSide(color: c, width: w),
      );
  return InputDecoration(
    labelText: label,
    prefixIcon: Icon(icon, size: 20),
    suffixIcon: suffix,
    filled: true,
    fillColor: BatakColors.white,
    isDense: true,
    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
    border: border(BatakColors.border),
    enabledBorder: border(const Color(0xFFD1D1D6)),
    focusedBorder: border(BatakColors.red, 1.8),
    floatingLabelStyle: const TextStyle(color: BatakColors.red),
  );
}

/// Kotak pesan galat di atas tombol (merah muda, ikon merah).
class AuthError extends StatelessWidget {
  const AuthError(this.message, {super.key});
  final String message;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 14),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: BatakColors.red.withValues(alpha: 0.07),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: BatakColors.red.withValues(alpha: 0.35)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.error_outline, color: BatakColors.red, size: 20),
          const SizedBox(width: 8),
          Expanded(
            child: Text(message, style: const TextStyle(color: BatakColors.black, fontSize: 13.5, height: 1.3)),
          ),
        ],
      ),
    );
  }
}

/// Ubah galat jaringan menjadi kalimat yang mudah dipahami.
String authErrorText(Object e) {
  final s = e.toString();
  if (s.contains('SocketException') || s.contains('ClientException')) {
    return 'Tidak dapat terhubung ke server. Pastikan HP dan laptop memakai Wi-Fi yang sama.';
  }
  if (s.contains('TimeoutException')) return 'Server terlalu lama merespons. Coba lagi.';
  return s.replaceFirst('Exception: ', '');
}

final _emailPattern = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

String? validateEmail(String? v) {
  final t = v?.trim() ?? '';
  if (t.isEmpty) return 'Email wajib diisi';
  if (!_emailPattern.hasMatch(t)) return 'Format email tidak valid';
  return null;
}
