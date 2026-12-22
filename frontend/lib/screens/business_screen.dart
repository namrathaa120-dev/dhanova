import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import '../api.dart';
import '../widgets/common.dart';

class BusinessScreen extends StatefulWidget {
  final Map<String, dynamic> business;
  const BusinessScreen({super.key, required this.business});
  @override
  State<BusinessScreen> createState() => _BusinessScreenState();
}

class _BusinessScreenState extends State<BusinessScreen> {
  late final int id = widget.business['id'];
  @override
  Widget build(BuildContext context) => DefaultTabController(
        length: 4,
        child: Scaffold(
          appBar: AppBar(
            title: Text(widget.business['name']),
            bottom: const TabBar(isScrollable: true, tabs: [
              Tab(text: 'Plan'), Tab(text: 'Finance'), Tab(text: 'Monitor'), Tab(text: 'Recover'),
            ]),
          ),
          body: TabBarView(children: [PlanTab(id: id), FinanceTab(id: id), MonitorTab(id: id), RecoverTab(id: id)]),
        ),
      );
}

/// Small helper: loads JSON, shows spinner/error, rebuilds on reload.
class Loader extends StatefulWidget {
  final String path;
  final Widget Function(BuildContext, dynamic, VoidCallback) builder;
  const Loader(this.path, this.builder, {super.key});
  @override
  State<Loader> createState() => _LoaderState();
}

class _LoaderState extends State<Loader> {
  late Future<dynamic> f = Api.get(widget.path);
  void reload() => setState(() => f = Api.get(widget.path));
  @override
  Widget build(BuildContext context) => FutureBuilder(
        future: f,
        builder: (c, s) {
          if (s.hasError) return Center(child: Padding(padding: const EdgeInsets.all(16), child: Text('${s.error}')));
          if (!s.hasData) return const Center(child: CircularProgressIndicator());
          return widget.builder(c, s.data, reload);
        },
      );
}

class PlanTab extends StatelessWidget {
  final int id;
  const PlanTab({super.key, required this.id});
  @override
  Widget build(BuildContext context) => Loader('/businesses/$id/simulate', (c, d, _) {
        List<FlSpot> spots(String k) => [for (var i = 0; i < 12; i++) FlSpot(i + 1.0, (d[k][i] as num).toDouble())];
        LineChartBarData line(String k, Color col) => LineChartBarData(spots: spots(k), color: col, dotData: const FlDotData(show: false), isCurved: true);
        return ListView(padding: const EdgeInsets.all(12), children: [
          Section('12-month net cash flow (Monte Carlo)', [
            SizedBox(
              height: 220,
              child: LineChart(LineChartData(
                lineBarsData: [line('monthly_p10', Colors.red), line('monthly_p50', Colors.green), line('monthly_p90', Colors.blue)],
                titlesData: const FlTitlesData(topTitles: AxisTitles(), rightTitles: AxisTitles()),
              )),
            ),
            const Text('Red = pessimistic (P10), green = median, blue = optimistic (P90)'),
          ]),
          Section('Risk summary', [
            Text('Chance of a loss-making month: ${pct(d['prob_negative_month'])}'),
            Text('Chance of a loss-making year: ${pct(d['prob_negative_year'])}'),
            Text('Expected annual net: ${rs(d['expected_annual_net'])}'),
            Text('Current EMI: ${rs(d['emi'])}'),
          ]),
          Section('Failure boundary', [
            Text('Survives a demand drop up to ${pct(d['failure_boundary']['max_demand_drop'])}'),
            Text('Survives a cost rise up to ${pct(d['failure_boundary']['max_cost_rise'])}'),
          ]),
          Section('Combined shock tests', [
            for (final s in d['shock_tests'])
              ListTile(dense: true, title: Text(s['scenario']), subtitle: Text('Loss-month chance ${pct(s['prob_negative_month'])}'), trailing: Text(rs(s['expected_annual_net']))),
          ]),
        ]);
      });
}

class FinanceTab extends StatefulWidget {
  final int id;
  const FinanceTab({super.key, required this.id});
  @override
  State<FinanceTab> createState() => _FinanceTabState();
}

class _FinanceTabState extends State<FinanceTab> {
  Map<String, dynamic>? rec;
  final risk = TextEditingController(text: '0.10'), tenure = TextEditingController(text: '36');
  bool busy = false;

