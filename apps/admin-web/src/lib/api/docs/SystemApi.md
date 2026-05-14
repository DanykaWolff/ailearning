# SystemApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**healthCheckApiV1CommonSystemHealthGet**](#healthcheckapiv1commonsystemhealthget) | **GET** /api/v1/common/system/health | Health Check|

# **healthCheckApiV1CommonSystemHealthGet**
> ApiResponseHealthData healthCheckApiV1CommonSystemHealthGet()


### Example

```typescript
import {
    SystemApi,
    Configuration
} from './api';

const configuration = new Configuration();
const apiInstance = new SystemApi(configuration);

const { status, data } = await apiInstance.healthCheckApiV1CommonSystemHealthGet();
```

### Parameters
This endpoint does not have any parameters.


### Return type

**ApiResponseHealthData**

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Successful Response |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

