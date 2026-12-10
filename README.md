# Qwen4 Mac

在 Apple Silicon Mac 上本地运行 Qwen。一个终端菜单切换 Qwen4-35B-A3B 文字模型（原版、AtomicChat、Cyber 安全研究 LoRA），也可以启动 Qwen Image 2.1 出图。配有终端聊天、项目助手和可选的 DeepSeek Harness。

## 开始使用

准备原生 arm64 的 Python 3.9 或更高版本。从 GitHub Release 下载 `macos-arm64.tar.gz` 安装包，解压后进入该目录。也可以克隆仓库后从仓库目录安装。文字运行器要求 macOS 13.3 或更高版本。文字与图像均已在 macOS 15.7.7、M3 Pro、18 GB 统一内存上实测。[当前发布包](https://github.com/AlanZhu2006/qwen4-mac/releases/latest)

```bash
python3 install.py
```

默认安装原版 Qwen4-35B-A3B 的 Unsloth GGUF、llama.cpp 和三个终端入口。首次约下载 23.4 GB 权重和 17 MB 运行器。想安装所有已支持的模型和 DSH，可以在同一安装命令上加入选项。

```bash
python3 install.py --with-atomic --with-cyber --with-image --with-dsh
```

| 选项 | 安装内容 | 额外空间 |
| --- | --- | --- |
| `--with-atomic` | 完整 AtomicChat 两片 `AD-IQ2_XXS`，以及可叠加在原版上的 LoRA | 约 23.25 GB 权重 |
| `--with-cyber` | Qwen4-35B-A3B-Cyber 的 GGUF LoRA，叠加在原版 Unsloth 上 | 约 74 MB |
| `--with-image` | ChatR 图像模型、Qwen3-VL 文本编码器、VAE 和 stable-diffusion.cpp | 约 10.18 GB 权重，另加图像运行器 |
| `--with-dsh` | DeepSeek Harness `0.2.2-rc.5` 和独立的 Node.js `24.24.0` | 安装后约 1.5 GiB |

装齐文字和图像模型的权重约需 56.9 GB，另需运行器、下载余量和 macOS 的交换空间。安装会复用已经通过校验的文件。下载中断后重跑同一条命令可以续传。

终端找不到命令时，可将下列一行加到 shell 的 PATH 配置中。

```bash
export PATH="$HOME/.local/bin:$PATH"
```

## 模型来源

文件版本和 SHA-256 固定在安装清单中。各模型遵循其上游仓库的许可。[安装清单](assets.json)

| 菜单项 | 版本 | Hugging Face 来源 |
| --- | --- | --- |
| Qwen4-35B-A3B 原版 Unsloth | `UD-IQ2_XXS`，两个 GGUF 分片 | [Qwen 官方模型](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [Unsloth GGUF 固定版本](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/9bf175881f7277a5721b020e78d42b0983b07cb1/UD-IQ2_XXS) |
| AtomicChat 完整 GGUF | `AD-IQ2_XXS`，两个 GGUF 分片 | [AtomicChat 模型卡](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF) · [固定版本的分片](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/tree/220263cd4e7087d6f95292b1facd6445b2326a07) |
| AtomicChat LoRA | 107 MB，叠加到原版 Unsloth GGUF，强度 `1.8` | [AtomicChat LoRA 文件](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF/blob/220263cd4e7087d6f95292b1facd6445b2326a07/Qwen4-35B-A3B-Uncensored-LoRA.gguf) |
| Cyber LoRA 安全研究 | 74 MB rank-2 LoRA，叠加到原版 Unsloth GGUF，强度 `1.0` | [Cyber 模型卡](https://huggingface.co/sergiogmn/Qwen4-35B-A3B-Cyber-GGUF) · [固定版本的 LoRA](https://huggingface.co/sergiogmn/Qwen4-35B-A3B-Cyber-GGUF/blob/2b9e266427e6e943846bba553aa946934b2b934e/Qwen4-35B-A3B-Cyber-LoRA.gguf) |
| Qwen Image 2.1 ChatR | Transformer `Q4_K_M`、Qwen3-VL-8B 文本编码器 `Q4_K_M`、BF16 VAE | [ChatR 图像模型](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized) · [Qwen 文本编码器](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct-GGUF/tree/f982a07559d4a2f6c8744d840bf6fccab30eea96) · [Comfy-Org VAE](https://huggingface.co/Comfy-Org/Qwen-Image-2.1/tree/aacf31a6d48e707f352ecba714cee0680da3479b/vae) |

## 在终端切换模型

```bash
qwen-model
```

菜单会显示本机已安装的模型。选择文字模型会启动或切换本机服务。选择图像模型后输入提示词，生成的 PNG 会保存到 `~/Pictures/Qwen-Image-2.1/`。

| 直接命令 | 用途 |
| --- | --- |
| `qwen-model status` | 查看当前文字模型 |
| `qwen-model unsloth` | 切到原版 Unsloth GGUF |
| `qwen-model atomic` | 切到完整 AtomicChat GGUF |
| `qwen-model atomic-lora` | 切到原版权重叠加 AtomicChat LoRA 的模式 |
| `qwen-model cyber-lora` | 切到原版权重叠加 Cyber LoRA 的安全研究模式 |
| `qwen-model image -p "一颗红苹果的水彩插画"` | 生成一张 512×512 的图片 |
| `qwen-model profile fast` / `long` | 切换速度配置，见下方「速度配置」 |

文字模式共用一个 llama.cpp 服务，一次加载一套权重。Qwen Image 是单次生成任务，生成前会停掉空闲的文字服务，让出统一内存。出图后可用 `qwen-model` 重新选择文字模型。两种 LoRA 模式共用原版权重，切换后会核对服务实际加载的适配器。

### Cyber LoRA 安全研究模式

[Qwen4-35B-A3B-Cyber](https://huggingface.co/sergiogmn/Qwen4-35B-A3B-Cyber-GGUF) 面向授权的安全评估、漏洞分析、检测工程和威胁情报，对攻防类问题的拒答率被刻意降低。请只在授权范围内使用，不要直接开放给不受信任的用户。

- 只安装 74 MB 的 GGUF LoRA，以强度 `1.0` 叠加在原版 Unsloth `UD-IQ2_XXS` 上，不占用额外的权重空间。上游最小的完整 GGUF（`GSQ-RCO-IQ3_XXS`）为 37.3 GB，超出 18 GB 统一内存机型的实用范围。
- 上游的 LoRA 成绩是在 `Q4_K_M` 底座上测得的。叠加在 `UD-IQ2_XXS` 上可以正常工作，效果会略低一些。
- 开启思考模式时拒答最少。它在难题上会想得更久，建议使用默认的 `long` 配置（32K 上下文），给它留足够的输出空间。
- 在 M3 Pro、18 GB 统一内存上实测生成速度约 35 token/s。

## 聊天和项目操作

| 命令 | 用途 |
| --- | --- |
| `qwen` | 终端聊天。用 `/read 文件路径` 加入文件，用 `/exit` 退出 |
| `qwen-work` | 以当前目录为项目，读文件、搜索、创建和定点编辑文本，也能查 macOS 实时内存 |
| `qwen-work "/路径/项目"` | 显式指定项目目录 |
| `qwen-work -p "帮我找出程序入口"` | 处理一次任务并退出 |
| `qwen-work --full-access` | 以当前 macOS 账号的权限执行 Shell 命令 |
| `qwen-dsh "找出程序入口"` | 用可选的 DSH 在当前项目运行一次任务 |

文字服务监听 `127.0.0.1:8094`，可在浏览器打开，也提供 Base URL 为 `http://127.0.0.1:8094/v1` 的 OpenAI 兼容接口。API 模型名为 `qwen4-35b-a3b`，实际权重以 `qwen-model status` 为准。上下文长度取决于下方的速度配置。闲置 5 分钟后会卸载模型，下一次请求按需加载。[本机浏览器聊天](http://127.0.0.1:8094/)

### 速度配置

所有文字模式共用一个速度配置。切换时会重启当前文字服务，配置保存在 `~/.config/qwen4-mac/profile`。

```bash
qwen-model profile        # 查看当前配置
qwen-model profile fast   # MTP 推测解码
qwen-model profile long   # 默认，长上下文
```

| 配置 | 上下文 | 生成速度 | 读取提示 | 适合 |
| --- | --- | --- | --- | --- |
| `long`（默认） | 32,768 token | 约 37 token/s | 约 320 token/s | 读文件、多轮工具调用、长对话 |
| `fast` | 16,384 token | 约 39–54 token/s，平均约 49 | 约 270 token/s | 短问答、长篇生成 |

以上在 M3 Pro、18 GB 统一内存上以 Cyber LoRA 模式实测。旧版默认的 8K 上下文为约 37 token/s 生成、约 270 token/s 读取。

- 这个模型 41 层中只有 11 层是完整注意力，其余是状态固定的线性注意力，所以扩大上下文只多占不到 1 GB。真正的上限是 GPU 可用内存和读取提示的速度。
- `fast` 使用模型自带的 MTP 预测层。草稿上下文要占用额外的 GPU 内存，在 18 GB 机型上 24K 以上或 ubatch 512 会导致 Metal 内存不足，所以固定为 16K、ubatch 256。
- `qwen-work` 会按服务的上下文自动调整预算。在 32K 下，单次工具结果最多 5,600 字符，每个问题最多 12 轮工具调用，单次回复最多 4,096 token，读文件每页 96 行。在 8K 下保持原来的 1,400 字符、6 轮、1,536 token、24 行。
- 服务的提示缓存限制在 2 GiB 内存（`--cache-ram 2048`），减少 18 GB 机型上的交换。

`qwen-work` 的项目文件工具限定在选定目录内。重复调用或达到工具轮次上限时，它会整理已有结果，供当前会话继续追问。

DSH 使用 `workspace-write` 模式。固定的配置保留文件读写、搜索和 Bash，并关闭会话日志上传与遥测。用 `--json` 取得 `sessionId` 后，可以在同一个项目目录恢复会话。[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)

```bash
qwen-dsh --json "读一下 README，说明如何运行测试"
qwen-dsh --session-id 'session-替换为上一步的完整ID' "接着检查测试配置"
```

## 校验和排查

发布包附带 `.sha256` 文件。在文件所在目录先验证压缩包，再解压。

```bash
shasum -a 256 -c qwen4-mac-v0.2.0-macos-arm64.tar.gz.sha256
```

安装后用 `--check` 验证现有权重和终端入口。校验选装组件时，附上对应的安装选项。

```bash
python3 install.py --check --with-atomic --with-cyber --with-image --with-dsh
```

| 文件 | 位置 |
| --- | --- |
| 终端命令 | `~/.local/bin/` |
| 模型与启动脚本 | `~/Models/` |
| 运行器 | `~/.local/opt/` |
| 文字服务日志 | `~/.local/state/qwen4-35b/service.err.log` |
| DSH 会话 | `~/.local/state/qwen-dsh/` |
| 图像输出 | `~/Pictures/Qwen-Image-2.1/` |

图像模式需要 Transformer、文本编码器和 VAE 三个文件。模型下载因磁盘空间不足而暂停时，腾出空间再运行原命令即可续传。安装器遇到内容不同的同名终端入口会报告路径，便于保留已有脚本后再安装。

## 构建发布包

```bash
python3 -m unittest discover -s tests -v
python3 build_release.py v0.2.0
```

Git 标签的版本与安装清单一致时，GitHub Actions 会测试、打包和发布。发布包提供安装器、终端入口、固定版本清单和校验文件。权重从 Hugging Face 按需获取。[发布工作流](.github/workflows/release.yml) · [llama.cpp b12977](https://github.com/ggml-org/llama.cpp/releases/tag/b12977) · [stable-diffusion.cpp 固定构建](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1221-9e2415c)
