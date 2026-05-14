# Frontail 本地实时日志浏览器使用指南

在开发阶段，我们使用 [Frontail](https://github.com/mthenw/frontail) 来在浏览器中提供极佳的实时日志查看体验。它是一个轻量级的 Node.js 工具，能将本地的日志文件流式传输到网页上。

## 1. 为什么使用 Frontail？

- **免配置**：不需要安装沉重的数据库或服务端。
- **实时滚动**：新日志产生时，网页自动平滑滚动。
- **深色模式**：支持原生黑客主题，不刺眼。
- **全文高亮与搜索**：自带过滤器，支持根据 `trace_id` 或关键字快速筛选。

## 2. 环境要求

确保你已经全局安装了 **Node.js**（本项目前端 Next.js 同样需要此环境）。
在终端验证：
```bash
node -v
npm -v
```

## 3. 一键启动（推荐）

我们已经将 Frontail 的启动脚本集成到了根目录的 `Taskfile.yml` 中。你**不需要**手动安装它，只需要在根目录运行：

```bash
task view-logs
```

这个命令会使用 `npx` 自动拉取最新的 Frontail，并开始监听后端的 `eduplay.log` 日志文件。

## 4. 访问页面

运行启动命令后，终端会提示：
`Listening on http://0.0.0.0:9001`

直接打开浏览器访问：**[http://127.0.0.1:9001](http://127.0.0.1:9001)** 即可开始享受实时流式日志。

## 5. 进阶用法 (手动执行)

如果你想手动启动或监听其他文件，可以直接使用 `npx` 命令（附带深色主题）：

```bash
# --theme dark: 开启暗黑模式
# --port 9001: 指定端口
npx frontail --theme dark --port 9001 apps/backend/logs/eduplay.log
```

*(按 `Ctrl+C` 即可停止服务)*
