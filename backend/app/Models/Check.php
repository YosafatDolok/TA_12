<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Check extends Model
{
    protected $fillable = ['image_path', 'status', 'detections', 'model_version'];

    protected $casts = [
        'detections' => 'array',
    ];
}
