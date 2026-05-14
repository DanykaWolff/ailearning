import 'package:test/test.dart';
import 'package:eduplay_api/eduplay_api.dart';


/// tests for SystemApi
void main() {
  final instance = EduplayApi().getSystemApi();

  group(SystemApi, () {
    // Health Check
    //
    //Future<ApiResponseHealthData> healthCheckApiV1SystemHealthGet() async
    test('test healthCheckApiV1SystemHealthGet', () async {
      // TODO
    });

  });
}
