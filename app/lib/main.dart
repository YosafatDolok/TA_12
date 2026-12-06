import 'package:flutter/material.dart';
import 'screens/home_screen.dart';

void main() => runApp(const UlosQcApp());

class UlosQcApp extends StatelessWidget {
  const UlosQcApp({super.key});

  // Tiga Warna Batak (Tiga Bolit / Warna Gorga):
  // 1. Narara (Merah Batak) : Simbol kehidupan & keberanian
  // 2. Nabirong (Hitam)     : Simbol wibawa & ketegasan
  // 3. Nabontar (Putih)     : Simbol kemurnian & kejujuran
  static const Color batakRed = Color(0xFF8B1E2D);
  static const Color batakBlack = Color(0xFF1C1C1E);
  static const Color batakWhite = Color(0xFFFFFFFF);
  static const Color batakBg = Color(0xFFF9F9FA);

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Ulos QC',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        scaffoldBackgroundColor: batakBg,
        colorScheme: const ColorScheme(
          brightness: Brightness.light,
          primary: batakRed,
          onPrimary: batakWhite,
          secondary: batakBlack,
          onSecondary: batakWhite,
          error: Color(0xFFBA1A1A),
          onError: batakWhite,
          surface: batakWhite,
          onSurface: batakBlack,
        ),
        appBarTheme: const AppBarTheme(
          backgroundColor: batakRed,
          foregroundColor: batakWhite,
          elevation: 0,
          centerTitle: false,
          titleTextStyle: TextStyle(
            color: batakWhite,
            fontSize: 20,
            fontWeight: FontWeight.bold,
          ),
          iconTheme: IconThemeData(color: batakWhite),
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            backgroundColor: batakRed,
            foregroundColor: batakWhite,
            padding: const EdgeInsets.symmetric(vertical: 14),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8),
            ),
            textStyle: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
        outlinedButtonTheme: OutlinedButtonThemeData(
          style: OutlinedButton.styleFrom(
            foregroundColor: batakBlack,
            side: const BorderSide(color: Color(0xFFD1D1D6), width: 1.5),
            padding: const EdgeInsets.symmetric(vertical: 12),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8),
            ),
            textStyle: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
      ),
      home: const HomeScreen(),
    );
  }
}
