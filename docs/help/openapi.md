# OpenAPI 客户端代码生成指南

本项目采用 [OpenAPI Generator](https://openapi-generator.tech/) 统一管理前后端及移动端的 API 接口契约，实现完全强类型的跨端数据交互。

## 1. 依赖安装

在使用代码生成命令前，请确保在你的开发机上全局安装了以下环境和工具：

1. **Java 运行环境 (JRE/JDK)**
   - OpenAPI Generator 底层依赖 Java，请确保系统已安装 Java (推荐版本 11 或 17+)。
   - 验证：在终端执行 `java -version`。

2. **Node.js 与 npm**
   - 用于全局安装命令行工具。
   - 验证：在终端执行 `npm -v`。

3. **OpenAPI Generator CLI**
   - 全局安装代码生成器：
     ```bash
     npm install -g @openapitools/openapi-generator-cli
     ```
   - 验证：在终端执行 `openapi-generator-cli version`。

## 2. 工作流

所有的接口代码生成任务都已统一集成在根目录的 `Taskfile.yml` 中。

### 2.1 导出契约 JSON
在后端代码中新增或修改接口后，不需要启动 Web 服务器，直接在根目录执行以下命令。脚本会根据路由前缀（`/admin` 或 `/mobile`）静态扫描并分别生成两份契约：
- `contracts/openapi-admin.json`
- `contracts/openapi-mobile.json`
```bash
task export-openapi
```

### 2.2 全量生成客户端代码
契约更新后，执行以下命令，同时生成 Web 端 (TypeScript) 和移动端 (Dart) 的强类型调用代码：
```bash
task gen-all
```
*(也可以单独执行 `task gen-types` 或 `task gen-dart`)*

### 2.3 按模块增量生成 (推荐日常使用)
如果你只修改了特定的业务模块（例如 `user` 模块），可以使用按模块生成命令，这会极大提高生成速度并减少不必要的代码变更：
```bash
task gen-types-module -- user
task gen-dart-module -- user
```
**注意**：这要求后端在注册路由时，必须正确打上了对应的 `tags=["user"]`。

## 3. 生成产物位置

| 平台 | 生成路径 | 备注 |
|------|---------|------|
| Admin Web | `apps/admin-web/src/lib/api/` | 基于 typescript-axios 生成，仅包含后台接口 |
| Mobile | `apps/mobile/packages/eduplay_api/` | 基于 dart-dio 生成，作为独立本地子包引用 |

> ⚠️ **警告**：永远不要手动修改生成目录下的任何代码。如果需要修改逻辑，请修改后端的接口定义，然后重新运行生成命令。
