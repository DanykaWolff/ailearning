# EduPlay Mobile — AI 开发上下文

## 项目定位

AI 趣学系统的 Flutter 移动端，面向 K12 学生，运行于 Android 和 iOS。

## 整体架构参考

- Monorepo 根目录：`../../`
- API 接口契约：`../../contracts/openapi.json`（**以此为准，不要自行假设接口字段**）
- 全局架构：`../../docs/architecture.md`
- 业务术语：`../../docs/glossary.md`

## 技术栈

| 库 | 用途 |
|----|------|
| Riverpod 2.x | 状态管理（必须，不使用 setState 管理业务状态） |
| GoRouter | 路由导航 |
| Dio + Retrofit | HTTP 请求 |
| freezed | 不可变数据类 |
| json_serializable | JSON 序列化 |
| riverpod_generator | Provider 代码生成 |
| flutter_secure_storage | Token 安全存储 |

## 目录结构

```
lib/
├── core/                    # 核心基础设施
│   ├── network/             # Dio 配置、拦截器、API 客户端
│   ├── storage/             # 本地存储封装
│   ├── theme/               # 主题、颜色、字体
│   ├── router/              # GoRouter 路由配置
│   └── constants/           # 全局常量
├── features/                # 功能模块（每个功能一个目录）
│   ├── auth/                # 认证（登录/注册）
│   │   ├── data/            # Repository + API 调用
│   │   ├── domain/          # Model + 业务接口
│   │   ├── presentation/    # Screens + Widgets
│   │   ├── providers/       # Riverpod Providers
│   │   └── README.md        # ← 本模块说明（必须有）
│   ├── learning/            # 学习功能
│   └── game/                # 游戏/宠物功能
└── shared/                  # 跨模块复用
    ├── widgets/             # 通用 Widget
    └── utils/               # 工具函数
```

## 编码规范

1. 每个 feature 必须遵循**四层结构**：`data/` `domain/` `presentation/` `providers/`
2. **API 调用只在 `data/` 层**，domain 和 presentation 层不直接 HTTP
3. Provider 使用 `@riverpod` 注解（riverpod_generator）
4. Model 使用 `@freezed` 注解（不可变数据类）
5. 路由跳转通过 GoRouter context.go()，不使用 Navigator.push

## 新增功能流程

```
1. 在 features/ 下新建目录（含四层 + README.md）
2. 定义 domain model（freezed）
3. 实现 data repository（对应 contracts/ 接口）
4. 编写 Riverpod provider
5. 构建 presentation UI
6. 在 router 注册路由
```
