# ApiResponseHealthData


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**code** | **number** | 业务状态码，0 表示成功，非 0 表示业务异常 | [optional] [default to 0]
**msg** | **string** | 提示信息或错误描述 | [optional] [default to 'success']
**data** | [**HealthData**](HealthData.md) | 实际返回的业务数据载荷 | [optional] [default to undefined]
**trace_id** | **string** | 全链路追踪 ID，用于日志排查 | [default to undefined]

## Example

```typescript
import { ApiResponseHealthData } from './api';

const instance: ApiResponseHealthData = {
    code,
    msg,
    data,
    trace_id,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
