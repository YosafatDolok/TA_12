<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use App\Http\Controllers\CheckController;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');
Route::post('/check', [CheckController::class, 'store']);
Route::get('/checks', [CheckController::class, 'index']);
Route::get('/checks/{check}', [CheckController::class, 'show']);
