// Ornamen gorga, digambar pakai CustomPainter (tanpa file gambar).
import 'package:flutter/material.dart';

class BatakColors {
  // warna Batak: merah, hitam, putih
  static const Color red = Color(0xFF8B1E2D);
  static const Color black = Color(0xFF1C1C1E);
  static const Color white = Color(0xFFFFFFFF);
  static const Color background = Color(0xFFF7F5F4);
  static const Color border = Color(0xFFE3DEDC);
}

/// Pita ornamen berulang: garis putih tipis, deretan segitiga merah-putih
/// (seperti motif "gigi" pada tepi gorga), di atas dasar hitam.
class GorgaBand extends StatelessWidget {
  const GorgaBand({super.key, this.height = 12});
  final double height;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: height,
      width: double.infinity,
      child: CustomPaint(painter: _GorgaBandPainter()),
    );
  }
}

class _GorgaBandPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final h = size.height;
    final line = h * 0.12;
    canvas.drawRect(Offset.zero & size, Paint()..color = BatakColors.black);

    final white = Paint()..color = BatakColors.white;
    final red = Paint()..color = BatakColors.red;
    canvas.drawRect(Rect.fromLTWH(0, line, size.width, line * 0.7), white);
    canvas.drawRect(Rect.fromLTWH(0, h - line * 1.7, size.width, line * 0.7), white);

    final top = line * 2.2;
    final bottom = h - line * 2.2;
    final w = (bottom - top) * 1.6; // lebar satu segitiga
    var i = 0;
    for (double x = -w / 2; x < size.width + w; x += w / 2, i++) {
      final up = i.isEven;
      final p = Path()
        ..moveTo(x, up ? bottom : top)
        ..lineTo(x + w / 2, up ? top : bottom)
        ..lineTo(x + w, up ? bottom : top)
        ..close();
      canvas.drawPath(p, up ? red : white);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Latar belakang dengan kisi belah ketupat yang sangat samar,
/// terinspirasi dari pola belah ketupat pada kain ulos.
class GorgaBackground extends StatelessWidget {
  const GorgaBackground({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      painter: _DiamondLatticePainter(),
      child: child,
    );
  }
}

class _DiamondLatticePainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(Offset.zero & size, Paint()..color = BatakColors.background);
    final stroke = Paint()
      ..color = BatakColors.red.withValues(alpha: 0.06)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1;
    final dot = Paint()..color = BatakColors.black.withValues(alpha: 0.05);
    const s = 28.0; // jarak kisi
    for (double y = 0; y < size.height + s; y += s) {
      for (double x = 0; x < size.width + s; x += s) {
        final cx = x + ((y / s).round().isOdd ? s / 2 : 0);
        final p = Path()
          ..moveTo(cx, y - s / 2)
          ..lineTo(cx + s / 2, y)
          ..lineTo(cx, y + s / 2)
          ..lineTo(cx - s / 2, y)
          ..close();
        canvas.drawPath(p, stroke);
        canvas.drawCircle(Offset(cx, y), 1.4, dot);
      }
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Logo aplikasi: belah ketupat bertingkat (motif ulos) dalam kotak hitam,
/// dengan tanda centang putih di tengah sebagai simbol "lolos QC".
class UlosLogo extends StatelessWidget {
  const UlosLogo({super.key, this.size = 40});
  final double size;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: CustomPaint(painter: _UlosLogoPainter()),
    );
  }
}

class _UlosLogoPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final c = Offset(s / 2, s / 2);
    final bg = RRect.fromRectAndRadius(Offset.zero & size, Radius.circular(s * 0.22));
    canvas.drawRRect(bg, Paint()..color = BatakColors.black);

    Path diamond(double r) => Path()
      ..moveTo(c.dx, c.dy - r)
      ..lineTo(c.dx + r, c.dy)
      ..lineTo(c.dx, c.dy + r)
      ..lineTo(c.dx - r, c.dy)
      ..close();

    canvas.drawPath(diamond(s * 0.36), Paint()..color = BatakColors.white);
    canvas.drawPath(diamond(s * 0.30), Paint()..color = BatakColors.red);
    canvas.drawPath(
      diamond(s * 0.235),
      Paint()
        ..color = BatakColors.white
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.025,
    );

    // gigi segitiga kecil di empat sisi luar (ornamen gorga)
    final tooth = Paint()..color = BatakColors.red;
    final t = s * 0.05;
    for (final o in [
      Offset(c.dx, s * 0.09), Offset(c.dx, s - s * 0.09),
      Offset(s * 0.09, c.dy), Offset(s - s * 0.09, c.dy),
    ]) {
      canvas.drawPath(
        Path()
          ..moveTo(o.dx, o.dy - t)
          ..lineTo(o.dx + t, o.dy)
          ..lineTo(o.dx, o.dy + t)
          ..lineTo(o.dx - t, o.dy)
          ..close(),
        tooth,
      );
    }

    // tanda centang
    final check = Path()
      ..moveTo(c.dx - s * 0.10, c.dy + s * 0.005)
      ..lineTo(c.dx - s * 0.025, c.dy + s * 0.08)
      ..lineTo(c.dx + s * 0.11, c.dy - s * 0.08);
    canvas.drawPath(
      check,
      Paint()
        ..color = BatakColors.white
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * 0.06
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// AppBar seragam untuk semua halaman: merah dengan pita gorga di bawahnya.
PreferredSizeWidget batakAppBar({
  required String title,
  List<Widget>? actions,
  bool showLogo = false,
}) {
  return AppBar(
    titleSpacing: showLogo ? 0 : null,
    leading: showLogo
        ? const Padding(
            padding: EdgeInsets.all(10),
            child: UlosLogo(size: 36),
          )
        : null,
    title: Text(title),
    actions: actions,
    bottom: const PreferredSize(
      preferredSize: Size.fromHeight(12),
      child: GorgaBand(height: 12),
    ),
  );
}
