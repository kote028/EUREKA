#!/bin/bash
set -eu
python -m pytest --disable-warnings
python -m eureka.project
python -m eureka.evaluate
python -m eureka.citation_eval
python -m eureka.train
python -m eureka.summarize
