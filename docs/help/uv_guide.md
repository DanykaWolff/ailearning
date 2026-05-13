# UV 包管理器使用指南

在 EduPlay 项目的后端（FastAPI）中，我们抛弃了传统的 `pip` 和 `requirements.txt`，全面拥抱由 Astral 团队开发的下一代极速 Python 依赖管理工具：**[uv](https://github.com/astral-sh/uv)**。

## 1. 为什么选择 uv？

* **极速体验**：使用 Rust 编写，比传统的 `pip` 快 10 到 100 倍。
* **一体化替代**：一个 `uv` 命令直接替代了 `pip`、`virtualenv`、`pip-tools` 和 `poetry` 的功能。
* **可靠锁定**：原生支持现代的 `pyproject.toml` 和 `uv.lock` 标准，彻底解决因为依赖不一致导致的玄学报错，保证 Windows 开发环境和 CentOS 线上环境百分之百对齐。

---

## 2. 安装 uv (环境要求)

无论是在 Windows 开发机器还是 CentOS 线上服务器，只需要安装一次。

### 💻 Windows 开发环境安装

最简单、官方最推荐的方法是使用 PowerShell 一键脚本：

```powershell
# 打开 PowerShell 执行以下命令：
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

*备选安装方式：*
如果你平时有使用 Windows 原生包管理器，也可以运行：
```bash
# 使用 Winget
winget install --id=astral-sh.uv  -e

# 使用 Scoop
scoop install uv
```

### 🐧 CentOS / Linux 部署环境安装

在线上 Linux 服务器或者 CI/CD 流水线中，直接使用 curl 安装：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## 3. 验证安装 (Health Check)

安装脚本执行完成后，请务必**重启你的终端窗口**（让环境变量生效），然后输入：

```bash
uv --version
```
*如果输出类似于 `uv 0.4.x` 或以上版本号，说明安装完美成功！*

---

## 4. 日常开发使用指南 (Cheatsheet)

在全面转为 uv 架构后，你以后再也不用手动去敲 `python -m venv` 或者 `pip install` 了。以下是你将来在 `apps/backend` 目录下最常使用的命令：

### 常用核心命令

1. **一键环境同步 (最常用)** 🌟：
   如果你从 Git 拉取了别的同事的代码，只需执行：
   ```bash
   uv sync
   ```
   *魔法效果：它会自动帮你检测当前有没有 `.venv`，如果没有它就瞬间建一个，然后比对 `uv.lock`，把所有依赖用极其夸张的速度下载并补齐。*

2. **添加新的依赖包**：
   ```bash
   uv add aiofiles
   uv add pytest --dev  # 添加为开发/测试环境专用依赖
   ```
   *作用：它会自动安装包，并且极其规矩地帮你把包名字和版本写进 `pyproject.toml`，更新 `uv.lock`，告别手动写配置的烦恼。*

3. **移除依赖包**：
   ```bash
   uv remove aiofiles
   ```

4. **无感执行 Python 脚本**：
   以前你需要执行啰嗦的 `.venv/Scripts/python ...` 或手动激活环境，现在只需：
   ```bash
   uv run alembic upgrade head
   # 或者
   uv run python -m uvicorn app.main:app
   ```
   *作用：不需要手动去激活虚拟环境，`uv run` 极其聪明，会自动识别当前的 `.venv` 并在虚拟环境上下文中执行你的命令！*
