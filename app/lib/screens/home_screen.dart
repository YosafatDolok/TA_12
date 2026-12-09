import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../services/api_service.dart';
import '../services/auth_service.dart';
import 'login_screen.dart';
import 'result_screen.dart';
import 'history_screen.dart';
import '../widgets/batak_ornament.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _picker = ImagePicker();
  File? _image;
  bool _loading = false;

  Future<void> _pick(ImageSource source) async {
    final picked = await _picker.pickImage(
      source: source,
      imageQuality: 90,
      maxWidth: 2000, // biar file tidak terlalu besar
    );
    if (picked == null) return;

    // sisi terpanjang minimal 640 px
    final file = File(picked.path);
    int w = 0, h = 0;
    try {
      final decoded = await decodeImageFromList(await file.readAsBytes());
      w = decoded.width;
      h = decoded.height;
      decoded.dispose();
    } catch (_) {
      // format tidak bisa dibaca di HP, biar backend yang cek
    }
    if (!mounted) return;
    if (w > 0 && (w > h ? w : h) < minSide) {
      _showPhotoProblemDialog(
        icon: Icons.photo_size_select_small,
        title: 'Resolusi Foto Terlalu Kecil',
        message: 'Foto berukuran $w x $h piksel. Gunakan foto dengan sisi terpanjang minimal $minSide piksel, '
            'misalnya foto langsung dari kamera, bukan foto kiriman atau hasil unduhan yang sudah diperkecil.',
      );
      return;
    }
    setState(() => _image = file);
  }

  static const int minSide = 640;

  Future<void> _confirmLogout() async {
    final yes = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        title: const Text('Keluar dari Akun?'),
        content: Text('Anda masuk sebagai ${AuthService.email ?? '-'}. '
            'Riwayat tetap tersimpan dan dapat dilihat lagi setelah masuk kembali.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            style: TextButton.styleFrom(foregroundColor: BatakColors.black),
            child: const Text('Batal'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 10)),
            child: const Text('Keluar'),
          ),
        ],
      ),
    );
    if (yes != true) return;
    await AuthService.logout();
    if (!mounted) return;
    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (_) => false,
    );
  }

  Future<void> _check() async {
    if (_image == null) return;
    setState(() => _loading = true);
    try {
      final result = await ApiService.check(_image!);
      if (!mounted) return;
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => ResultScreen(result: result)),
      );
    } on PhotoRejectedException catch (e) {
      if (!mounted) return;
      if (e.code == 'no_ulos') {
        _showPhotoProblemDialog(
          icon: Icons.hide_image_outlined,
          title: 'Kain Ulos Tidak Terdeteksi',
          message: e.message.replaceFirst(RegExp(r'^Kain ulos tidak terdeteksi pada foto\.\s*'), ''),
        );
      } else {
        _showPhotoProblemDialog(
          icon: Icons.photo_size_select_small,
          title: 'Resolusi Foto Terlalu Kecil',
          message: e.message,
        );
      }
    } on SessionExpiredException {
      // sudah dialihkan ke halaman Masuk
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          behavior: SnackBarBehavior.floating,
          backgroundColor: BatakColors.black,
          content: Row(
            children: [
              const Icon(Icons.error_outline, color: Colors.white),
              const SizedBox(width: 12),
              Expanded(child: Text(_errorText(e))),
            ],
          ),
        ),
      );
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  String _errorText(Object e) {
    final s = e.toString();
    if (e is SocketException || s.contains('ClientException') || s.contains('SocketException')) {
      return 'Tidak dapat terhubung ke server. Pastikan HP dan laptop memakai Wi-Fi yang sama.';
    }
    if (e is TimeoutException) return 'Server terlalu lama merespons. Coba lagi.';
    return s.replaceFirst('Exception: ', '');
  }

  void _showPhotoProblemDialog({required IconData icon, required String title, required String message}) {
    showDialog(
      context: context,
      builder: (ctx) => Dialog(
        insetPadding: const EdgeInsets.symmetric(horizontal: 28),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        clipBehavior: Clip.antiAlias,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: double.infinity,
              color: BatakColors.black,
              padding: const EdgeInsets.only(top: 20),
              child: Column(
                children: [
                  Container(
                    width: 64,
                    height: 64,
                    decoration: BoxDecoration(
                      color: BatakColors.red,
                      shape: BoxShape.circle,
                      border: Border.all(color: Colors.white, width: 2),
                    ),
                    child: Icon(icon, color: Colors.white, size: 32),
                  ),
                  const SizedBox(height: 16),
                  const GorgaBand(height: 12),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 20, 24, 8),
              child: Column(
                children: [
                  Text(
                    title,
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: BatakColors.black),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    message,
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontSize: 14, height: 1.4, color: Color(0xFF48484A)),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  ElevatedButton.icon(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: BatakColors.red,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                    ),
                    icon: const Icon(Icons.photo_camera),
                    label: const Text('Foto Ulang'),
                    onPressed: () {
                      Navigator.pop(ctx);
                      _pick(ImageSource.camera);
                    },
                  ),
                  const SizedBox(height: 8),
                  TextButton(
                    style: TextButton.styleFrom(foregroundColor: BatakColors.black),
                    onPressed: () => Navigator.pop(ctx),
                    child: const Text('Tutup'),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showHelpDialog() {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        title: const Row(
          children: [
            Icon(Icons.info_outline, color: Color(0xFF8B1E2D)),
            SizedBox(width: 8),
            Text(
              'Panduan Mata Tonun',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
          ],
        ),
        content: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text(
                'Langkah Penggunaan:',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  fontSize: 14,
                  color: Color(0xFF1C1C1E),
                ),
              ),
              const SizedBox(height: 6),
              const Text('1. Ambil foto Ulos via Kamera atau pilih dari Galeri.'),
              const Text('2. Tekan tombol "Periksa Tenunan" untuk analisis AI.'),
              const Text('3. Lihat status kelulusan (Lolos / Tidak Lolos) beserta kotak cacat (#1, #2) dan persentasenya.'),
              const Text('4. Hasil hanya berlaku untuk bagian kain yang terlihat di foto. Untuk kain panjang, foto dan periksa per bagian; periksa juga sisi belakang kain.'),
              const Divider(height: 24),
              const Text(
                'Jenis Cacat yang Dideteksi:',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  fontSize: 14,
                  color: Color(0xFF1C1C1E),
                ),
              ),
              const SizedBox(height: 6),
              _buildDefectHelpItem(
                'Lidi Lepas',
                'Titik bilah lidi pada tenunan yang patah, lepas, atau mencuat.',
              ),
              _buildDefectHelpItem(
                'Warna Tidak Konsisten',
                'Perbedaan gradasi atau warna benang yang belang/tidak rata.',
              ),
              _buildDefectHelpItem(
                'Motif Tidak Simetris',
                'Pola ragam hias tenunan yang tidak sejajar atau miring.',
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text(
              'Mengerti',
              style: TextStyle(
                color: Color(0xFF8B1E2D),
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDefectHelpItem(String title, String desc) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('• ', style: TextStyle(fontWeight: FontWeight.bold)),
          Expanded(
            child: RichText(
              text: TextSpan(
                style: const TextStyle(fontSize: 13, color: Colors.black87),
                children: [
                  TextSpan(
                    text: '$title: ',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  TextSpan(text: desc),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTipItem({required String number, required String text}) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 20,
          height: 20,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: const Color(0xFF8B1E2D).withOpacity(0.12),
            shape: BoxShape.circle,
          ),
          child: Text(
            number,
            style: const TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.bold,
              color: Color(0xFF8B1E2D),
            ),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            text,
            style: const TextStyle(fontSize: 13, color: Colors.black87, height: 1.3),
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: batakAppBar(
        title: 'Mata Tonun',
        actions: [
          IconButton(
            icon: const Icon(Icons.help_outline),
            tooltip: 'Panduan Penggunaan',
            onPressed: _showHelpDialog,
          ),
          IconButton(
            icon: const Icon(Icons.history),
            tooltip: 'Riwayat Pemeriksaan',
            onPressed: () => Navigator.push(
              context,
              MaterialPageRoute(builder: (_) => const HistoryScreen()),
            ),
          ),
          IconButton(
            icon: const Icon(Icons.logout),
            tooltip: 'Keluar',
            onPressed: _confirmLogout,
          ),
        ],
      ),
      body: GorgaBackground(
        child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Kepala halaman bercorak
            Container(
              decoration: BoxDecoration(
                color: BatakColors.black,
                borderRadius: BorderRadius.circular(10),
              ),
              clipBehavior: Clip.antiAlias,
              child: Column(
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(14, 14, 14, 12),
                    child: Row(
                      children: [
                        const UlosLogo(size: 52),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'Pemeriksaan Mutu Ulos',
                                style: TextStyle(
                                  color: BatakColors.white,
                                  fontSize: 17,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                              const SizedBox(height: 4),
                              const Text(
                                'Deteksi lidi lepas, warna tidak konsisten, dan motif tidak simetris',
                                style: TextStyle(color: Colors.white70, fontSize: 12.5, height: 1.3),
                              ),
                              if (AuthService.name != null) ...[
                                const SizedBox(height: 6),
                                Text(
                                  'Masuk sebagai ${AuthService.name}',
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(color: Colors.white54, fontSize: 12),
                                ),
                              ],
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const GorgaBand(height: 10),
                ],
              ),
            ),
            const SizedBox(height: 14),
            // Area Foto / Placeholder
            Container(
              height: 270,
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(
                  color: _image == null ? const Color(0xFFD1D1D6) : const Color(0xFF8B1E2D),
                  width: _image == null ? 1.5 : 2,
                ),
              ),
              clipBehavior: Clip.antiAlias,
              child: _image == null
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              Icons.photo_camera_outlined,
                              size: 52,
                              color: Colors.grey.shade400,
                            ),
                            const SizedBox(height: 12),
                            const Text(
                              'Belum Ada Foto Ulos',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.bold,
                                color: Color(0xFF1C1C1E),
                              ),
                            ),
                            const SizedBox(height: 6),
                            const Text(
                              'Ambil foto lewat kamera atau pilih dari galeri untuk memulai pemeriksaan cacat kain.',
                              textAlign: TextAlign.center,
                              style: TextStyle(
                                fontSize: 13,
                                color: Colors.black54,
                              ),
                            ),
                          ],
                        ),
                      ),
                    )
                  : Stack(
                      fit: StackFit.expand,
                      children: [
                        Image.file(_image!, fit: BoxFit.contain),
                        Positioned(
                          top: 8,
                          right: 8,
                          child: InkWell(
                            onTap: _loading ? null : () => setState(() => _image = null),
                            child: Container(
                              padding: const EdgeInsets.all(6),
                              decoration: const BoxDecoration(
                                color: Colors.black54,
                                shape: BoxShape.circle,
                              ),
                              child: const Icon(
                                Icons.close,
                                color: Colors.white,
                                size: 18,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
            ),
            const SizedBox(height: 14),

            // Tombol Kamera & Galeri
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _loading ? null : () => _pick(ImageSource.camera),
                    icon: const Icon(Icons.camera_alt),
                    label: const Text('Kamera'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _loading ? null : () => _pick(ImageSource.gallery),
                    icon: const Icon(Icons.photo_library),
                    label: const Text('Galeri'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),

            // Tombol Aksi Periksa
            FilledButton.icon(
              onPressed: (_image == null || _loading) ? null : _check,
              icon: _loading
                  ? const SizedBox(
                      height: 18,
                      width: 18,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Icon(Icons.search),
              label: Text(_loading ? 'Memeriksa Kain...' : 'Periksa Tenunan'),
            ),
            const SizedBox(height: 8),
            const Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.info_outline, size: 15, color: Colors.black54),
                SizedBox(width: 6),
                Expanded(
                  child: Text(
                    'Aplikasi hanya memeriksa cacat pada kain ulos. Foto selain ulos dapat memberikan hasil yang tidak tepat.',
                    style: TextStyle(fontSize: 12, color: Colors.black54, height: 1.3),
                  ),
                ),
              ],
            ),

            if (_image == null) ...[
              const SizedBox(height: 6),
              const Center(
                child: Text(
                  '*Pilih atau ambil foto kain terlebih dahulu',
                  style: TextStyle(fontSize: 12, color: Colors.black45),
                ),
              ),
            ],

            const SizedBox(height: 18),

            // Kartu Petunjuk Pengambilan Foto
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white,
                border: const Border(
                  left: BorderSide(color: BatakColors.red, width: 4),
                  top: BorderSide(color: BatakColors.border),
                  right: BorderSide(color: BatakColors.border),
                  bottom: BorderSide(color: BatakColors.border),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Row(
                    children: [
                      Icon(Icons.lightbulb_outline, size: 20, color: Color(0xFF8B1E2D)),
                      SizedBox(width: 8),
                      Text(
                        'Petunjuk Pengambilan Foto',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.bold,
                          color: Color(0xFF1C1C1E),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  _buildTipItem(
                    number: '1',
                    text: 'Gantung atau bentangkan kain Ulos sehingga seluruh lebar kain terlihat dalam foto.',
                  ),
                  const SizedBox(height: 8),
                  _buildTipItem(
                    number: '2',
                    text: 'Pastikan pencahayaan terang dan merata (hindari bayangan atau pantulan).',
                  ),
                  const SizedBox(height: 8),
                  _buildTipItem(
                    number: '3',
                    text: 'Arahkan kamera ke bagian tengah kain.',
                  ),
                  const SizedBox(height: 8),
                  _buildTipItem(
                    number: '4',
                    text: 'Jika kain tidak muat dalam satu foto, periksa per bagian hingga seluruh kain dan kedua sisinya terperiksa.',
                  ),
                  const SizedBox(height: 8),
                  _buildTipItem(
                    number: '5',
                    text: 'Gunakan foto langsung dari kamera. Foto dengan sisi terpanjang kurang dari 640 piksel tidak dapat diperiksa.',
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
      ),
    );
  }
}
