import 'package:flutter/material.dart';
import '../models/check_result.dart';

Color defectColor(String defect) {
  switch (defect) {
    case 'lidi lepas':
      return const Color(0xFFE65100); // Deep Orange
    case 'warna tidak konsisten':
      return const Color(0xFF0277BD); // Deep Blue / Cyan
    default:
      return const Color(0xFFC2185B); // Crimson / Rose (motif tidak simetris)
  }
}

class ResultScreen extends StatefulWidget {
  final CheckResult result;
  const ResultScreen({super.key, required this.result});

  @override
  State<ResultScreen> createState() => _ResultScreenState();
}

class _ResultScreenState extends State<ResultScreen> {
  int? _selectedIdx;

  @override
  Widget build(BuildContext context) {
    final passed = widget.result.passed;
    final statusColor = passed ? const Color(0xFF2E7D32) : const Color(0xFFB71C1C);

    return Scaffold(
      appBar: AppBar(title: const Text('Hasil QC')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Banner Status QC
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            decoration: BoxDecoration(
              color: passed ? const Color(0xFFE8F5E9) : const Color(0xFFFFEBEE),
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: statusColor, width: 1.5),
            ),
            child: Row(
              children: [
                Icon(
                  passed ? Icons.check_circle : Icons.cancel,
                  color: statusColor,
                  size: 30,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        widget.result.status.toUpperCase(),
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                          color: statusColor,
                        ),
                      ),
                      Text(
                        passed
                            ? 'Kain memenuhi standar mutu.'
                            : 'Ditemukan ${widget.result.detections.length} titik cacat tenunan.',
                        style: TextStyle(
                          fontSize: 13,
                          color: Colors.grey.shade800,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),

          // Foto dengan Bounding Box & Label Persentase
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: Container(
              color: Colors.black12,
              child: Stack(
                children: [
                  Image.network(
                    widget.result.imageUrl,
                    width: double.infinity,
                    fit: BoxFit.fitWidth,
                    loadingBuilder: (context, child, progress) {
                      if (progress == null) return child;
                      return Container(
                        height: 250,
                        alignment: Alignment.center,
                        child: const CircularProgressIndicator(strokeWidth: 2.5),
                      );
                    },
                    errorBuilder: (context, error, stackTrace) => Container(
                      height: 220,
                      color: Colors.grey.shade200,
                      child: const Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.broken_image, size: 48, color: Colors.grey),
                            SizedBox(height: 8),
                            Text(
                              'Gagal memuat foto',
                              style: TextStyle(color: Colors.black54),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                  Positioned.fill(
                    child: CustomPaint(
                      painter: BoxPainter(
                        widget.result.detections,
                        selectedIndex: _selectedIdx,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),

          // Daftar Cacat Terdeteksi
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Daftar Cacat Terdeteksi',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF1C1C1E),
                ),
              ),
              if (widget.result.detections.isNotEmpty)
                Text(
                  '${widget.result.detections.length} titik',
                  style: const TextStyle(fontSize: 13, color: Colors.black54),
                ),
            ],
          ),
          const SizedBox(height: 8),

          if (widget.result.detections.isEmpty)
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.grey.shade300),
              ),
              child: const Center(
                child: Text(
                  'Tidak ada cacat yang terdeteksi pada kain ulos ini.',
                  style: TextStyle(color: Colors.black54),
                ),
              ),
            )
          else ...[
            const Padding(
              padding: EdgeInsets.only(bottom: 6),
              child: Text(
                'Ketuk item untuk menyorot posisi cacat pada foto:',
                style: TextStyle(fontSize: 12, color: Colors.black54),
              ),
            ),
            for (int i = 0; i < widget.result.detections.length; i++) ...[
              _buildDefectItem(
                detection: widget.result.detections[i],
                index: i,
                isSelected: _selectedIdx == i,
              ),
              const SizedBox(height: 6),
            ],
          ],

          const SizedBox(height: 12),
          Text(
            'Model AI: ${widget.result.modelVersion}',
            style: const TextStyle(color: Colors.black45, fontSize: 12),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }

  Widget _buildDefectItem({
    required Detection detection,
    required int index,
    required bool isSelected,
  }) {
    final color = defectColor(detection.defect);
    final percent = (detection.confidence * 100).round();
    final isLowConfidence = detection.confidence < 0.5;

    return InkWell(
      onTap: () {
        setState(() {
          _selectedIdx = (_selectedIdx == index) ? null : index;
        });
      },
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: isSelected ? color.withOpacity(0.08) : Colors.white,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: isSelected ? color : Colors.grey.shade300,
            width: isSelected ? 2 : 1,
          ),
        ),
        child: Row(
          children: [
            // Nomor Urut
            Container(
              width: 28,
              height: 28,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: color,
                borderRadius: BorderRadius.circular(6),
              ),
              child: Text(
                '#${index + 1}',
                style: const TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                  fontSize: 12,
                ),
              ),
            ),
            const SizedBox(width: 12),

            // Nama Cacat & Catatan
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    detection.defect,
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF1C1C1E),
                    ),
                  ),
                  if (isLowConfidence)
                    const Text(
                      'Perlu dicek manual',
                      style: TextStyle(
                        fontSize: 11,
                        color: Colors.deepOrange,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                ],
              ),
            ),

