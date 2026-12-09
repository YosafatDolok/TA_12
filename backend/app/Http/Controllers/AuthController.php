<?php

namespace App\Http\Controllers;

use App\Models\User;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;

class AuthController extends Controller
{
    // POST /api/register: buat akun baru, langsung dapat token
    public function register(Request $request)
    {
        $data = $request->validate([
            'name'     => 'required|string|max:100',
            'email'    => 'required|email|max:150|unique:users,email',
            'password' => 'required|string|min:8|confirmed',
        ], [
            'email.unique'       => 'Email sudah terdaftar.',
            'password.min'       => 'Kata sandi minimal 8 karakter.',
            'password.confirmed' => 'Konfirmasi kata sandi tidak sama.',
        ]);

        $user = User::create($data); // password otomatis di-hash (cast 'hashed')

        return response()->json($this->tokenResponse($user), 201);
    }

    // POST /api/login: cek email dan kata sandi
    public function login(Request $request)
    {
        $data = $request->validate([
            'email'    => 'required|email',
            'password' => 'required|string',
        ]);

        $user = User::where('email', $data['email'])->first();
        if (! $user || ! Hash::check($data['password'], $user->password)) {
            return response()->json(['message' => 'Email atau kata sandi salah.'], 422);
        }

        return response()->json($this->tokenResponse($user));
    }

    // POST /api/logout: hapus token yang sedang dipakai
    public function logout(Request $request)
    {
        $request->user()->currentAccessToken()->delete();

        return response()->json(['message' => 'Berhasil keluar.']);
    }

    // GET /api/me: data akun yang sedang login
    public function me(Request $request)
    {
        return $this->userData($request->user());
    }

    private function tokenResponse(User $user): array
    {
        return [
            'token' => $user->createToken('mobile')->plainTextToken,
            'user'  => $this->userData($user),
        ];
    }

    private function userData(User $user): array
    {
        return ['id' => $user->id, 'name' => $user->name, 'email' => $user->email];
    }
}
