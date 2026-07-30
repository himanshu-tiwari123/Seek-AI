"""
Early retrieval eval (5 labeled queries).

Indexes the synthetic fixture transcript into Qdrant, runs each query,
and reports top-1 / top-3 hit rate using >=50% ground-truth overlap.

Usage (from backend/):
  .\\.venv\\Scripts\\Activate.ps1
  python scripts/eval_search.py

Requires QDRANT_URL (+ QDRANT_API_KEY for cloud) in .env
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))

from app.services import chunker as chunker_service  # noqa: E402
from app.services import embeddings as embeddings_service  # noqa: E402
from app.services import vector_store as vector_store_service  # noqa: E402
from app.services.eval_metrics import is_hit  # noqa: E402

FIXTURES = REPO / "fixtures"
TRANSCRIPT_PATH = FIXTURES / "sample_transcript.json"
QUERIES_PATH = FIXTURES / "eval_queries.json"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def index_fixture() -> tuple[str, int]:
    sample = load_json(TRANSCRIPT_PATH)
    video_id = sample["video_id"]
    chunks = chunker_service.chunk_transcript(sample["segments"])
    chunk_dicts = [c.to_dict() for c in chunks]
    vectors = embeddings_service.embed_passages([c.text for c in chunks])
    count = vector_store_service.upsert_chunks(
        video_id=video_id,
        chunks=chunk_dicts,
        vectors=vectors,
    )
    return video_id, count


def evaluate() -> int:
    queries_doc = load_json(QUERIES_PATH)
    threshold = float(queries_doc.get("overlap_threshold", 0.5))
    queries = queries_doc["queries"]

    print("Indexing fixture transcript into Qdrant…")
    video_id, n_chunks = index_fixture()
    print(f"  video_id={video_id} chunks={n_chunks}")

    top1_hits = 0
    top3_hits = 0

    print("\nResults:")
    for item in queries:
        qid = item["id"]
        query = item["query"]
        gt_start = float(item["t_start"])
        gt_end = float(item["t_end"])

        vector = embeddings_service.embed_query(query)
        hits = vector_store_service.search(
            query_vector=vector,
            limit=3,
            video_id=video_id,
        )

        ranked = []
        for hit in hits:
            ok = is_hit(
                float(hit["start_time"]),
                float(hit["end_time"]),
                gt_start,
                gt_end,
                threshold=threshold,
            )
            ranked.append((ok, hit))

        hit1 = bool(ranked) and ranked[0][0]
        hit3 = any(ok for ok, _ in ranked)
        top1_hits += int(hit1)
        top3_hits += int(hit3)

        best = ranked[0][1] if ranked else None
        best_txt = (
            f"t={best['start_time']:.1f}-{best['end_time']:.1f} score={best['score']:.3f}"
            if best
            else "no hits"
        )
        print(
            f"  {qid}: top1={'HIT' if hit1 else 'MISS'} "
            f"top3={'HIT' if hit3 else 'MISS'} | {query!r} | best {best_txt}"
        )

    n = len(queries)
    top1_rate = top1_hits / n if n else 0.0
    top3_rate = top3_hits / n if n else 0.0
    print(f"\nSummary: top-1={top1_hits}/{n} ({top1_rate:.0%})  "
          f"top-3={top3_hits}/{n} ({top3_rate:.0%})")
    print(f"Overlap threshold: {threshold:.0%} of ground-truth duration")

    # Soft bar for early eval — helps catch broken chunking/embeddings
    if top3_rate < 0.6:
        print("WARNING: top-3 hit rate below 60% — inspect chunking/embeddings.")
        return 1
    print("OK: early eval bar passed (top-3 >= 60%).")
    return 0


if __name__ == "__main__":
    raise SystemExit(evaluate())
