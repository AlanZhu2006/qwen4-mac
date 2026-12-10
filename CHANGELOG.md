# 发布记录

## 未发布

- 新增 `--with-cyber` 和 `qwen-model cyber-lora`。安装固定版本的 Qwen4-35B-A3B-Cyber 74 MB LoRA，以强度 `1.0` 叠加到原版 Unsloth GGUF。
- 切换 LoRA 模式时会核对服务实际加载的适配器。
- 默认上下文从 8,192 提高到 32,768 token，ubatch 从 128 提高到 512，读取提示约快两成。
- 新增 `qwen-model profile fast|long`。`fast` 使用模型自带的 MTP 层做推测解码，16K 上下文，生成速度平均约快三成。
- `qwen-work` 的工具结果、工具轮次、回复长度和读文件页长按服务上下文自动调整。请求超时从 90 秒放宽到 600 秒，长提示不再超时。
- 服务的提示缓存限制在 2 GiB 内存，减少 18 GB 机型上的交换。

## v0.2.0

- 新增交互式 `qwen-model` 菜单，支持切换原版 Unsloth、完整 AtomicChat、AtomicChat LoRA 和图像模式。
- 新增 `--with-atomic`。安装固定版本的 `AD-IQ2_XXS` 两片 GGUF 和官方 LoRA。
- 新增 `--with-image`。安装 ChatR Qwen Image 2.1、文本编码器、VAE 和 Apple Silicon 图像运行器。
- 重写安装与使用文档，补充 Hugging Face 来源、模型大小、发布校验和局部安装指引。

## v0.1.1

- 增加可选 `qwen-dsh` 终端入口。用 `python3 install.py --with-dsh` 安装。
- 固定 DSH `0.2.2-rc.5`、Node.js `24.24.0` 和 npm 依赖，复用已安装的本地 Qwen 模型。
- 为 8,192 token 上下文配置文件读写、搜索和 Bash，支持通过会话 ID 恢复任务。

## v0.1.0

- 固定 Qwen4-35B-A3B 的 `UD-IQ2_XXS` 权重版本和 llama.cpp `b12977`，支持下载续传及 SHA-256 校验。
- 提供浏览器聊天、`qwen` 终端聊天和 `qwen-work` 项目助手。
- 项目助手支持读取、搜索、创建和定点编辑文本文件，查询实时内存，以及通过 `--full-access` 使用本机账号权限运行命令。
- 默认使用 8,192 token 上下文。项目助手单次回复最多 1,536 token。
- 工具调用重复或达到轮次上限后整理结论，已查询证据可供后续追问使用。
