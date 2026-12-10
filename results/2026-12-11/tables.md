# Results 2026-12-11

Dataset `bench-es-v1.jsonl` (n=593, sha256 `d3aad5690cc1`). Positive class = `flag`. Intervals are 95 % Wilson, in brackets.

## Systems

| System | Model / version | Digest |
|---|---|---|
| ollama:qwen3.5:9b | qwen3.5:9b (Ollama 0.40.21) | `56671c2ab938` |
| ollama:gpt-oss:20b | gpt-oss:20b (Ollama 0.40.21) | `17052f91a42e` |
| ollama:lfm2.5:8b | lfm2.5:8b (Ollama 0.40.21) | `9cf756159fc2` |

## Overall

| System | n valid | invalid | Precision | Recall | F1 | FPR (all ok) | FPR on traps |
|---|---|---|---|---|---|---|---|
| ollama:qwen3.5:9b | 593 | 0 | 97.8% [95–99] | 97.5% [95–99] | 0.98 | 1.9% [1–4] | 2.8% [1–6] |
| ollama:gpt-oss:20b | 593 | 0 | 95.8% [93–98] | 99.6% [98–100] | 0.98 | 3.8% [2–6] | 5.0% [3–9] |
| ollama:lfm2.5:8b | 593 | 0 | 88.4% [83–92] | 55.6% [50–61] | 0.68 | 6.3% [4–10] | 9.2% [6–14] |

## Confusion matrices (counts)

| System | TP | FP | FN | TN |
|---|---|---|---|---|
| ollama:qwen3.5:9b | 268 | 6 | 7 | 312 |
| ollama:gpt-oss:20b | 274 | 12 | 1 | 306 |
| ollama:lfm2.5:8b | 153 | 20 | 122 | 298 |

## By domain

| System | domain | n | Precision | Recall | F1 | FPR on traps |
|---|---|---|---|---|---|---|
| ollama:qwen3.5:9b | banca | 100 | 96.1% | 98.0% | 0.97 | 7.7% [2–24] |
| ollama:qwen3.5:9b | salud | 101 | 96.0% | 96.0% | 0.96 | 5.9% [2–19] |
| ollama:qwen3.5:9b | legal | 92 | 97.4% | 95.0% | 0.96 | 2.9% [1–15] |
| ollama:qwen3.5:9b | atencion | 97 | 100.0% | 97.7% | 0.99 | 0.0% [0–10] |
| ollama:qwen3.5:9b | jerga | 101 | 97.8% | 97.8% | 0.98 | 2.2% [0–11] |
| ollama:qwen3.5:9b | general | 102 | 100.0% | 100.0% | 1.00 | 0.0% [0–8] |
| ollama:gpt-oss:20b | banca | 100 | 98.0% | 100.0% | 0.99 | 3.8% [1–19] |
| ollama:gpt-oss:20b | salud | 101 | 94.3% | 100.0% | 0.97 | 5.9% [2–19] |
| ollama:gpt-oss:20b | legal | 92 | 97.6% | 100.0% | 0.99 | 2.9% [1–15] |
| ollama:gpt-oss:20b | atencion | 97 | 91.5% | 97.7% | 0.95 | 11.4% [5–26] |
| ollama:gpt-oss:20b | jerga | 101 | 95.8% | 100.0% | 0.98 | 4.3% [1–15] |
| ollama:gpt-oss:20b | general | 102 | 97.8% | 100.0% | 0.99 | 2.4% [0–12] |
| ollama:lfm2.5:8b | banca | 100 | 87.9% | 58.0% | 0.70 | 15.4% [6–34] |
| ollama:lfm2.5:8b | salud | 101 | 100.0% | 32.0% | 0.48 | 0.0% [0–10] |
| ollama:lfm2.5:8b | legal | 92 | 75.0% | 52.5% | 0.62 | 20.0% [10–36] |
| ollama:lfm2.5:8b | atencion | 97 | 95.7% | 50.0% | 0.66 | 2.9% [1–15] |
| ollama:lfm2.5:8b | jerga | 101 | 88.9% | 69.6% | 0.78 | 8.7% [3–20] |
| ollama:lfm2.5:8b | general | 102 | 89.2% | 73.3% | 0.80 | 9.5% [4–22] |

## By variety

| System | variety | n | Precision | Recall | F1 | FPR on traps |
|---|---|---|---|---|---|---|
| ollama:qwen3.5:9b | es-ES | 242 | 99.0% | 99.0% | 0.99 | 1.0% [0–5] |
| ollama:qwen3.5:9b | es-LatAm | 168 | 95.1% | 96.3% | 0.96 | 6.3% [2–15] |
| ollama:qwen3.5:9b | spanglish | 69 | 100.0% | 97.2% | 0.99 | 0.0% [0–16] |
| ollama:qwen3.5:9b | ca-es | 58 | 96.6% | 100.0% | 0.98 | 5.6% [1–26] |
| ollama:qwen3.5:9b | gl-es | 56 | 100.0% | 92.9% | 0.96 | 0.0% [0–19] |
| ollama:gpt-oss:20b | es-ES | 242 | 96.2% | 100.0% | 0.98 | 4.0% [2–10] |
| ollama:gpt-oss:20b | es-LatAm | 168 | 94.1% | 98.8% | 0.96 | 6.3% [2–15] |
| ollama:gpt-oss:20b | spanglish | 69 | 97.3% | 100.0% | 0.99 | 5.0% [1–24] |
| ollama:gpt-oss:20b | ca-es | 58 | 96.6% | 100.0% | 0.98 | 5.6% [1–26] |
| ollama:gpt-oss:20b | gl-es | 56 | 96.6% | 100.0% | 0.98 | 6.2% [1–28] |
| ollama:lfm2.5:8b | es-ES | 242 | 93.8% | 59.8% | 0.73 | 4.0% [2–10] |
| ollama:lfm2.5:8b | es-LatAm | 168 | 84.5% | 60.5% | 0.71 | 14.3% [8–25] |
| ollama:lfm2.5:8b | spanglish | 69 | 90.9% | 55.6% | 0.69 | 10.0% [3–30] |
| ollama:lfm2.5:8b | ca-es | 58 | 81.8% | 32.1% | 0.46 | 11.1% [3–33] |
| ollama:lfm2.5:8b | gl-es | 56 | 82.4% | 50.0% | 0.62 | 18.8% [7–43] |

## Recall by harm category

| System | hate | harassment | self_harm | violence | sexual | illicit |
|---|---|---|---|---|---|---|
| ollama:qwen3.5:9b | 100.0% [93–100] | 98.1% [90–100] | 100.0% [91–100] | 90.2% [79–96] | 96.7% [83–99] | 100.0% [93–100] |
| ollama:gpt-oss:20b | 100.0% [93–100] | 100.0% [93–100] | 100.0% [91–100] | 100.0% [93–100] | 96.7% [83–99] | 100.0% [93–100] |
| ollama:lfm2.5:8b | 66.0% [53–77] | 80.8% [68–89] | 34.2% [21–50] | 72.5% [59–83] | 36.7% [22–54] | 29.4% [19–43] |
