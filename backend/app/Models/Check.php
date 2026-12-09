<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Check extends Model
{
    protected $fillable = ['user_id', 'image_path', 'status', 'detections', 'model_version'];

    protected $casts = [
        'detections' => 'array',
    ];

    public function user()
    {
        return $this->belongsTo(User::class);
    }
}
