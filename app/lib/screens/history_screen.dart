import 'package:flutter/material.dart';
import '../widgets/batak_ornament.dart';
import '../models/check_result.dart';
import '../services/api_service.dart';
import 'result_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  static const int _perPage = 20;
  static const _filters = <String?, String>{
    null: 'Semua',
    'Lolos QC': 'Lolos QC',
    'Tidak Lolos QC': 'Tidak Lolos QC',
  };

  final ScrollController _scroll = ScrollController();
  final List<CheckResult> _items = [];
  String? _status; // null = semua
  int _page = 0;
  int _total = 0;
  bool _hasMore = true;
  bool _loading = false;
  bool _error = false;
  int _gen = 0; // naik setiap filter/refresh, agar hasil lama diabaikan

  @override
  void initState() {
    super.initState();
    _scroll.addListener(() {
      if (_scroll.position.pixels > _scroll.position.maxScrollExtent - 200) {
        _loadMore();
      }
    });
    _loadMore();
  }

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _loadMore() async {
    if (_loading || !_hasMore) return;
    setState(() {
      _loading = true;
      _error = false;
    });
    final gen = _gen;
    try {
      final p = await ApiService.historyPage(page: _page + 1, perPage: _perPage, status: _status);
      if (!mounted || gen != _gen) return; // filter/refresh diganti saat memuat
      setState(() {
        _items.addAll(p.items);
        _page = p.page;
        _total = p.total;
        _hasMore = p.hasMore;
      });
    } catch (_) {
      if (mounted && gen == _gen) setState(() => _error = true);
    } finally {
      if (mounted && gen == _gen) setState(() => _loading = false);
    }
  }

  Future<void> _refresh() async {
    _gen++;
    setState(() {
      _items.clear();
      _page = 0;
      _total = 0;
      _hasMore = true;
      _loading = false;
    });
    await _loadMore();
  }

  void _setFilter(String? status) {
    if (status == _status) return;
    _status = status;
    _refresh();
  }

  String _formatDate(DateTime d) {
    final t = d.toLocal();
    String two(int n) => n.toString().padLeft(2, '0');
    return '${two(t.day)}/${two(t.month)}/${t.year}  ${two(t.hour)}:${two(t.minute)}';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: batakAppBar(title: 'Riwayat Pemeriksaan'),
      body: Column(
        children: [
          // filter status
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
            child: Row(
              children: [
                for (final e in _filters.entries) ...[
                  ChoiceChip(
                    label: Text(e.value),
                    selected: _status == e.key,
                    onSelected: (_) => _setFilter(e.key),
                    selectedColor: BatakColors.black,
                    labelStyle: TextStyle(
                      color: _status == e.key ? BatakColors.white : BatakColors.black,
                      fontWeight: FontWeight.w600,
                      fontSize: 12.5,
                    ),
                    showCheckmark: false,
                  ),
                  const SizedBox(width: 8),
                ],
              ],
            ),
          ),
          if (_page > 0)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 2, 16, 4),
              child: Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  'Menampilkan ${_items.length} dari $_total pemeriksaan',
                  style: const TextStyle(fontSize: 12, color: Colors.black54),
                ),
              ),
            ),
          Expanded(child: _buildBody()),
        ],
      ),
    );
  }

  Widget _buildBody() {
    if (_items.isEmpty && _loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_items.isEmpty && _error) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.wifi_off, size: 48, color: Colors.black45),
              const SizedBox(height: 12),
              const Text(
                'Gagal memuat riwayat dari server.',
                style: TextStyle(fontSize: 14, color: Colors.black87),
              ),
              const SizedBox(height: 12),
              OutlinedButton(onPressed: _refresh, child: const Text('Coba Lagi')),
            ],
          ),
        ),
      );
    }
    if (_items.isEmpty) {
      return RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(
          children: [
            const SizedBox(height: 80),
            Icon(Icons.history_toggle_off, size: 56, color: Colors.grey.shade400),
            const SizedBox(height: 12),
            Text(
              _status == null ? 'Belum Ada Riwayat' : 'Tidak ada pemeriksaan "$_status"',
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: Color(0xFF1C1C1E),
              ),
            ),
            const SizedBox(height: 6),
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 32),
              child: Text(
                'Semua hasil pemeriksaan kain ulos akan otomatis tersimpan di sini.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 13, color: Colors.black54),
              ),
            ),
          ],
        ),
      );
    }
    return RefreshIndicator(
      onRefresh: _refresh,
      child: ListView.separated(
        controller: _scroll,
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.symmetric(vertical: 4),
        itemCount: _items.length + 1,
        separatorBuilder: (_, __) => const Divider(height: 1, indent: 84),
        itemBuilder: (context, i) {
          if (i == _items.length) return _buildFooter();
          return _buildItem(i);
        },
      ),
    );
  }

  Widget _buildFooter() {
    if (_loading) {
      return const Padding(
        padding: EdgeInsets.all(16),
        child: Center(child: SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2.5))),
      );
    }
    if (_error) {
      return Padding(
        padding: const EdgeInsets.all(12),
        child: Center(
          child: TextButton(onPressed: _loadMore, child: const Text('Gagal memuat. Coba lagi')),
        ),
      );
    }
    if (_hasMore) {
      return Padding(
        padding: const EdgeInsets.all(12),
        child: Center(
          child: OutlinedButton(onPressed: _loadMore, child: const Text('Muat lebih banyak')),
        ),
      );
    }
    return const Padding(
      padding: EdgeInsets.all(16),
      child: Center(
        child: Text('Semua riwayat sudah ditampilkan', style: TextStyle(fontSize: 12, color: Colors.black45)),
      ),
    );
  }

  Widget _buildItem(int i) {
    final c = _items[i];
    final color = c.passed
        ? const Color(0xFF2E7D32)
        : const Color(0xFFB71C1C);

    return ListTile(
      contentPadding:
          const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      leading: ClipRRect(
        borderRadius: BorderRadius.circular(6),
        child: Container(
          color: Colors.grey.shade200,
          width: 56,
          height: 56,
          child: Image.network(
            c.imageUrl,
            width: 56,
            height: 56,
            fit: BoxFit.cover,
            errorBuilder: (_, __, ___) => const Center(
              child: Icon(Icons.broken_image,
                  color: Colors.grey, size: 28),
            ),
          ),
        ),
      ),
      title: Row(
        children: [
          Container(
            width: 8,
            height: 8,
            decoration: BoxDecoration(
              color: color,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 6),
          Text(
            c.status,
            style: TextStyle(
              color: color,
              fontWeight: FontWeight.bold,
              fontSize: 15,
            ),
          ),
        ],
      ),
      subtitle: Padding(
        padding: const EdgeInsets.only(top: 4),
        child: Text(
          '${_formatDate(c.createdAt)}  ·  ${c.detections.length} cacat',
          style: const TextStyle(fontSize: 12, color: Colors.black54),
        ),
      ),
      trailing: const Icon(
        Icons.chevron_right,
        color: Colors.black38,
        size: 20,
      ),
      onTap: () => Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ResultScreen(result: c),
        ),
      ),
    );
  }
}
