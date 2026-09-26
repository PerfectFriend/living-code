# Session Details: Nemotron Lightning Conversion and Ollama Deployment

## Context
This session involved converting the NVIDIA Nemotron 3.5 Lightning 30B model to GGUF format and deploying it via Ollama on an AMD GPU system (HawkPoint/iGPU gfx1103).

## Key Commands and Steps

### Environment Setup
```bash
export HSA_OVERRIDE_GFX_VERSION=gfx1103
export ROCR_VISIBLE_DEVICES=0
export OLLAMA_NUM_GPU_LAYERS=35
```

### Model Download
Used `huggingface_hub.snapshot_download` with resume capability:
```python
from huggingface_hub import snapshot_download
snapshot_download(
    repo_id='nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4',
    local_dir='/home/thomas/models/nemotron-lightning',
    local_dir_use_symlinks=False,
    resume_download=True
)
```

### Model Verification
Checked that all 52 safetensors files were present:
```bash
ls *.safetensors | wc -l  # Should return 52
```

### Model Conversion
Built llama.cpp with HIP support and converted to GGUF q8_0:
```bash
# In llama.cpp directory
mkdir -p build && cd build
cmake .. -DGGML_HIP=on
make -j$(nproc)
./llama-convert-hf-to-gguf.py /home/thomas/models/nemotron-lightning --outtype q8_0 --outfile /home/thomas/models/nemotron-lightning/nemotron-3.5-lightning.q8_0.gguf
```
Note: The conversion took approximately 3.5 hours and produced a 19.9GB GGUF file.

### Ollama Model Creation
Created Modelfile without GPU layer parameters (controlled via env var):
```bash
cat > Modelfile << 'EOF'
FROM ./nemotron-3.5-lightning.q8_0.gguf
TEMPLATE """{{ if .System }}<|start_header_id|>system<|end_header_id|>

{{ .System }}<|eot_id|>{{ end }}{{ if .Prompt }}<|start_header_id|>user<|end_header_id|>

{{ .Prompt }}<|eot_id|>{{ end }}<|start_header_id|>assistant<|end_header_id|>

{{ .Response }}<|eot_id|>"""
PARAMETER stop "<|start_header_id|>"
PARAMETER stop "<|end_header_id|>"
PARAMETER stop "<|eot_id|>"
PARAMETER temperature 0.7
PARAMETER top_p 0.9
EOF

ollama create nemotron-lightning -f Modelfile
```

### Testing
Verified model works with a simple prompt:
```bash
ollama run nemotron-lightning "Say hello in Russian."
```

### Notification
Sent completion message via Hermes:
```bash
hermes send --to telegram:-1004431090317:252 "✅ Model nemotron-lightning created and Ollama server is running."
```

## Errors Encountered and Solutions

1. **Space Errors During Conversion**: 
   - Error: `[Errno 28] No space left on device` when trying to install torch in venv
   - Solution: Cleared pip caches and ensured sufficient disk space before conversion
   - Commands: `pip cache purge` and `df -h /`

2. **Model File Verification**:
   - Error: Missing `model-00052-of-00052.safetensors` initially
   - Solution: Used `huggingface_hub` to download the specific missing file
   - Command: `hf_hub_download(repo_id='nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4', filename='model-00052-of-00052.safetensors', local_dir='/home/thomas/models/nemotron-lightning')`

3. **llama-quantize Validation Error**:
   - Error: `failed to validate GGUF with llama-quantize without compatibility patches: llama-quantize failed: exit status 1`
   - Context: Occurred when trying to create Ollama model with incorrect Modelfile parameters
   - Solution: Removed `num_gpu_layers` parameter from Modelfile; GPU layers controlled exclusively via `OLLAMA_NUM_GPU_LAYERS` environment variable

4. **Hermes Send Errors**:
   - Error: `hermes: error: unrecognized arguments: -1004431090317:252`
   - Solution: Corrected the target format to `telegram:-1004431090317:252` (platform:chat_id:thread_id)

5. **Ollama Serve Process Issues**:
   - Error: `pkill: killing pid failed: Operation not permitted` when trying to stop ollama serve
   - Solution: Used proper background process management with `nohup` and process tracking

## Performance Notes
- The q8_0 quantized model is approximately 19.9GB
- GPU offloading with 35 layers provides good balance between VRAM usage and performance
- Monitor GPU utilization with tools like `rocminfo` or system monitors during inference

## Recommendations for Future Sessions
1. Always verify all safetensors files are present before conversion
2. Use environment variables for GPU configuration, not Modelfile parameters
3. Keep the Modelfile simple; control behavior via environment variables and CLI flags
4. When sending Hermes messages, use the exact format: `platform:chat_id:thread_id`
5. Consider using q4_K_M or q5_K_M quantization for better size/quality tradeoff if q8_0 is too large