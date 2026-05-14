//
// AUTO-GENERATED FILE, DO NOT MODIFY!
//

// ignore_for_file: unused_element
import 'package:eduplay_api/src/model/health_data.dart';
import 'package:copy_with_extension/copy_with_extension.dart';
import 'package:json_annotation/json_annotation.dart';

part 'api_response_health_data.g.dart';


@CopyWith()
@JsonSerializable(
  checked: true,
  createToJson: true,
  disallowUnrecognizedKeys: false,
  explicitToJson: true,
)
class ApiResponseHealthData {
  /// Returns a new [ApiResponseHealthData] instance.
  ApiResponseHealthData({

     this.code = 0,

     this.msg = 'success',

     this.data,

    required  this.traceId,
  });

      /// 业务状态码，0 表示成功，非 0 表示业务异常
  @JsonKey(
    defaultValue: 0,
    name: r'code',
    required: false,
    includeIfNull: false,
  )


  final int? code;



      /// 提示信息或错误描述
  @JsonKey(
    defaultValue: 'success',
    name: r'msg',
    required: false,
    includeIfNull: false,
  )


  final String? msg;



      /// 实际返回的业务数据载荷
  @JsonKey(
    
    name: r'data',
    required: false,
    includeIfNull: false,
  )


  final HealthData? data;



      /// 全链路追踪 ID，用于日志排查
  @JsonKey(
    
    name: r'trace_id',
    required: true,
    includeIfNull: false,
  )


  final String traceId;





    @override
    bool operator ==(Object other) => identical(this, other) || other is ApiResponseHealthData &&
      other.code == code &&
      other.msg == msg &&
      other.data == data &&
      other.traceId == traceId;

    @override
    int get hashCode =>
        code.hashCode +
        msg.hashCode +
        (data == null ? 0 : data.hashCode) +
        traceId.hashCode;

  factory ApiResponseHealthData.fromJson(Map<String, dynamic> json) => _$ApiResponseHealthDataFromJson(json);

  Map<String, dynamic> toJson() => _$ApiResponseHealthDataToJson(this);

  @override
  String toString() {
    return toJson().toString();
  }

}