  Future<void> run() async {
    setState(() => busy = true);
    try {
      final r = await Api.post('/businesses/${widget.id}/loan/recommend', {
        'risk_tolerance': double.tryParse(risk.text) ?? 0.1, 'tenure_months': int.tryParse(tenure.text) ?? 36,
      });
      setState(() => rec = r);
    } catch (e) {
      if (mounted) toast(context, e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> accept(Map o) async {
    try {
      await Api.post('/businesses/${widget.id}/loan/accept?scheme=${Uri.encodeComponent(o['name'])}&amount=${o['eligible_amount']}&tenure=${o['tenure']}');
      if (mounted) toast(context, 'Loan plan saved to your twin');
    } catch (e) {
      if (mounted) toast(context, e.toString());
    }
  }

  @override
  Widget build(BuildContext context) => ListView(padding: const EdgeInsets.all(12), children: [
        Section('Reverse financing', [
          field(risk, 'Max chance of a loss-making month (0.10 = 10%)', number: true),
          field(tenure, 'Preferred tenure (months)', number: true),
          FilledButton(onPressed: busy ? null : run, child: const Text('Find sustainable loan')),
        ]),
        if (rec != null) ...[
          Section('Result', [
            Text('Safe EMI: ${rs(rec!['safe_emi'])}/month'),
            Text('Capital needed: ${rs(rec!['capital_needed'])}'),
            Text(rec!['message']),
          ]),
          for (final o in rec!['options'])
            Card(
              child: ListTile(
                title: Text('${o['name']} — ${rs(o['eligible_amount'])}'),
                subtitle: Text('${o['rate']}% • ${o['tenure']} months • EMI ${rs(o['emi'])}\n${o['for']}'),
                isThreeLine: true,
                trailing: TextButton(onPressed: () => accept(o), child: const Text('Choose')),
              ),
            ),
          const Text('Scheme figures are indicative; confirm with your bank.', style: TextStyle(fontSize: 12)),
        ],
      ]);
}

class MonitorTab extends StatefulWidget {
  final int id;
  const MonitorTab({super.key, required this.id});
  @override
  State<MonitorTab> createState() => _MonitorTabState();
}

class _MonitorTabState extends State<MonitorTab> {
  final m = TextEditingController(), u = TextEditingController(), r = TextEditingController(), cst = TextEditingController();
  int version = 0;

  Future<void> add() async {
    try {
      await Api.post('/businesses/${widget.id}/actuals', {
        'month_index': int.tryParse(m.text) ?? 0, 'units_sold': double.tryParse(u.text) ?? 0,
        'revenue': double.tryParse(r.text) ?? 0, 'cost': double.tryParse(cst.text) ?? 0,
      });
      for (final x in [m, u, r, cst]) {
        x.clear();
      }
      setState(() => version++);
    } catch (e) {
      if (mounted) toast(context, e.toString());
    }
  }

  @override
  Widget build(BuildContext context) => ListView(padding: const EdgeInsets.all(12), children: [
        Section('Add monthly actuals', [
          field(m, 'Month number (1 = first month)', number: true),
          field(u, 'Units sold', number: true),
          field(r, 'Revenue (₹)', number: true),
          field(cst, 'Total cost (₹)', number: true),
          FilledButton(onPressed: add, child: const Text('Save month')),
        ]),
        SizedBox(
          height: 520,
          child: Loader('/businesses/${widget.id}/monitor?v=$version', (c, d, _) {
            final rows = d['rows'] as List;
            if (rows.isEmpty) return const Center(child: Text('No data yet'));
            final bad = d['status'] == 'distress';
            return ListView(children: [
              Card(
                color: bad ? Colors.red.shade50 : Colors.green.shade50,
                child: ListTile(
                  leading: Icon(bad ? Icons.warning_amber : Icons.check_circle, color: bad ? Colors.red : Colors.green),
                  title: Text(bad ? 'Early risk alert' : 'On track'),
                  subtitle: Text((d['alerts'] as List).join('\n')),
                ),
              ),
              for (final dg in d['diagnosis']) ListTile(dense: true, title: Text(dg['driver']), subtitle: Text(dg['detail'])),
              for (final x in rows)
                ListTile(
                  dense: true,
                  title: Text('Month ${x['month']}: actual ${rs(x['actual_net'])} vs predicted ${rs(x['predicted_net'])}'),
                  trailing: Text('${x['deviation_pct']}%', style: TextStyle(color: (x['deviation_pct'] as num) < -20 ? Colors.red : Colors.green)),
                ),
            ]);
          }),
        ),
      ]);
}

class RecoverTab extends StatelessWidget {
  final int id;
  const RecoverTab({super.key, required this.id});
  @override
  Widget build(BuildContext context) => Loader('/businesses/$id/recover', (c, d, reload) => ListView(padding: const EdgeInsets.all(12), children: [
        Section('Why cash flow slipped', [
          for (final x in d['diagnosis']) ListTile(dense: true, title: Text(x['driver']), subtitle: Text(x['detail'])),
        ]),
        Section('Recovery options (best first)', [
          for (final o in d['options'])
            ListTile(
              dense: true,
              title: Text(o['option']),
              subtitle: Text('EMI ${rs(o['emi'])} • loss-month chance ${pct(o['prob_negative_month'])}'),
              trailing: Text(rs(o['expected_annual_net'])),
            ),
        ]),
        FilledButton.icon(
          icon: const Icon(Icons.sync),
          label: const Text('Update digital twin from actuals'),
          onPressed: () async {
            try {
              final r = await Api.post('/businesses/$id/twin/update');
              if (c.mounted) toast(c, 'Twin updated to v${r['twin_version']}');
              reload();
            } catch (e) {
              if (c.mounted) toast(c, e.toString());
            }
          },
        ),
      ]));
}
