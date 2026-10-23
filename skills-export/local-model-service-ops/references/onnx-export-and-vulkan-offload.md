# Exporting an in-house transformer to ONNX, and what actually runs it on AMD/Linux

Applies to models built as `encoder (HF transformer) + custom head` where the decision is read out of
per-token logits at marked positions (not a pooled embedding). The head and the Python-side readout are
what usually block off-the-shelf runtimes — plan around them, not around the encoder.

## Export only the module; keep tokenization/readout in Python

Export the `nn.Module` (encoder + head) and feed it integer inputs built by the app's own code. The
input builder is cheap Python and stays debuggable; re-exporting is not.

- Reuse the app's own normalizer for the input format (`Agent._to_internal`, `build_sequence`, …).
  Hand-writing internal question/state dicts gets key names wrong and fails on the first call — the
  app's public dict form is usually NOT the internal one.
- Inputs seen in practice: `input_ids`, `attention_mask`, `marker_pos`, `marker_mask`, `qtype` →
  outputs `logits`, `act_logits`. Declare batch, sequence and marker dims dynamic; nothing else needs it.

## Exporter choice: dynamo with explicit Dim, not the legacy torchscript path

- Use the **dynamo exporter** (`torch.onnx.export(..., dynamo=True, dynamic_shapes={...})`) with
  `torch.export.Dim` objects per axis, opset 18. It requires `onnxscript` in the same venv.
- **The legacy exporter bakes static shapes and corrupts secondary outputs.** Symptoms: a `Reshape`
  error the moment the sequence length differs from the traced one, and a wildly wrong auxiliary head
  (max-abs-diff ~60) while the main path still looks plausible. Never ship an export traced at one
  length only.
- **`nn.TransformerEncoderLayer` exports as a fused op ONNX does not know**
  (`aten::_transformer_encoder_layer_fwd`). Disable the fast path before exporting:
  `torch.backends.mha.set_fastpath_enabled(False)`.
- Weights above ~1 GB land in an external-data sidecar (graph of a few MB + `model.onnx.data`); a 3 MB
  `.onnx` is normal — copy BOTH files or the runtime sees an empty model.

## Validation rules (per output, per length)

- Validate on ≥3 inputs, one of them several times longer than the others — that is what catches baked
  shapes and mask bugs.
- Compare outputs separately and check which one the runtime actually consumes: a large diff on an
  auxiliary head while the decision path matches to ~1e-6 means the export is fine for production.
- Assert the derived DECISION (argmax / softmax probabilities), not just max-abs-diff. Same argmax plus
  |Δp| ~1e-6 across cases is the bar; fp16 exports relax to ~1e-2 on logits but must keep argmax equal.

## Runtime landscape on AMD/Linux (measured)

- **ONNX Runtime has NO Vulkan execution provider** — available providers were `AzureExecutionProvider`
  and `CPUExecutionProvider` only on this box. "ONNX + ORT" is therefore not a GPU route on AMD.
- **ORT-CPU is not a drop-in win over torch-CPU:** measured ~1.7× SLOWER on long inputs (4.9 s vs
  2.9 s at ~1300 tokens) because torch's CPU attention path is better optimized. ONNX on the CPU side
  buys portability, not speed.
- **IREE is the Vulkan route:** `uv pip install iree-base-compiler iree-base-runtime`; verify the device
  first — `iree-run-module --list_devices` must print something like `vulkan://00000000-c400-...`
  (RADV exposes the 780M). Then `iree-import-onnx model.onnx -o model.mlir` →
  `iree-compile --iree-hal-target-backends=vulkan-spirv model.mlir -o model.vmfb` →
  `iree-run-module --device=vulkan --module=model.vmfb --function=main ...`.
- **`iree-import-onnx` needs roughly 4–5× the weight size in RAM** (1.29 GB fp32 → ~5.6 GB peak; it was
  OOM-killed on a 15 GB box with the desktop running). Mitigations, in order: export **fp16** first
  (halves artifact and import peak; on RDNA3 fp16 is also 2× throughput), keep the fp32 model handy as
  the numeric reference, then run the import alone wrapped in
  `systemd-run --user -p MemoryMax=...` so a failure kills the job, not the desktop.

## Dead ends worth stating explicitly

- **llama.cpp / GGUF cannot serve these models:** it exposes pooled embeddings while the readout needs
  logits at marked token positions.
- **ROCm is absent for this class of APU** (`rocminfo` missing, no OpenCL ICD) — Vulkan/RADV is the only
  accelerator path, with rusticl/clover as a distant fallback.

## Deliverable shape for a "can we run it on the GPU?" ask

Report what was exported and validated (with numbers), where the wall actually is (RAM, not driver
support), what the warm CPU baseline already gives, and the exact recipe to resume later (export,
compile, run commands) — ending with the verdict "stay on CPU with a warm service" when the numbers
say so.
