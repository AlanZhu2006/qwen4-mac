#!/bin/sh
set -eu

model_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
runner="$HOME/.local/opt/stable-diffusion.cpp-9e2415c/sd-cli"
output_dir="$HOME/Pictures/Qwen-Image-2.1"
prompt=${1-}

if [ ! -x "$runner" ] || [ -z "$prompt" ]; then
    printf '%s\n' '请安装图像运行器并提供图像提示词。' >&2
    exit 1
fi

mkdir -p "$output_dir"
job_dir=$(mktemp -d "$output_dir/render-XXXXXX")
output="$job_dir/image.png"

if "$runner" \
    --diffusion-model "$model_dir/qwen-image-2.1-step90000-Q4_K_M.gguf" \
    --llm "$model_dir/Qwen3VL-8B-Instruct-Q4_K_M.gguf" \
    --vae "$model_dir/qwen_image_2.1_vae_bf16.safetensors" \
    --backend diffusion=MTL0,te=cpu,vae=cpu --offload-to-cpu --mmap --vae-tiling \
    --width 512 --height 512 --steps 20 --sampling-method euler --cfg-scale 5.0 \
    --negative-prompt ' ' --prompt "$prompt" --output "$output" && [ -s "$output" ]; then
    printf '已保存图像 %s\n' "$output"
else
    rmdir "$job_dir" 2>/dev/null || true
    printf '%s\n' '未能生成图像。' >&2
    exit 1
fi
