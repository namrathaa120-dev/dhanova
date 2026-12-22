import 'package:flutter/material.dart';
import '../api.dart';
import '../widgets/common.dart';
import 'auth_screen.dart';
import 'business_form.dart';
import 'business_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late Future<dynamic> future = Api.get('/businesses');
  void reload() => setState(() => future = Api.get('/businesses'));

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('My Businesses'), actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () async {
              await Api.logout();
              if (context.mounted) Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const AuthScreen()));
            },
          )
        ]),
        floatingActionButton: FloatingActionButton.extended(
          icon: const Icon(Icons.add),
          label: const Text('New business'),
          onPressed: () async {
            await Navigator.push(context, MaterialPageRoute(builder: (_) => const BusinessForm()));
            reload();
          },
        ),
        body: FutureBuilder(
          future: future,
          builder: (c, s) {
            if (s.hasError) return Center(child: Text('${s.error}'));
            if (!s.hasData) return const Center(child: CircularProgressIndicator());
            final list = s.data as List;
            if (list.isEmpty) return const Center(child: Text('No businesses yet. Tap "New business" to plan one.'));
            return ListView(
              padding: const EdgeInsets.all(12),
              children: [
                for (final b in list)
                  Card(
                    child: ListTile(
                      title: Text(b['name']),
                      subtitle: Text('${b['category']} • ${b['village']}, ${b['district']}\nInvestment ${rs(b['investment'])} • Twin v${b['twin_version']}'),
                      isThreeLine: true,
                      trailing: IconButton(
                        icon: const Icon(Icons.delete_outline),
                        onPressed: () async {
                          await Api.delete('/businesses/${b['id']}');
                          reload();
                        },
                      ),
                      onTap: () async {
                        await Navigator.push(context, MaterialPageRoute(builder: (_) => BusinessScreen(business: b)));
                        reload();
                      },
                    ),
                  ),
              ],
            );
          },
        ),
      );
}
