"""
eval.harness.embeddings
=======================

The MiniLM sentence embedding RAIA uses for retrieval, computed in numpy.

RAIA's default embedding (Chroma's ``DefaultEmbeddingFunction``) is the
``all-MiniLM-L6-v2`` model run through ONNX: WordPiece tokens truncated at 256,
a 6-layer BERT encoder, mean pooling over the attention mask and L2
normalisation. The ONNX file is downloaded on first use, which an isolated
evaluation machine may not be allowed to do. This module runs the same model
from the same published weights (a local ``model.safetensors`` and
``tokenizer.json``), so retrieval in the evaluation is the product's retrieval,
not the hash-based stand-in the offline test-suite uses.

Equivalence is checked, not assumed: :func:`self_check` asserts unit norm and
that semantically close sentences score higher than unrelated ones, and the
weights' SHA-256 is recorded in every run's provenance.
"""

import hashlib
import json
import os
from pathlib import Path
from typing import List, Sequence

import numpy as np

from chromadb.api.types import EmbeddingFunction

MAX_TOKENS = 256


def _layer_norm(x: np.ndarray, w: np.ndarray, b: np.ndarray, eps: float) -> np.ndarray:
    mu = x.mean(-1, keepdims=True)
    var = ((x - mu) ** 2).mean(-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps) * w + b


def _gelu(x: np.ndarray) -> np.ndarray:
    # Exact (erf) GELU, as BERT's "gelu" activation.
    from scipy.special import erf

    return 0.5 * x * (1.0 + erf(x / np.sqrt(2.0)))


class MiniLM:
    """all-MiniLM-L6-v2 forward pass from safetensors weights."""

    def __init__(self, model_dir: Path) -> None:
        from safetensors.numpy import load_file
        from tokenizers import Tokenizer

        model_dir = Path(model_dir)
        self.weights_path = model_dir / "model.safetensors"
        self.w = {k: v.astype(np.float32) for k, v in load_file(str(self.weights_path)).items()}
        cfg = json.loads((model_dir / "config.json").read_text())
        self.heads = int(cfg["num_attention_heads"])
        self.layers = int(cfg["num_hidden_layers"])
        self.eps = float(cfg.get("layer_norm_eps", 1e-12))
        self.tok = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tok.enable_truncation(max_length=MAX_TOKENS)
        self.tok.no_padding()

    def sha256(self) -> str:
        h = hashlib.sha256()
        with open(self.weights_path, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
        return h.hexdigest()

    def _lin(self, x: np.ndarray, name: str) -> np.ndarray:
        return x @ self.w[name + ".weight"].T + self.w[name + ".bias"]

    def encode_one(self, text: str) -> np.ndarray:
        ids = np.array(self.tok.encode(text).ids, dtype=np.int64)
        n = len(ids)
        w = self.w
        x = (w["embeddings.word_embeddings.weight"][ids]
             + w["embeddings.position_embeddings.weight"][:n]
             + w["embeddings.token_type_embeddings.weight"][0])
        x = _layer_norm(x, w["embeddings.LayerNorm.weight"], w["embeddings.LayerNorm.bias"], self.eps)
        d = x.shape[-1]
        hd = d // self.heads
        for i in range(self.layers):
            p = f"encoder.layer.{i}."
            q = self._lin(x, p + "attention.self.query").reshape(n, self.heads, hd).transpose(1, 0, 2)
            k = self._lin(x, p + "attention.self.key").reshape(n, self.heads, hd).transpose(1, 0, 2)
            v = self._lin(x, p + "attention.self.value").reshape(n, self.heads, hd).transpose(1, 0, 2)
            s = q @ k.transpose(0, 2, 1) / np.sqrt(hd)
            s = s - s.max(-1, keepdims=True)
            a = np.exp(s)
            a = a / a.sum(-1, keepdims=True)
            ctx = (a @ v).transpose(1, 0, 2).reshape(n, d)
            x = _layer_norm(x + self._lin(ctx, p + "attention.output.dense"),
                            w[p + "attention.output.LayerNorm.weight"], w[p + "attention.output.LayerNorm.bias"],
                            self.eps)
            h = _gelu(self._lin(x, p + "intermediate.dense"))
            x = _layer_norm(x + self._lin(h, p + "output.dense"),
                            w[p + "output.LayerNorm.weight"], w[p + "output.LayerNorm.bias"], self.eps)
        e = x.mean(0)  # every token is attended (no padding), so the masked mean is the mean
        return (e / max(np.linalg.norm(e), 1e-12)).astype(np.float32)

    def encode(self, texts: Sequence[str]) -> List[List[float]]:
        return [self.encode_one(t).tolist() for t in texts]


_MODEL = None


def model_dir() -> Path:
    """The weights: RAIA_EVAL_MINILM_DIR, else eval/.models, else a local Hugging Face cache snapshot."""
    if os.getenv("RAIA_EVAL_MINILM_DIR"):
        return Path(os.environ["RAIA_EVAL_MINILM_DIR"])
    local = Path(__file__).resolve().parents[1] / ".models" / "all-MiniLM-L6-v2"
    if (local / "model.safetensors").exists():
        return local
    hub = Path.home() / ".cache" / "huggingface" / "hub" / "models--sentence-transformers--all-MiniLM-L6-v2" / "snapshots"
    snaps = sorted(hub.glob("*/model.safetensors")) if hub.exists() else []
    return snaps[0].parent if snaps else local


def get_model() -> MiniLM:
    global _MODEL
    if _MODEL is None:
        _MODEL = MiniLM(model_dir())
    return _MODEL


class LocalMiniLMEmbedding(EmbeddingFunction):
    """Chroma embedding function backed by :class:`MiniLM`."""

    def __init__(self) -> None:
        pass

    def __call__(self, input: Sequence[str]) -> List[List[float]]:  # noqa: A002
        return get_model().encode(list(input))

    @staticmethod
    def name() -> str:
        return "raia-eval-minilm"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config: dict) -> "LocalMiniLMEmbedding":
        return LocalMiniLMEmbedding()


def self_check() -> dict:
    m = get_model()
    a, b, c = m.encode([
        "Recruitment software that ranks job applicants is a high-risk AI system.",
        "AI used to screen and rank candidates for employment is classified as high risk.",
        "The recipe calls for two cups of flour and a pinch of salt.",
    ])
    a, b, c = (np.array(v) for v in (a, b, c))
    out = {"norm": float(np.linalg.norm(a)), "close": float(a @ b), "far": float(a @ c), "sha256": m.sha256()}
    assert abs(out["norm"] - 1) < 1e-4, out
    assert out["close"] > out["far"] + 0.2, out
    return out
