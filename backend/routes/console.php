<?php

use Illuminate\Foundation\Inspiring;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\DB;

Artisan::command('inspire', function () {
    $this->comment(Inspiring::quote());
})->purpose('Display an inspiring quote');

// pindahkan data tabel checks dari database.sqlite lama ke PostgreSQL
// pakai: php artisan ulos:salin-sqlite  (setelah .env diganti ke pgsql dan php artisan migrate)
Artisan::command('ulos:salin-sqlite {path?}', function ($path = null) {
    $path = $path ?: database_path('database.sqlite');
    if (! file_exists($path)) {
        $this->error("File SQLite tidak ditemukan: $path");
        return 1;
    }
    if (DB::connection()->getDriverName() !== 'pgsql') {
        $this->error('Koneksi utama belum PostgreSQL. Ubah DB_CONNECTION=pgsql di .env lalu jalankan php artisan migrate.');
        return 1;
    }
    if (DB::table('checks')->count() > 0) {
        $this->error('Tabel checks di PostgreSQL sudah ada isinya. Dibatalkan supaya data tidak dobel.');
        return 1;
    }

    config(['database.connections.sqlite_lama' => [
        'driver' => 'sqlite',
        'database' => $path,
        'prefix' => '',
        'foreign_key_constraints' => false,
    ]]);
    $rows = DB::connection('sqlite_lama')->table('checks')->orderBy('id')->get();

    DB::transaction(function () use ($rows) {
        foreach ($rows->chunk(200) as $chunk) {
            DB::table('checks')->insert($chunk->map(fn ($r) => (array) $r)->values()->all());
        }
        // supaya id berikutnya lanjut dari id terakhir
        DB::statement("SELECT setval(pg_get_serial_sequence('checks', 'id'), COALESCE((SELECT MAX(id) FROM checks), 1), (SELECT COUNT(*) > 0 FROM checks))");
    });

    $this->info('Data di SQLite     : ' . $rows->count());
    $this->info('Data di PostgreSQL : ' . DB::table('checks')->count());
    return 0;
})->purpose('Salin data checks dari SQLite ke PostgreSQL');

// data lama (sebelum ada login) belum punya pemilik; berikan ke satu akun
// pakai: php artisan ulos:klaim-riwayat email@contoh.com
Artisan::command('ulos:klaim-riwayat {email}', function ($email) {
    $user = \App\Models\User::where('email', $email)->first();
    if (! $user) {
        $this->error("Akun dengan email $email tidak ditemukan.");
        return 1;
    }
    $n = DB::table('checks')->whereNull('user_id')->update(['user_id' => $user->id]);
    $this->info("$n data riwayat dipindahkan ke akun {$user->name}.");
    return 0;
})->purpose('Berikan riwayat lama tanpa pemilik ke satu akun');
