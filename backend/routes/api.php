<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\AuthController;
use App\Http\Controllers\CheckController;

// tanpa login, dibatasi 10 percobaan per menit
Route::middleware('throttle:10,1')->group(function () {
    Route::post('/register', [AuthController::class, 'register']);
    Route::post('/login', [AuthController::class, 'login']);
});

// harus login (Bearer token)
Route::middleware('auth:sanctum')->group(function () {
    Route::get('/me', [AuthController::class, 'me']);
    Route::post('/logout', [AuthController::class, 'logout']);

    Route::post('/check', [CheckController::class, 'store']);
    Route::get('/checks', [CheckController::class, 'index']);
    Route::get('/checks/{check}', [CheckController::class, 'show']);
});
