class Detection {
  final String defect;
  final double confidence;
  final List<double> box; // [x1, y1, x2, y2] as fractions of the photo (0 to 1)

  Detection({required this.defect, required this.confidence, required this.box});

  factory Detection.fromJson(Map<String, dynamic> j) => Detection(
        defect: j['defect'],
        confidence: (j['confidence'] as num).toDouble(),
        box: (j['box'] as List).map((e) => (e as num).toDouble()).toList(),
      );
}

class CheckResult {
  final int id;
  final String imageUrl;
  final String status;
  final List<Detection> detections;
  final String modelVersion;
  final DateTime createdAt;

  CheckResult({
    required this.id,
    required this.imageUrl,
    required this.status,
    required this.detections,
    required this.modelVersion,
    required this.createdAt,
  });

  bool get passed => status == 'Lolos QC';

  factory CheckResult.fromJson(Map<String, dynamic> j) => CheckResult(
        id: j['id'],
        imageUrl: j['image_url'],
        status: j['status'],
        detections: (j['detections'] as List)
            .map((d) => Detection.fromJson(d))
            .toList(),
        modelVersion: j['model_version'] ?? 'v1',
        createdAt: DateTime.parse(j['created_at']),
      );
}