            // Persentase
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
              decoration: BoxDecoration(
                color: isSelected ? color : Colors.grey.shade100,
                borderRadius: BorderRadius.circular(6),
              ),
              child: Text(
                '$percent%',
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.bold,
                  color: isSelected ? Colors.white : Colors.black87,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class BoxPainter extends CustomPainter {
  final List<Detection> detections;
  final int? selectedIndex;

  BoxPainter(this.detections, {this.selectedIndex});

  @override
  void paint(Canvas canvas, Size size) {
    for (int i = 0; i < detections.length; i++) {
      final d = detections[i];
      final isSelected = selectedIndex == i;
      final color = defectColor(d.defect);

      final rect = Rect.fromLTRB(
        d.box[0] * size.width,
        d.box[1] * size.height,
        d.box[2] * size.width,
        d.box[3] * size.height,
      );

      // 1. Lapisan transparan (fill) di dalam area cacat
      final fillPaint = Paint()
        ..style = PaintingStyle.fill
        ..color = color.withOpacity(isSelected ? 0.35 : 0.18);
      canvas.drawRect(rect, fillPaint);

      // 2. Garis batas kotak (stroke)
      final strokePaint = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = isSelected ? 3.5 : 2.5
        ..color = isSelected ? Colors.white : color;
      canvas.drawRect(rect, strokePaint);

      if (isSelected) {
        // Outline tambahan luar jika sedang di-highlight
        final outerPaint = Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.5
          ..color = color;
        canvas.drawRect(rect.inflate(2), outerPaint);
      }

      // 3. Label Nomor & Persentase Akurasi di pojok atas kotak
      final percent = (d.confidence * 100).round();
      final labelText = '#${i + 1} $percent%';

      final textSpan = TextSpan(
        text: labelText,
        style: const TextStyle(
          color: Colors.white,
          fontSize: 11,
          fontWeight: FontWeight.bold,
        ),
      );

      final textPainter = TextPainter(
        text: textSpan,
        textDirection: TextDirection.ltr,
      )..layout();

      const paddingH = 4.0;
      const paddingV = 2.0;
      final badgeW = textPainter.width + (paddingH * 2);
      final badgeH = textPainter.height + (paddingV * 2);

      // Posisi badge: di atas garis kotak, atau di dalam jika terlalu mepet tepi atas
      double badgeX = rect.left;
      double badgeY = rect.top - badgeH;
      if (badgeY < 0) {
        badgeY = rect.top;
      }
      if (badgeX + badgeW > size.width) {
        badgeX = size.width - badgeW;
      }

      final badgeRect = RRect.fromRectAndRadius(
        Rect.fromLTWH(badgeX, badgeY, badgeW, badgeH),
        const Radius.circular(4),
      );

      final badgePaint = Paint()
        ..color = isSelected ? Colors.black87 : color
        ..style = PaintingStyle.fill;
      canvas.drawRRect(badgeRect, badgePaint);

      textPainter.paint(
        canvas,
        Offset(badgeX + paddingH, badgeY + paddingV),
      );
    }
  }

  @override
  bool shouldRepaint(covariant BoxPainter old) =>
      old.detections != detections || old.selectedIndex != selectedIndex;
}
