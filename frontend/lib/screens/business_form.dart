import 'package:flutter/material.dart';
import '../api.dart';
import '../widgets/common.dart';

class BusinessForm extends StatefulWidget {
  const BusinessForm({super.key});
  @override
  State<BusinessForm> createState() => _BusinessFormState();
}

class _BusinessFormState extends State<BusinessForm> {
  final c = {for (final k in ['name', 'category', 'village', 'district', 'investment', 'unit_price', 'base_units', 'unit_cost', 'fixed_cost', 'population', 'competitors']) k: TextEditingController()};
  Map<String, dynamic>? market;

  double n(String k) => double.tryParse(c[k]!.text) ?? 0;

  Future<void> analyze() async {
    try {
      final r = await Api.post('/market/analyze', {
        'category': c['category']!.text, 'district': c['district']!.text,
        'population_nearby': n('population').toInt(), 'competitors_nearby': n('competitors').toInt(), 'local_price': n('unit_price'),
      });
      setState(() => market = r);
      if (n('base_units') == 0) c['base_units']!.text = '${r['expected_units_per_month']}';
    } catch (e) {
      if (mounted) toast(context, e.toString());
    }
  }

  Future<void> save() async {
    try {
      await Api.post('/businesses', {
        'name': c['name']!.text, 'category': c['category']!.text, 'village': c['village']!.text, 'district': c['district']!.text,
        'investment': n('investment'), 'unit_price': n('unit_price'), 'base_units': n('base_units'),
        'unit_cost': n('unit_cost'), 'fixed_cost': n('fixed_cost'),
      });
      if (mounted) Navigator.pop(context);
    } catch (e) {
      if (mounted) toast(context, e.toString());
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Create Digital Twin')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          field(c['name']!, 'Business name'),
          field(c['category']!, 'Category (dairy, grocery, tailoring, poultry...)'),
          field(c['village']!, 'Village / town'),
          field(c['district']!, 'District'),
          field(c['investment']!, 'Capital needed (₹)', number: true),
          field(c['unit_price']!, 'Selling price per unit (₹)', number: true),
          field(c['unit_cost']!, 'Variable cost per unit (₹)', number: true),
          field(c['fixed_cost']!, 'Fixed cost per month (₹)', number: true),
          const Divider(),
          const Text('Local market check (optional)', style: TextStyle(fontWeight: FontWeight.bold)),
          field(c['population']!, 'Population nearby', number: true),
          field(c['competitors']!, 'Competitors nearby', number: true),
          OutlinedButton(onPressed: analyze, child: const Text('Analyze local demand')),
          if (market != null)
            Section('Market result', [
              Text('Feasibility: ${market!['feasibility']}'),
              Text('Expected units/month: ${market!['expected_units_per_month']}'),
              Text('Competitors per 1000 people: ${market!['competitors_per_1000_people']}'),
            ]),
          field(c['base_units']!, 'Expected units per month', number: true),
          const SizedBox(height: 8),
          FilledButton(onPressed: save, child: const Text('Create twin')),
        ]),
      );
}
