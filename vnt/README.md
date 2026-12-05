# VNT-NSP — research preview v0.2
Vietnamese Native Ternary Neural Signal Processing / Xử lý tín hiệu neural tam phân nguyên bản cho tiếng Việt. Additive research modules: upstream Orbiq C++20/CUDA is unchanged and retains Apache-2.0. No model weights redistributed.

## Run
- Node 22+: `node --test vnt/test.mjs`
- Optional licensed converter: set CVNSS_ORACLE to the local file then repeat test. Studio imports only the exact SHA-256 and self-tested converter; proprietary converter is not shipped.
- `python -m http.server 8000 --directory docs`, open http://localhost:8000. GitHub Pages should serve main /docs, or use Actions workflow if enabled.
- CPU reference: `c++ -std=c++20 -O2 -Wall -Wextra -Werror vnt/native/test.cpp -o /tmp/vnt-test && /tmp/vnt-test`
- QAT experiment: install PyTorch for your platform, then `python vnt/train.py --steps 400 --out vnt-model.json`. This is a synthetic aligned 3-PAM classifier, not a trained Vietnamese speech model. Holdout seed differs from training. The exported ternary model is a research JSON, not .omoe.
- Existing Orbiq TTS: follow root README. Text adapter uses IR.cqn for preexisting model; never swap pretrained BPE without retraining. Native CVNSS acoustic heads are future work.

## Contracts
Transport byte-pair base27 (not official linguistic alphabet): each UTF-8 byte becomes two base27 digits (quotient/remainder); each digit becomes three balanced trits. Pack5 uses unsigned base3 (digit=t+1); canonical padding zeros. CRT n mod 4 / n mod 27; inverse (81a+28b) mod 108. Preserve IR original/source and converter fields; canonical conversion itself is many-to-one. Ring phase is a feature, not a unique encoding of multiple independent variables. Frame VNT1 = magic bytes 56 4e 54 01, big-endian uint32 payload length, CRC32, payload; limit 16384 bytes including header. CRC is error detection, not authentication. 3-PAM PCM16 16 kHz, eight samples per trit, levels ±12000/0, threshold ±6000. Only aligned digital loopback is supported; not microphone/RF synchronized modem. WAV canonical header only. Speech bridge uses browser baseline, may require online service; never claimed native ternary TTS/STT.

## Integration priorities
Registry at docs/vnt/registry.json contains ecosystem and outside candidates from the supplied notes. References are not installed, not verified license assertions. P0: B27/CIR/Tokenizer/B27-G2P conformance, Fun-ASR/CosyVoice and KorvaTTS/Eliana baselines. P1: native phoneme/tone decoder, speech token distillation, QAT and CUDA trit GEMM. P2: WASM/ESP32 limited command tasks, biosignal/Rhythm. Preserve all upstream notices; audit source, weights, corpus licenses separately; do not redistribute proprietary converter. GPL services require legal review, process isolation alone is not a guarantee.

## Acceptance
Exhaustive 27/108/243/256 transport checks; CRC rejection; compare native kernel to reference; speaker-disjoint ASR CER/WER; TTS MOS, tone error, TTFA p50/p95 and RTF with hardware; matched FP32 vs ternary vs ring ablations. Real ASR/TTS, CUDA trit kernels, live channel synchronization, independent corpus and edge benchmarks remain unimplemented. No stable or SOTA claim.

## Local integration bridges
Use a trusted checkout of B27-G2P (pin the reviewed commit in production). The bridge directly calls its JS phoneme API; unresolved codes stay explicit. For Orbiq, start orbiq-server per upstream README, with local model weights. For ASR, start a separately installed OpenAI-compatible transcription server on loopback, e.g. a supported Fun-ASR or PhoWhisper deployment; not all checkpoints expose that protocol without an adapter. No API keys or remote hosts are accepted here.
```sh
node vnt/cli.mjs ir /path/converter.js cqn "Tôi yêu tiếng Việt."
node vnt/cli.mjs g2p /path/converter.js ../B27-G2P "Tôi yêu tiếng Việt."
node vnt/cli.mjs tts /path/converter.js 8080 output.wav "Tôi yêu tiếng Việt."
node vnt/cli.mjs asr /path/converter.js 8001 local-model input.wav
node --test vnt/test.mjs vnt/bridge.test.mjs
```
Speech endpoints are CQN bridges, not native CVNSS neural heads. The HTTP test uses a mock loopback provider, not actual model weights. Exported QAT JSON can be loaded into docs/vnt/neural.mjs inferQAT(model, samples); eight samples normalized by 12000. The experimental classifier is not plugged into the strict reference decoder, and it does not correct packet corruption.

## Microsoft BitNet backend
[Compatibility profile and real CPU smoke](bitnet/README.md). Pinned upstream CPU I2_S path; official GPU W2A8 is separate. VNT transport and synthetic QAT are not BitNet weight formats. Live model inference required before compatibility certification.
