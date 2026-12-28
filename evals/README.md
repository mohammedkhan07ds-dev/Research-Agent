# Research evaluation source

Restored the missing quality evaluation modules required by the existing tests.
Source: https://github.com/assafelovic/gpt-researcher/tree/5734057442a625145bebec50e0314126e57c544d/evals/quality_eval

These upstream Apache-2.0 modules are retained without changes. They use only
standard-library imports. LLM metrics require an explicitly supplied grader; the
web application does not invoke them. Keep the root LICENSE and attribution.
Run `python -m pytest tests/test_quality_metrics.py` with GPTR_BLOCK_NETWORK=1.
