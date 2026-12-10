# Qwen4 Mac

在 Apple Silicon Mac 上部署 Qwen4-35B-A3B，提供浏览器聊天、终端聊天和能完成项目操作的终端助手。

## 安装

准备原生 arm64 的 Python 3.9 或更高版本。运行器要求 macOS 13.3 或更高版本。已在 macOS 15.7.7、M3 Pro 和 18 GB 统一内存上实测。

下载 [Release 安装包](https://github.com/AlanZhu2006/qwen4-mac/releases)并解压，或者克隆仓库。在解压后的目录运行下面的命令。

```bash
python3 install.py
```

首次安装下载约 23.4 GB 的模型权重和约 17 MB 的运行器，并逐份校验 SHA-256。中断后再次运行同一命令可续传。已有的正确权重和运行器会直接复用。安装器支持 `python3 install.py --check` 校验现有安装。

如果终端还找不到 `qwen`，把下面这行加到 shell 的 PATH 配置中，或在当前终端运行一次。

```bash
export PATH="$HOME/.local/bin:$PATH"
```

## 使用

| 命令 | 用途 |
| --- | --- |
| `qwen` | 在终端与本机 Qwen4 聊天。用 `/read 文件路径` 手动加入文件。 |
| `qwen-work` | 在当前目录列出、读取、搜索、创建和定点编辑文本文件，也可查询 macOS 实时内存。 |
| `qwen-work "/路径/项目"` | 指定工作目录。 |
| `qwen-work --full-access` | 以当前 macOS 账号执行终端命令，可访问该账号有权限使用的文件和网络。 |
| `qwen-work -p "帮我找出程序入口"` | 执行一次项目任务后退出。 |

首次运行会启动本机推理服务。浏览器入口是 [本机聊天](http://127.0.0.1:8094/)。OpenAI 兼容 API 的 Base URL 是 `http://127.0.0.1:8094/v1`，模型名是 `qwen4-35b-a3b`。

在终端输入 `/exit` 结束对话。服务空闲 5 分钟会卸载模型，收到新请求时再加载。手动停止服务可以运行 `launchctl remove local.qwen4-35b-a3b`，再次打开终端入口会按需启动。

全权限模式适合确实需要运行终端命令时使用。项目模式的文件工具限定在选定目录，对路径越界和符号链接有检查。助手会在工具调用重复或用完轮次时整理已有证据，并把结果保留在当前会话中供追问。

## 可选 DSH 入口

在 macOS 13.5 或更高版本上，可在安装包目录运行下面的命令。已有的 Qwen 运行器和权重会直接复用。安装器会校验 Node.js 包并按锁文件安装 DSH，额外占用约 1.5 GiB。[Node.js 平台要求](https://github.com/nodejs/node/blob/v24.24.0/BUILDING.md#platform-list)

```bash
python3 install.py --with-dsh
```

进入要操作的项目目录，从终端发起一次任务。`qwen-dsh` 会按需启动本机服务，默认使用 DSH 的 `workspace-write` 权限模式。

```bash
qwen-dsh "读一下 README，概括这个项目"
```

要在退出终端后继续同一个会话，第一次运行时加 `--json`，记下输出中的 `sessionId`。然后在同一个项目目录恢复会话。

```bash
qwen-dsh --json "找出这个项目的入口文件"
qwen-dsh --session-id 'session-替换为上一步的完整ID' "接着解释入口的执行流程"
```

DSH `0.2.2-rc.5` 和 Node.js `24.24.0` 独立安装，使用同一个本地 Qwen 服务。配置保留文件读写、搜索和 Bash，适配 8,192 token 上下文。会话保存在本机，关闭 DSH 会话日志上传和遥测。安装可通过 `python3 install.py --check --with-dsh` 校验。[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)

在 M3 Pro 的一次 Python 修复测试中，两种入口使用同一个模型，都修复了边界条件并通过三项测试。`qwen-work` 用约 22 秒完整报告结果，DSH 用约 58 秒修复并验证，最终报告触及输出上限。测试沿用各自的设置，DSH 保留默认思考，`qwen-work` 关闭思考。日常短任务可以用 `qwen-work`，需要退出终端后恢复会话时可以用 `qwen-dsh`。

## 固定版本

| 项目 | 值 |
| --- | --- |
| 模型 | Qwen4-35B-A3B |
| 权重 | Unsloth `UD-IQ2_XXS`，两个 GGUF 分片 |
| 运行器 | llama.cpp `b12977`，Apple Silicon 构建 |
| 上下文 | 8,192 token |
| 项目助手单次回复 | 最多 1,536 token，实际额度取决于剩余上下文 |
| 监听地址 | `127.0.0.1:8094` |

运行器使用 Metal，并按需从 SSD 读取 n-gram 权重表。上游版本、模型提交和文件哈希记录在 [assets.json](assets.json)。Release 安装包交付脚本和校验清单，安装器从上游获取权重及运行器。[Qwen 模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [Unsloth 权重](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ2_XXS) · [llama.cpp 构建](https://github.com/ggml-org/llama.cpp/releases/tag/b12977)

## 文件位置与排查

| 内容 | 路径 |
| --- | --- |
| 终端入口 | `~/.local/bin/qwen` 和 `~/.local/bin/qwen-work` |
| 模型和 Finder 启动脚本 | `~/Models/Qwen4-35B-A3B/` |
| 运行器 | `~/.local/opt/llama-b12977/` |
| 服务日志 | `~/.local/state/qwen4-35b/service.err.log` |
| DSH 入口和运行器 | `~/.local/bin/qwen-dsh` 和 `~/.local/opt/qwen-dsh/` |
| DSH 会话 | `~/.local/state/qwen-dsh/` |

- 若安装器报告同名入口文件内容不同，请先检查并保留旧文件，再处理该路径。
- 下载因实际空闲空间不足暂停时，腾出空间后运行同一安装命令。已写入的分片可以续传。
- 查询内存时，进程 RSS 只反映 CPU 进程的常驻页。判断 Apple Silicon 的统一内存压力还要看系统的锁定内存和 Swap。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

离线测试覆盖安装校验、DSH 依赖锁定、项目文件边界、重复工具调用收尾和跨轮证据复用。本机另行验证了中文对话、实时内存查询、项目读写、全权限终端命令，以及超过 4,096 token 的输入。DSH 验证了安装后启动、文件读写、运行 Shell 命令和退出后恢复会话。

推送与 `assets.json` 版本一致的标签会触发打包和发布。也可以从已存在的 Git 标签运行 `python3 build_release.py`，将压缩包和 SHA-256 文件写入 `dist/`。
