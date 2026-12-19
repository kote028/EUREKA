import re
from functools import lru_cache

terms = {
    "ModelArchitecture": "graph neural network|graph convolutional neural network|transformer|convolutional|recurrent neural network",
    "Algorithm": "PageRank|GraphSAGE|attention|gradient descent|reinforcement learning|contrastive learning",
    "EvaluationMetric": "accuracy|F1|AUROC|RMSE|precision|recall",
    "Dataset": "Cora|CiteSeer|ImageNet|PubMed|OGBN-Arxiv|METR-LA",
    "ResearchProblem": "prediction|detection|forecasting|recommendation|classification|recognition|optimization|explainability|link prediction|node classification",
    "ScientificConcept": "traffic|temporal|heterogeneous|dynamic|survey|review|training|time series|spatial|representation|social|anomaly|emotion|fusion|spectral|knowledge|node|self-supervised|supervised|explanations|deep learning|object|flow|human|skeleton|feature matching|session|multivariate|scalability|recommendation systems|recommender systems|pre-training|distributed|semi-supervised|knowledge graph|learning|network|graphs|graph",
}
vocab = {v.lower(): k for k, s in terms.items() for v in s.split("|")}
aliases = {
    "gnn": "graph neural network",
    "gcnn": "graph convolutional neural network",
    "rnn": "recurrent neural network",
    "recommender systems": "recommendation",
}


def extract(text):
    local = dict(aliases)
    for expansion, short in re.findall(r"([\w -]+)\s*\(([A-Z]{2,8})\)", text):
        name = next(
            (
                v
                for v in sorted(vocab, key=len, reverse=True)
                if expansion.strip().lower().endswith((v, v + "s"))
            ),
            None,
        )
        if name:
            local[short.lower()] = name
        else:
            local.pop(short.lower(), None)
    pattern = (
        r"\b("
        + "|".join(map(re.escape, sorted([*vocab, *local], key=len, reverse=True)))
        + r")s?\b"
    )
    for m in re.finditer(pattern, text, re.I):
        raw = m[1].lower()
        name = local.get(raw, raw)
        yield dict(
            name=name, kind=vocab[name], start=m.start(), end=m.end(), quote=m[0]
        )


def claims(text):
    for line in re.split(r"(?<=[.!?])\s+", text):
        for label, pattern in [
            ("Finding", "outperforms?|improves?|reduces?|worse|better"),
            ("Limitation", "limited|fails?|however|limitation"),
            ("Methodology", "we use|using|trained|evaluated"),
        ]:
            if re.search(r"\b(" + pattern + r")\b", line, re.I):
                yield label, line


@lru_cache(1)
def specter():
    import adapters
    from transformers import AutoTokenizer

    model = adapters.AutoAdapterModel.from_pretrained("state/models/specter2_base")
    active = model.load_adapter("state/models/specter2", load_as="specter2")
    model.set_active_adapters(active)
    if not model.active_adapters:
        raise RuntimeError("SPECTER2 adapter failed to activate")
    return AutoTokenizer.from_pretrained("state/models/specter2_base"), model.eval()


def embed(papers):
    import torch

    tok, model = specter()
    with torch.inference_mode():
        return torch.cat(
            [
                model(
                    **tok(
                        [
                            p.title + tok.sep_token + p.abstract
                            for p in papers[i : i + 8]
                        ],
                        padding=True,
                        truncation=True,
                        max_length=512,
                        return_tensors="pt",
                    )
                ).last_hidden_state[:, 0]
                for i in range(0, len(papers), 8)
            ]
        ).numpy()


@lru_cache(1)
def tagger(checkpoint):
    from transformers import pipeline

    return pipeline(
        "token-classification", model=checkpoint, aggregation_strategy="simple"
    )
