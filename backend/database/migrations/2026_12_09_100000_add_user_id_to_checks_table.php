<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    // setiap pemeriksaan dimiliki satu akun; data lama dibiarkan kosong (null)
    public function up(): void
    {
        Schema::table('checks', function (Blueprint $table) {
            $table->foreignId('user_id')->nullable()->after('id')->index();
        });
    }

    public function down(): void
    {
        Schema::table('checks', function (Blueprint $table) {
            $table->dropIndex(['user_id']);
            $table->dropColumn('user_id');
        });
    }
};
