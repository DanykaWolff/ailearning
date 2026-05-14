import 'package:test/test.dart';
import 'package:eduplay_api/eduplay_api.dart';

// tests for ApiResponseHealthData
void main() {
  final ApiResponseHealthData? instance = /* ApiResponseHealthData(...) */ null;
  // TODO add properties to the entity

  group(ApiResponseHealthData, () {
    // 业务状态码，0 表示成功，非 0 表示业务异常
    // int code (default value: 0)
    test('to test the property `code`', () async {
      // TODO
    });

    // 提示信息或错误描述
    // String msg (default value: 'success')
    test('to test the property `msg`', () async {
      // TODO
    });

    // 实际返回的业务数据载荷
    // HealthData data
    test('to test the property `data`', () async {
      // TODO
    });

    // 全链路追踪 ID，用于日志排查
    // String traceId
    test('to test the property `traceId`', () async {
      // TODO
    });

  });
}
