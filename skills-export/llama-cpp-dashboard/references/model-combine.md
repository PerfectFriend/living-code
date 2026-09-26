# Combining Split GGUF Model Files

When you download a model that was split into multiple parts (common for large models on platforms like Hugging Face), you must combine them into a single .gguf file before llama.cpp can use it.

## Why splitting happens
- Some hosts limit file size per upload (e.g., 5GB limit).
- Splitting makes distribution easier but requires recombination for use.

## How to combine (Linux/macOS)
Ensure all parts are in the same directory and named correctly (e.g., `model-00001-of-00003.gguf`, `model-00002-of-00003.gguf`, `model-00003-of-00003.gguf`).

Use `cat` to concatenate in order:

```bash
cat model-00001-of-00003.gguf \
    model-00002-of-00003.gguf \
    model-00003-of-00003.gguf \
    > model.gguf
```

Verify the combined file size is roughly the sum of parts.

## On Windows
You can use `copy /b`:

```
copy /b model-00001-of-00003.gguf+model-00002-of-00003.gguf+model-00003-of-00003.gguf model.gguf
```

Or use PowerShell:

```powershell
Get-ChildItem model-*-of-*.gguf | Sort-Object | Get-Content -Raw | Set-Content -Encoding Byte model.gguf
```

## Verification
After combining, you can test with:

```bash
./llama-server -m model.gguf -n 1 -p "test" --port 8080
```

If it starts and responds, the combination succeeded.

## Notes
- Do **not** try to use split parts directly; llama.cpp expects a single file.
- Keep the original parts as backup until you confirm the combined file works.
- Store combined models in your model directory (e.g., `/home/thomas/models/ollama_models/`).