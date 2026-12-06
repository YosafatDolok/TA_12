<?php

namespace App\Http\Controllers;

use App\Models\Check;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

class CheckController extends Controller
{
    // POST /api/check : receive a photo, ask the model, save the result
    public function store(Request $request)
    {
        $request->validate([
            'image' => 'required|image|max:10240', // images only, up to 10 MB
        ]);

        $file = $request->file('image');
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

        $check = Check::create([
            'image_path'    => $path,
            'status'        => $result['status'],
            'detections'    => $result['detections'],
            'model_version' => $result['model_version'] ?? 'v1',
        ]);

        return response()->json($this->format($check), 201);
    }

    // GET /api/checks : history, newest first
    public function index()
    {
        return Check::latest()->get()->map(fn ($c) => $this->format($c));
    }

    // GET /api/checks/{id} : one check
    public function show(Check $check)
    {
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