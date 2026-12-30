"""Embed candidate passages and rerank them with a local cross-encoder."""

from pathlib import Path
import hashlib
import json
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer, AutoModelForSequenceClassification

EMBED = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REV = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
BASE = Path(".local-pdfs/hybrid")
torch.set_num_threads(5)


class Encoder:
    """Embed passages with the pinned multilingual model."""

    def __init__(self):
        """Load the local tokenizer and model in inference mode."""
        self.tok = AutoTokenizer.from_pretrained(EMBED, revision=REV, local_files_only=True)
        self.net = AutoModel.from_pretrained(EMBED, revision=REV, local_files_only=True).eval()

    @torch.inference_mode()
    def encode(self, inputs):
        """Encode passages in batches to bound memory use."""
        blocks = []
        for i in range(0, len(inputs), 24):
            batch = self.tok(
                inputs[i : i + 24],
                max_length=128,
                truncation=True,
                padding=True,
                return_tensors="pt",
            )
            x = self.net(**batch).last_hidden_state
            mask = batch.attention_mask.unsqueeze(-1)
            vec = (x * mask).sum(1) / mask.sum(1)
            blocks.append(torch.nn.functional.normalize(vec, dim=1).numpy())
        return np.vstack(blocks)


class ReRank:
    """Score a query and each passage together after retrieval."""

    def __init__(self):
        """Open the locally provisioned cross-encoder."""
        directory = ".local-models/rerank"
        self.tok = AutoTokenizer.from_pretrained(directory, local_files_only=True)
        self.net = AutoModelForSequenceClassification.from_pretrained(
            directory, local_files_only=True
        ).eval()

    @torch.inference_mode()
    def predict(self, query, passages):
        """Score each query and passage pair in the input order."""
        batch = self.tok(
            [query] * len(passages),
            passages,
            truncation=True,
            max_length=224,
            padding=True,
            return_tensors="pt",
        )
        return self.net(**batch).logits[:, 0].numpy()


def matrix(code, rows, model):
    """Reuse vectors only when both the passage content and model revision match."""
    key = hashlib.sha256((REV + json.dumps(rows, ensure_ascii=False)).encode()).hexdigest()
    path = BASE / f"{code}-{key}.npy"
    if path.exists():
        vectors = np.load(path, allow_pickle=False)
        if vectors.shape == (len(rows), 384) and np.isfinite(vectors).all():
            return vectors
    vectors = model.encode([r["text"] for r in rows])
    path.parent.mkdir(parents=True, exist_ok=True)
    import tempfile

    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        np.save(tmp, vectors, allow_pickle=False)
    Path(tmp.name).replace(path)
    return vectors
