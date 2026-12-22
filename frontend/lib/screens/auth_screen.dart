import 'package:flutter/material.dart';
import '../api.dart';
import '../widgets/common.dart';
import 'home_screen.dart';

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});
  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  final name = TextEditingController(), email = TextEditingController(), pass = TextEditingController();
  bool register = false, busy = false;

  Future<void> submit() async {
    setState(() => busy = true);
    try {
      register ? await Api.register(name.text.trim(), email.text.trim(), pass.text) : await Api.login(email.text.trim(), pass.text);
      if (!mounted) return;
      Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const HomeScreen()));
    } catch (e) {
      if (mounted) toast(context, e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        body: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 420),
            child: ListView(padding: const EdgeInsets.all(24), shrinkWrap: true, children: [
              const Text('DHANOVA', textAlign: TextAlign.center, style: TextStyle(fontSize: 32, fontWeight: FontWeight.bold)),
              const Text('Plan • Finance • Monitor • Recover', textAlign: TextAlign.center),
              const SizedBox(height: 24),
              if (register) field(name, 'Name'),
              field(email, 'Email'),
              field(pass, 'Password', obscure: true),
              const SizedBox(height: 12),
              FilledButton(onPressed: busy ? null : submit, child: Text(register ? 'Create account' : 'Login')),
              TextButton(onPressed: () => setState(() => register = !register), child: Text(register ? 'Have an account? Login' : 'New here? Register')),
            ]),
          ),
        ),
      );
}
