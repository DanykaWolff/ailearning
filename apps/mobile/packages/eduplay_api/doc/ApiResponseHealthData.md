# eduplay_api.model.ApiResponseHealthData

## Load the model package
```dart
import 'package:eduplay_api/api.dart';
```

## Properties
Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**code** | **int** | 业务状态码，0 表示成功，非 0 表示业务异常 | [optional] [default to 0]
**msg** | **String** | 提示信息或错误描述 | [optional] [default to 'success']
**data** | [**HealthData**](HealthData.md) | 实际返回的业务数据载荷 | [optional] 
**traceId** | **String** | 全链路追踪 ID，用于日志排查 | 

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


