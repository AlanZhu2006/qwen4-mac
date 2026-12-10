#!/bin/sh
set -eu

adapter_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
adapter="$adapter_dir/Qwen4-35B-A3B-Uncensored-LoRA.gguf"
model="$HOME/Models/Qwen4-35B-A3B/Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf"
runner="$HOME/.local/opt/llama-b12977/llama-server"

exec "$runner" \
    --model "$model" --lora-scaled "$adapter:1.8" \
    --alias qwen4-35b-a3b --host 127.0.0.1 --port 8094 --offline \
    --device MTL0 --sleep-idle-seconds 300 \
    --load-mode mmap --lazy-mode on --override-tensor per_layer_token_embd=CPU \
    --ctx-size 8192 --parallel 1 --batch-size 128 --ubatch-size 128 --no-warmup \
    --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.01 --presence-penalty 1.5
