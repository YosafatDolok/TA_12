<?php

namespace App\Http\Controllers;

use App\Models\Check;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;

class CheckController extends Controller
{
    private const MIN_SIDE = 640;

    // POST /api/check: terima foto, kirim ke model, simpan hasil
    public function store(Request $request)
    {
        $request->validate([
            'image' => 'required|image|max:10240', // gambar, maks 10 MB
        ]);

        $file = $request->file('image');

        // sisi terpanjang minimal 640 px
        [$w, $h] = getimagesize($file->getRealPath()) ?: [0, 0];
        if (max($w, $h) < self::MIN_SIDE) {
            return response()->json([
                'code' => 'low_resolution',
                'message' => "Resolusi foto terlalu kecil ({$w} x {$h} piksel). Gunakan foto dengan sisi terpanjang minimal " . self::MIN_SIDE . ' piksel.',
            ], 422);
        }

        $path = $file->store('checks', 'public');

        try {
            $response = Http::timeout(60)
                ->attach('file', file_get_contents($file->getRealPath()), $file->getClientOriginalName())
                ->post(config('services.model.url') . '/predict');
        } catch (\Throwable $e) {
            return response()->json(['message' => 'Model service tidak dapat dihubungi.'], 503);
        }

        if ($response->failed()) {
            return response()->json(['message' => 'Model service gagal memproses foto.'], 502);
        }

        $result = $response->json();

        // tidak ada ulos di foto, jangan disimpan
        if (($result['status'] ?? '') === 'Tidak Ada Ulos') {
            Storage::disk('public')->delete($path);
            return response()->json([
                'code' => 'no_ulos',
                'message' => 'Kain ulos tidak terdeteksi pada foto. Pastikan kain ulos terlihat jelas dan memenuhi sebagian besar foto, lalu coba lagi.',
            ], 422);
        }

        $check = Check::create([
            'user_id'       => $request->user()->id,
            'image_path'    => $path,
            'status'        => $result['status'],
            'detections'    => $result['detections'],
            'model_version' => $result['model_version'] ?? 'v1',
        ]);

        return response()->json($this->format($check), 201);
    }

    // GET /api/checks: riwayat milik akun yang login, terbaru dulu
    // opsional: ?status=... dan ?page=&per_page=
    public function index(Request $request)
    {
        $request->validate([
            'status'   => 'nullable|in:Lolos QC,Tidak Lolos QC',
            'page'     => 'nullable|integer|min:1',
            'per_page' => 'nullable|integer|min:1|max:100',
        ]);

        $query = Check::where('user_id', $request->user()->id)->latest();
        if ($request->filled('status')) {
            $query->where('status', $request->query('status'));
        }

        if (! $request->has('page')) {
            return $query->get()->map(fn ($c) => $this->format($c));
        }

        $page = $query->paginate((int) $request->query('per_page', 20));

        return [
            'data'         => collect($page->items())->map(fn ($c) => $this->format($c))->values(),
            'current_page' => $page->currentPage(),
            'last_page'    => $page->lastPage(),
            'total'        => $page->total(),
        ];
    }

    // GET /api/checks/{id}: satu data, hanya milik sendiri
    public function show(Request $request, Check $check)
    {
        abort_if((int) $check->user_id !== (int) $request->user()->id, 404);

        return $this->format($check);
    }

    private function format(Check $c): array
    {
        return [
            'id'            => $c->id,
            'image_url'     => asset('storage/' . $c->image_path),
            'status'        => $c->status,
            'detections'    => $c->detections,
            'model_version' => $c->model_version,
            'created_at'    => $c->created_at,
        ];
    }
}