import 'dart:io';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../services/api_service.dart';
import 'result_screen.dart';
import 'history_screen.dart';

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
      maxWidth: 2000, // keeps the upload reasonably small
    );
    if (picked != null) setState(() => _image = File(picked.path));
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
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.toString().replaceFirst('Exception: ', ''))),
      );
    } finally {
      if (mounted) setState(() => _loading = false);
    }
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
              'Panduan Ulos QC',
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
      appBar: AppBar(
        title: const Text('Ulos QC'),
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
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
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
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: const Color(0xFFE5E5EA)),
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
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
