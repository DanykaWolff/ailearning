# Task 任务执行器使用指南

在 EduPlay Monorepo 项目中，我们使用 [Task](https://taskfile.dev/)（通过 `Taskfile.yml`）来替代传统的 `Makefile`，以实现跨平台（Windows 开发 + Linux 部署）的统一命令管理。

## 1. 安装 Task (环境要求)

无论是在 Windows 开发还是在 CentOS 线上部署，你需要先在全局安装 Task 命令行工具。

### 💻 Windows 开发环境安装

由于项目中已经存在前端依赖（Next.js），最推荐也是最跨平台的安装方式是使用 **npm**：

```bash
# 推荐：使用 npm 全局安装
npm install -g @go-task/cli
```

如果你偏好使用 Windows 的原生包管理器，也可以任选以下一种方式：

```bash
# 使用 Winget
winget install -e --id Task.Task

# 使用 Scoop
scoop install task

# 使用 Chocolatey
choco install go-task
```

### 🐧 CentOS / Linux 部署环境安装

在线上 CentOS 服务器或 CI/CD 流水线中，建议通过 npm 或官方一键脚本安装：

```bash
# 方式一：如果服务器已安装 Node.js (推荐)
npm install -g @go-task/cli

# 方式二：使用官方脚本直接下载二进制文件（无需 Node.js）
sh -c "$(curl --location https://taskfile.dev/install.sh)" -- -d -b /usr/local/bin
```

---

## 2. 验证安装与环境 (Health Check)

安装完成后，在项目的根目录下执行我们专门编写的健康检查任务：

```bash
task health
```

如果环境配置完美，你将看到类似如下的输出（它会自动识别你的操作系统并自适应路径）：

```text
=========================================
✅ Task 运行环境完全正常！
🖥️  当前操作系统 -> windows  (或者 linux)
🐍 Python 虚拟环境执行路径 -> .venv/Scripts/python  (Linux 下为 .venv/bin/python)
=========================================
```

---

## 3. 常用命令清单

Task 的指令格式为 `task [任务名]`。如果你忘记了有哪些可用任务，随时输入：

```bash
task -l
```
*(这会列出所有可用的命令及其中文描述)*

### 🚀 开发与启动
- **`task dev-backend`**: 启动 Python FastAPI 后端服务。
- **`task dev-web`**: 启动 Next.js 管理后台。

### 🗄️ 数据库操作
- **`task migrate`**: 将后端数据库迁移至最新版本。
- **`task migrate-down`**: 数据库迁移回退（撤销最近的 1 次迁移）。
- **`task migrate-create -- "你的描述"`**: 自动生成新的 Alembic 迁移脚本。注意双横杠 `--` 是用于将参数传递给任务的格式。

### 🔄 契约与代码生成
- **`task export-openapi`**: 从后端应用导出双端契约文档：`contracts/openapi-admin.json` 与 `contracts/openapi-mobile.json`。
- **`task gen-types`**: 根据 OpenAPI 文档，为前端生成强类型的 TypeScript API 文件。
- **`task gen-dart`**: 根据 OpenAPI 文档，为移动端生成强类型的 Dart 数据模型。

### 📦 部署
- **`task build`**: 构建后端 Docker 镜像。

---

## 4. 常见问题 (FAQ)

**Q: 为什么输入 `task` 会提示“命令未找到”？**
A: 请确保你已经正确执行了安装命令，并可能需要重启当前的终端窗口（CMD/PowerShell/Bash）以让系统的 PATH 环境变量生效。

**Q: `Taskfile.yml` 中的变量是怎么工作的？**
A: 我们利用了 Task 内置的模板引擎，特别是 `{{.OS}}` 变量来判断当前环境。如：`{{if eq OS "windows"}}.venv/Scripts/python{{else}}.venv/bin/python{{end}}`，这使得一套脚本能无缝运行在多端。
