# HealthData

系统健康检查响应数据

## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **string** | 系统整体运行状态，例如: \&#39;ok\&#39; | [default to undefined]
**app_name** | **string** | 后端应用的名称 | [default to undefined]
**version** | **string** | 当前运行的服务版本号 | [default to undefined]
**environment** | **string** | 当前运行环境，例如: \&#39;development\&#39;, \&#39;production\&#39; | [default to undefined]

## Example

```typescript
import { HealthData } from './api';

const instance: HealthData = {
    status,
    app_name,
    version,
    environment,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
