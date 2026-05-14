# eduplay_api.api.SystemApi

## Load the API package
```dart
import 'package:eduplay_api/api.dart';
```

All URIs are relative to *http://localhost*

Method | HTTP request | Description
------------- | ------------- | -------------
[**healthCheckApiV1CommonSystemHealthGet**](SystemApi.md#healthcheckapiv1commonsystemhealthget) | **GET** /api/v1/common/system/health | Health Check


# **healthCheckApiV1CommonSystemHealthGet**
> ApiResponseHealthData healthCheckApiV1CommonSystemHealthGet()

Health Check

### Example
```dart
import 'package:eduplay_api/api.dart';

final api = EduplayApi().getSystemApi();

try {
    final response = api.healthCheckApiV1CommonSystemHealthGet();
    print(response);
} on DioException catch (e) {
    print('Exception when calling SystemApi->healthCheckApiV1CommonSystemHealthGet: $e\n');
}
```

### Parameters
This endpoint does not need any parameter.

### Return type

[**ApiResponseHealthData**](ApiResponseHealthData.md)

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

