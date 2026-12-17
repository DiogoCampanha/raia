"""
eval.harness.env
================

Configure the process before ``raia`` is imported.

``raia.config`` reads its settings from the environment at import time, so the
evaluation sets them first: provider and model, a throwaway workspace per
process, the evaluation's own vector index, the real MiniLM embedding (see
:mod:`eval.harness.embeddings`), and a more patient retry policy for transient
provider errors (a retry changes nothing in a reply; it only stops a rate
limit from turning into a lost run). The API key comes from the repository's
``.env``, read by ``raia.config`` itself.
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

EVAL_DIR = Path(__file__).resolve().parents[1]
ROOT = EVAL_DIR.parent
RUNS_DIR = Path(os.getenv("RAIA_EVAL_RUNS", ROOT / "runs"))

_READY = False


def setup(provider: str = "anthropic", model: Optional[str] = None, fake_embed: bool = False,
          top_k: int = 12) -> None:
    """Set the environment and patch retrieval to the real embedding. Idempotent."""
    global _READY
    if _READY:
        return
    os.environ["RAIA_LLM_PROVIDER"] = provider
    if model:
        os.environ["RAIA_LLM_MODEL"] = model
    os.environ["RAIA_FAKE_EMBED"] = "1" if fake_embed else "0"
    os.environ["RAIA_AUTH"] = "dev"
    # One persistent workspace: the demo cases' upstream stages are approved
    # there once and read by every later process. Measured runs never reach the
    # approval gate, so they never write to it.
    os.environ["RAIA_WORKSPACE_DIR"] = os.getenv("RAIA_EVAL_WORKSPACE", str(EVAL_DIR / ".workspace"))
    os.environ["RAIA_CHROMA_DIR"] = str(EVAL_DIR / (".chroma_fake" if fake_embed else ".chroma_minilm"))
    os.environ["RAIA_RAG_TOP_K"] = str(top_k)
    os.environ.setdefault("RAIA_LLM_RETRIES", "6")
    os.environ.setdefault("RAIA_LLM_RETRY_BASE_DELAY", "5")
    os.environ.pop("RAIA_DATABASE_URL", None)
    os.environ.pop("RAIA_TRANSCRIPT_KEY", None)

    import raia.rag as rag  # noqa: E402  (after the environment is set)

    if not fake_embed:
        from .embeddings import LocalMiniLMEmbedding

        rag._embedding_function = lambda: LocalMiniLMEmbedding()
        rag._embedding_name = lambda: "raia-eval-minilm"
    if not rag.index_exists():
        rag.ingest_corpus(verbose=False)
    _READY = True


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:  # noqa: BLE001
        return os.getenv("RAIA_EVAL_COMMIT", "unknown")


def describe() -> dict:
    from raia import config

    out = {
        "provider": config.LLM_PROVIDER,
        "model": config.LLM_MODEL,
        "temperature": config.LLM_TEMPERATURE,
        "top_k": config.RAG_TOP_K,
        "corpus_version": config.corpus_version(),
        "fake_embed": config.FAKE_EMBEDDINGS,
        "git_commit": git_commit(),
    }
    if not config.FAKE_EMBEDDINGS:
        from .embeddings import get_model

        out["embedding_sha256"] = _embedding_sha()
    return out


_EMB_SHA = None


def _embedding_sha() -> str:
    global _EMB_SHA
    if _EMB_SHA is None:
        from .embeddings import get_model

        _EMB_SHA = get_model().sha256()
    return _EMB_SHA
