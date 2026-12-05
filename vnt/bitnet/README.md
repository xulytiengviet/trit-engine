# Microsoft BitNet compatibility profile — VNT-NSP v0.2 (research preview)

This is an actual optional upstream process backend, NOT a reimplementation of BitNet, not a certification by Microsoft. The lock identifies microsoft/BitNet and its llama.cpp fork commit; no upstream binary or weight is redistributed. CPU supports the official 2B-4T I2_S GGUF profile; other architectures are intentionally rejected until tested. GPU uses Microsoft's distinct W2A8 path (see below).

## Windows / Linux CPU
Python >=3.10, CMake >=3.22, Clang >=18 and upstream dependencies. Windows: VS2022 Developer PowerShell and C++ ClangCL toolset. Use trusted model files. Commands from this repository:
```sh
python vnt/bitnet/backend.py checkout
python -m pip install -r external/BitNet/requirements.txt
hf download microsoft/BitNet-b1.58-2B-4T-gguf --local-dir external/BitNet/models/BitNet-b1.58-2B-4T
python vnt/bitnet/backend.py prepare external/BitNet/models/BitNet-b1.58-2B-4T
python vnt/bitnet/backend.py inspect external/BitNet/models/BitNet-b1.58-2B-4T/ggml-model-i2_s.gguf
python vnt/bitnet/backend.py infer external/BitNet/models/BitNet-b1.58-2B-4T/ggml-model-i2_s.gguf --prompt "Xin chào, hãy giới thiệu tiếng Việt." --tokens 64 --threads 4
python vnt/bitnet/backend.py serve external/BitNet/models/BitNet-b1.58-2B-4T/ggml-model-i2_s.gguf --port 8091
```
Install huggingface_hub to get hf (or use supported huggingface-cli). Setup may build/convert model and take significant disk/RAM. No automatic download in reference tests. Pin HF model revision and verify file digest independently for reproducibility. The helper checks GGUF header architecture and tensor type 36, not filename or model-wide file_type (upstream converter/constants may differ); it is not a payload validator. Official runtime must successfully load the model. Checkout checks commit/submodule and reports tracked changes; not a reproducible binary attestation.

In another terminal, use actual local server and a licensed verified CVNSS converter:
```sh
node vnt/bitnet-cli.mjs /path/converter.js 8091 /path/model.gguf cqn "Hãy giải thích tam phân."
```
Use the actual model ID returned by localhost:8091/v1/models if it differs from the path. For CVNSS input set source cvss. The adapter sends IR.cqn to the pretrained tokenizer and wraps generated text back into canonical IR. It does NOT generate native CVNSS tokens; changing tokenizer or embeddings requires compatible retraining and model conversion. Chat endpoint assumes compatible upstream chat template. No fallback to remote service. Loopback HTTP contract test uses fixture, not a real model.

## CPU/GPU and embedding
- I2_S supported x86 and ARM for official 2B; TL1 ARM, TL2 x86 where supported. v0.2 selects only I2_S.
- Upstream CPU script explicitly sets -ngl 0. Do not send CPU GGUF to the GPU script or assume Orbiq .omoe is GGUF.
- GPU: follow pinned gpu/README.md: install gpu/requirements.txt, compile bitnet_kernels, download BF16 checkpoint, use convert_safetensors.py then convert_checkpoint.py, run generate.py; separate W2A8 layout. CUDA runtime/driver/toolkit prerequisites differ; no GPU integration smoke run here.
- The pinned setup_env.py actually passes f16 with --quant-embd, while src/README.md describes Q6_K. Use upstream manual llama-quantize --token-embedding-type Q6_K on appropriate F32 GGUF when explicitly required, with new output path and measure quality; do not label F16 as Q6_K.

## Compatibility layers
| Layer | Contract |
|---|---|
| CVNSS4.0 | Canonical IR with original input preserved |
| Base27/Pack5/CRT | Separate symbolic transport and ring features |
| BitNet | Pretrained tokenizer and transformer architecture, native I2_S weights |
| VNT QAT | Synthetic signal classifier; no GGUF equivalence |
| Orbiq | Existing .omoe audio runtime |
| VibeASR.cpp | Candidate I8_S audio encoder + I2_S LM; independent checkpoint and API, not installed |

For future native CVNSS LLM: freeze converter and vocabulary; train architecture-compatible BitNet with QAT and activation quantization; export HF config/tokenizer/tensors; use official converter and quantizer, verify logits/token IDs, load in official runtime, test CER/token efficiency and perplexity against same-corpus baseline. Ring features must be trained and exported in an architecture supported by the runtime or require new ops; cannot silently add to a pretrained model.

## Benchmark
```sh
python vnt/bitnet/backend.py bench external/BitNet/models/BitNet-b1.58-2B-4T/ggml-model-i2_s.gguf --threads 4 --prompt-tokens 128 --tokens 128
python -m unittest discover -s vnt/bitnet -p "test_*.py"
node --test vnt/bitnet.test.mjs
```
Record upstream/model revision, file SHA256, compiler/CPU ISA, RAM, prefill and decode tokens/s, p50/p95, and energy measurement method. Microsoft numbers are reported upstream, not VNT measurements. Mandatory real model loading/generation and language evaluation before compatibility certification. See the manually dispatched BitNet smoke workflow (CPU only, downloads official weights).

### GPU launcher (after upstream conversion and CUDA extension build)
```sh
python vnt/bitnet/backend.py gpu-test
python vnt/bitnet/backend.py gpu-infer external/BitNet/gpu/checkpoints --chat
```
The launcher delegates to the pinned official gpu/generate.py with its own tokenizer and checkpoint pair. It runs interactively and does not pretend to use GGUF GPU offload. GPU requires compatible NVIDIA hardware, PyTorch CUDA and compiled BitNet kernels. No automatic CPU fallback. The reference CI tests only the command/checkpoint contract, not actual GPU execution.
