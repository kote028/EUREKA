"""Word-aligned scientific NER and exact-span evaluation."""

import hashlib
import json
import re
from functools import lru_cache
from itertools import combinations
from pathlib import Path

KINDS = {
    "Method": "Methodology",
    "Metric": "EvaluationMetric",
    "Task": "ResearchProblem",
    "Material": "ScientificConcept",
    "OtherScientificTerm": "ScientificConcept",
    "Generic": "ScientificConcept",
}


@lru_cache(1)
def load(path):
    from transformers import AutoModelForTokenClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForTokenClassification.from_pretrained(
        path, local_files_only=True
    ).eval()
    return tokenizer, model


def spans(labels):
    active = None
    for i, (tag, confidence) in enumerate(labels):
        prefix, _, kind = tag.partition("-")
        if active and (prefix != "I" or kind != active[2]):
            yield active
            active = None
        if prefix in ("B", "I"):
            active = (
                (active[0], i, kind, min(active[3], confidence))
                if active
                else (i, i, kind, confidence)
            )
    if active:
        yield active


def predict(sentences, path):
    import torch

    tok, model = load(path)
    for i in range(0, len(sentences), 12):
        group = sentences[i : i + 12]
        enc = tok(
            group,
            is_split_into_words=True,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512,
        )
        with torch.inference_mode():
            scores, ids = model(**enc).logits.softmax(-1).max(-1)
        for j, words in enumerate(group):
            labels = {}
            for pos, word in enumerate(enc.word_ids(j)):
                if word is not None and word not in labels:
                    labels[word] = (
                        model.config.id2label[int(ids[j, pos])],
                        float(scores[j, pos]),
                    )
            if len(labels) != len(words):
                raise ValueError(
                    "Tokenizer omitted words. Split the input before inference."
                )
            yield list(spans(labels.values()))


def annotate(texts, path):
    # Limit to title and abstract in bulk ingestion. Keep offsets in original characters.
    parts = []
    result = [[] for _ in texts]
    for i, text in enumerate(texts):
        tokens = list(re.finditer(r"\w+|[^\w\s]", text))
        for j in range(0, len(tokens), 96):
            parts.append((i, tokens[j : j + 96]))
    batches = [[t.group() for t in tokens] for _, tokens in parts]
    for (i, tokens), items in zip(parts, predict(batches, path), strict=True):
        for start, end, kind, conf in items:
            if kind == "Generic" or conf < 0.6:
                continue
            a, b = tokens[start].start(), tokens[end].end()
            quote = texts[i][a:b]
            result[i].append(
                dict(
                    name=quote.casefold(),
                    kind=KINDS[kind],
                    start=a,
                    end=b,
                    quote=quote,
                    confidence=conf,
                    tag=kind,
                )
            )
    return result


def evaluate(path, test):
    from .evaluate import prf

    docs = [json.loads(x) for x in test.read_text().splitlines()]
    gold = set()
    predicted = set()
    aliases = set()
    clusters = set()
    sentences = []
    offsets = []
    for doc, d in enumerate(docs):
        start = 0
        words = sum(d["sentences"], [])
        for sentence, ners in zip(d["sentences"], d["ner"], strict=True):
            sentences.append(sentence)
            offsets.append((doc, start))
            gold.update((doc, a, b, k) for a, b, k in ners)
            start += len(sentence)
        # Oracle mention boundaries isolate string-based coreference errors.
        mentions = sorted({(a, b) for sent in d["ner"] for a, b, _ in sent})

        def name(m):
            return " ".join(words[m[0] : m[1] + 1]).casefold()

        aliases.update(
            (doc, a, b) for a, b in combinations(mentions, 2) if name(a) == name(b)
        )
        for cluster in d["clusters"]:
            valid = sorted(set(map(tuple, cluster)) & set(mentions))
            clusters.update((doc, a, b) for a, b in combinations(valid, 2))
    for (doc, base), items in zip(offsets, predict(sentences, path), strict=True):
        predicted.update((doc, base + a, base + b, k) for a, b, k, _ in items)

    def score(y, p):
        return prf(len(y & p), len(p - y), len(y - p))

    return dict(
        documents=len(docs),
        sentences=len(sentences),
        sha256=hashlib.sha256(test.read_bytes()).hexdigest(),
        typed_spans=score(gold, predicted),
        per_class={
            k: score(
                {s for s in gold if s[3] == k}, {s for s in predicted if s[3] == k}
            )
            for k in KINDS
        },
        exact_string_coreference=score(clusters, aliases),
    )


if __name__ == "__main__":
    out = evaluate("state/models/scibert-ner-scierc", Path("state/scierc-test.json"))
    Path("results/scierc.json").write_text(json.dumps(out, indent=2))
    print(out)
