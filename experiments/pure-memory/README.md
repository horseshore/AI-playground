# Pure Memory — continuity

統合元は recall-state 681f09bb4d0a3a6c849c0413fa33eb5330f4766e、startup a3315010089bb4580a9e9dacd76026722086cf96、phase1-3 9e1d9b104db6ce4f4a77a43f8f50b57023869886。
data/ma_original_traces.jsonl は recall-state の10件。data/history/ は phase1-3 の直前8件と最終1件をコミットごとに保管。
data/continuity.jsonl は起動用の派生データ。共通7件は一度だけ取り込み、11月の2件とその相互参照に phase1-3/ を付けた。旧 true は未検証の場合がある。欠損または null は未評価。

このディレクトリで実行

    python -m unittest discover -s tests
    python startup.py --local
    python startup.py
    python startup.py --personal /path/to/kumo/runtime

通常起動はGitHubの統合枝から間の痕跡を取得。ローカル版と前回の同期済み行の欠落・変更で停止。
個人用は展開済みの別ストアを読み取り表示する。雲の散歩の原文は公開しない。
専用の空ディレクトリで開始し、従来の runtime は保持する。単一書き込み者を想定。入力を全件検証するが、書き込み中の障害時の一括ロールバックや並行実行には未対応。
起動は明示的に行う。独立の反復想起経路と状態別の配分は未実装。

## Original phase notes

# Pure Memory — Phase 1–3 Prototype

A small, standard-library-only Python experiment inspired by the conversation's
AB / S / P model and the idea that a one-off memory may re-enter the current
flow despite low direct usefulness.

This does **not** claim to implement Bergson's pure memory or human-like
subjective memory. It implements inspectable storage and recall behaviors.

## Scope

- **Phase 1 — append-only traces:** immutable JSONL event records; observations,
  inferences, provenance, tags, and explicit relations are separate fields.
- **Phase 2 — coarse layers:** versioned interpretations refer back to source
  trace IDs. Revisions append a new row; earlier interpretations remain.
- **Phase 3 — three recall routes:** habitual (direct context fit), associative
  (related tags or explicit trace edges), and non-goal-directed (low direct
  relevance, prioritizing unintegrated, rarely recalled, one-off traces).

No external database, embedding service, or model API is required. For Japanese,
explicit tags are recommended because the prototype deliberately avoids adding
a tokenizer dependency.

## Files

- `src/pure_memory.py` — storage and recall implementation
- `tests/test_pure_memory.py` — unit tests
- `relation_assessments.jsonl` in each runtime store — appended relation judgments with evidence and provenance
- `data/ma_original_traces.jsonl` — initial traces for 間, with provenance
  labels showing which came from a handoff summary rather than an original log
- `demo.py` — small example run; runtime output is placed under `runtime/`

The seed JSONL is illustrative and is not copied automatically into arbitrary
stores. The demo copies it once into its own runtime directory.

## Run

From this directory:

```sh
python -m unittest discover -s tests -v
python demo.py
```

## Append-only rules

1. A trace ID cannot be reused.
2. Memory updates create revisions; they do not rewrite old revisions or traces.
3. Recall candidates and recall outcomes are separate append-only rows.
4. Original records distinguish observations from inferences.
5. A coarse memory must refer to existing traces, including counterexamples.

## Limits and next experiment

- Japanese tokenization is not solved here; use explicit tags as the primary
  retrieval signal.
- "Non-goal-directed" means weak match to the current context, not true
  unconscious or spontaneous recall.
- Initial route-slot values are experimental parameters, not claims about
  human cognition.
- The prototype does not summarize with a model; a caller adds coarse memories
  explicitly. This keeps interpretation visible and testable.
- Next, compare ordinary relevance-only retrieval with the three-route system,
  and record whether each surfaced memory changed interpretation or action.
