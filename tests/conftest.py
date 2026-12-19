import os
import tempfile

root = tempfile.TemporaryDirectory()
os.environ.update(
    EDITOR_KEY="test-editor",
    READER_KEY="test-reader",
    EUREKA_STATE=root.name,
    DATABASE_URL="sqlite:///" + root.name + "/test.db",
)
for key in [
    "MLFLOW_TRACKING_URI",
    "NEO4J_URL",
    "QDRANT_URL",
    "ENCODER",
    "RERANKER",
    "NLI_MODEL",
    "NER_MODEL",
    "ENABLE_CORA",
    "REDIS_URL",
    "EXPANDED_CORPUS",
    "FEATURE_CACHE",
]:
    os.environ.pop(key, None)
