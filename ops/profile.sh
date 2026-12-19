# Source from repository root after installing the neural requirements.
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
export NER_MODEL=state/models/scibert-ner-scierc ENCODER=specter FEATURE_CACHE=state/features
export NLI_MODEL=state/models/nli-MiniLM2-L6-H768 RERANKER=state/models/ms-marco-MiniLM-L-2-v2
export EXPANDED_CORPUS=1 DATABASE_URL=sqlite:///state/expanded.db
