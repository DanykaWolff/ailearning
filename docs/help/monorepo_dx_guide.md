# Monorepo 开发体验 (DX) 与 AI 协同指南

在 EduPlay 这样一个包含多种技术栈（Flutter, Python, Next.js）的 Monorepo 中，为了兼顾 **“人类开发者的 IDE 体验”** 与 **“AI 助手的全局视野”**，我们采用了一套业界最佳实践架构。

本文档用于备忘和理解这套架构的运作原理。

## 1. 人类开发者的体验保障：多根工作区 (Multi-root Workspace)

**痛点**：如果直接在 IDE（如 VS Code 或 Cursor）中打开项目根目录，各种语言的插件（如 Dart/Flutter, Python Pylance, ESLint）会因为找不到各自的根配置文件而失效或互相冲突。如果分别用 3 个窗口打开，又会失去全局协同的连贯性。

**解决方案**：使用 `eduplay.code-workspace`。

* **原理**：该文件指示 IDE 将 `apps/mobile`、`apps/admin-web`、`apps/backend` 作为**三个完全独立的根项目**并行加载，同时也将物理根目录加载进来以便修改配置和文档。
* **效果**：
  - Flutter 插件只在 `Mobile` 文件夹生效并准确找到 `pubspec.yaml`。
  - Python 插件自动识别 `Backend` 的虚拟环境 `.venv`。
  - 核心诉求：你依然在一个侧边栏里拥有整个项目，不需要切换窗口。

**使用方式**：双击根目录的 `eduplay.code-workspace` 或在 IDE 中选择 `文件 -> 从文件打开工作区`。

## 2. AI 助手的全局协同：分布式上下文 (Distributed AI Context)

**痛点**：如果把所有前端、后端、移动端的编码规范全部写在根目录的一个文件里，内容会极其臃肿，导致 AI 在编写代码时容易产生幻觉（比如把 Flutter 的状态管理规则用到 Next.js 上）。

**解决方案**：俄罗斯套娃式的 `CLAUDE.md` 规则链。

* **根目录 `CLAUDE.md`**：作为“导航地图”和“绝对红线”。它定义了跨端的全局规则（例如：绝对不能手动修改契约文件），并在底部指引 AI 去子目录寻找具体栈的规范：
  ```markdown
  - Mobile → apps/mobile/CLAUDE.md
  - Admin Web → apps/admin-web/CLAUDE.md
  - Backend → apps/backend/CLAUDE.md
  ```
* **子目录 `CLAUDE.md`**：记录该技术栈专用的开发习惯（如 Flutter 必须使用 Riverpod，不能使用 setState）。

**运作流程**：当你在根目录或工作区向 AI 提出一个跨端需求（例如：增加一个“签到状态”字段）时，AI 会从根目录出发，根据指引自动读取后端规范去修改数据库，执行 `task export-openapi` 导出契约，再分别读取前端/移动端规范去修改 UI 消费数据。实现了真正的 **“全局指挥，局部精准执行”**。

## 3. 唯一的真相源 (Single Source of Truth)

为了防止在长时间的开发中迷失方向，架构中设计了两个重要的锚点文件：
* **进度对齐 (`STATUS.md`)**：这是项目进度的唯一真实来源。无论是人类继续昨天的工作，还是开启了一个新的 AI 对话节点，**第一件事都应该是阅读 `STATUS.md`**。
* **接口对齐 (`contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`)**：这是跨端的机器级真相源。强约束我们必须遵循“后端定义 -> 按 admin/mobile/common 前缀导出双端契约 -> 自动化生成前端类型”的单向数据流。
