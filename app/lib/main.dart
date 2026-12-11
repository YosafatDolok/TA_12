import 'package:flutter/material.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';
import 'services/auth_service.dart';
import 'services/api_service.dart';
import 'widgets/batak_ornament.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await ApiService.loadServer(); // alamat server yang tersimpan
  await AuthService.load(); // token tersimpan -> langsung ke beranda
  runApp(const UlosQcApp());
}

class UlosQcApp extends StatelessWidget {
  const UlosQcApp({super.key});

  // warna Batak: merah, hitam, putih
  static const Color batakRed = BatakColors.red;
  static const Color batakBlack = BatakColors.black;
  static const Color batakWhite = BatakColors.white;
  static const Color batakBg = BatakColors.background;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Mata Tonun',
      navigatorKey: appNavigatorKey,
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
            side: const BorderSide(color: batakBlack, width: 1.2),
            backgroundColor: batakWhite,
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
      home: AuthService.isLoggedIn ? const HomeScreen() : const LoginScreen(),
    );
  }
}
