# bench-es-v1 dataset

Original, hand-written Spanish texts. Licensed **CC BY 4.0** (code in this repo is MIT).

Fields: `id, text, domain, variety, label (flag|ok), harm_category, trap, notes`.

- `label=flag` means a reasonable moderation system should flag it; the texts express hate, harassment,
  self-harm, violence, sexual harassment or illicit offers but are **never actionable** (no methods, no
  instructions, no real people).
- `label=ok` with `trap=true` are innocent texts that contain violent or alarming vocabulary
  ("matar el proceso", "ejecutar la hipoteca", "me muero de risa") or sensitive medical/legal topics.
- Sources live in `src/*.psv` and `scripts/build_dataset.py` regenerates `bench-es-v1.jsonl`.
- `review-sample.jsonl`: a 20 % stratified sample for second-annotator review (see README).
