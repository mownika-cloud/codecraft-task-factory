#!/bin/bash
# Runs from /app. Writes the reward to /logs/verifier/reward.txt.
mkdir -p /logs/verifier
python /tests/run_tests.py
