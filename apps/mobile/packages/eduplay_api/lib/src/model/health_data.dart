//
// AUTO-GENERATED FILE, DO NOT MODIFY!
//

// ignore_for_file: unused_element
import 'package:copy_with_extension/copy_with_extension.dart';
import 'package:json_annotation/json_annotation.dart';

part 'health_data.g.dart';


@CopyWith()
@JsonSerializable(
  checked: true,
  createToJson: true,
  disallowUnrecognizedKeys: false,
  explicitToJson: true,
)
class HealthData {
  /// Returns a new [HealthData] instance.
  HealthData({

    required  this.status,

    required  this.appName,

    required  this.version,

    required  this.environment,
  });

      /// 系统整体运行状态，例如: 'ok'
  @JsonKey(
    
    name: r'status',
    required: true,
    includeIfNull: false,
  )


  final String status;



      /// 后端应用的名称
  @JsonKey(
    
    name: r'app_name',
    required: true,
    includeIfNull: false,
  )


  final String appName;



      /// 当前运行的服务版本号
  @JsonKey(
    
    name: r'version',
    required: true,
    includeIfNull: false,
  )


  final String version;



      /// 当前运行环境，例如: 'development', 'production'
  @JsonKey(
    
    name: r'environment',
    required: true,
    includeIfNull: false,
  )


  final String environment;





    @override
    bool operator ==(Object other) => identical(this, other) || other is HealthData &&
      other.status == status &&
      other.appName == appName &&
      other.version == version &&
      other.environment == environment;

    @override
    int get hashCode =>
        status.hashCode +
        appName.hashCode +
        version.hashCode +
        environment.hashCode;

  factory HealthData.fromJson(Map<String, dynamic> json) => _$HealthDataFromJson(json);

  Map<String, dynamic> toJson() => _$HealthDataToJson(this);

  @override
  String toString() {
    return toJson().toString();
  }

}

