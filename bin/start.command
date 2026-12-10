#!/bin/sh
set -eu

model_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
model_prefix="$model_dir/Qwen4-35B-A3B-UD-IQ2_XXS"
runner="$HOME/.local/opt/llama-b12977/llama-server"

if [ ! -x "$runner" ]; then
    printf '%s\n' '找不到 llama.cpp 运行器。' >&2
    exit 1
fi

if [ ! -r "$model_prefix-00001-of-00002.gguf" ] || [ ! -r "$model_prefix-00002-of-00002.gguf" ]; then
    printf '%s\n' '模型权重尚未全部下载。' >&2
    exit 1
fi

exec "$runner" \
    --model "$model_prefix-00001-of-00002.gguf" \
    --alias qwen4-35b-a3b \
    --host 127.0.0.1 --port 8094 --offline \
    --device MTL0 --sleep-idle-seconds 300 \
    --load-mode mmap --lazy-mode on --override-tensor per_layer_token_embd=CPU \
    --ctx-size 8192 --parallel 1 --batch-size 128 --ubatch-size 128 \
    --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.01 --presence-penalty 1.5
