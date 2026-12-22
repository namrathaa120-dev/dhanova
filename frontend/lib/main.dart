import 'package:flutter/material.dart';
import 'api.dart';
import 'screens/auth_screen.dart';
import 'screens/home_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Api.loadToken();
  runApp(const DhanovaApp());
}

class DhanovaApp extends StatelessWidget {
  const DhanovaApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'DHANOVA',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(colorSchemeSeed: const Color(0xFF2E7D32), useMaterial3: true),
        home: Api.token == null ? const AuthScreen() : const HomeScreen(),
      );
}
