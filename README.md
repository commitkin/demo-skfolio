# skfolio's portfolio test with pandas

This replay calls `tests/test_portfolio/test_portfolio.py::test_portfolio_methods` from skfolio commit [c995dcd](https://github.com/skfolio/skfolio/tree/c995dcdba31c200b3b3fee73f7f5392c3c8a4596). It uses the original Portfolio class, local S&P 500 dataset, date filter and weights fixture. The test sorts an array obtained from the composition index to compare its asset names. The scope is this single assertion in this single test.

The project files and fixtures come from that revision's source archive. Replay-specific additions are the dependency lock, this README, the `replay/` directory and a consumer-owned GitHub Actions workflow. The upstream project README is `README.rst`. The lock reconstructs a CPython 3.13 environment using dependencies available through October 21, 2026. The test runs without optional PyArrow and with pytest's multiprocessing and doctest defaults disabled for this single node.

Commitkin builds and installs pandas from each producer snapshot using Meson. The workflow retains the exact Linux candidate wheel and installs it in a separate container for the one-line skfolio control. The control requests a writable copy before sorting, as in [skfolio PR 458](https://github.com/skfolio/skfolio/pull/458). [Original comparison of published pandas versions](https://github.com/skfolio/skfolio/pull/457#issuecomment-6342580704).

## Production Commitkin result

[Open producer PR](https://github.com/commitkin/demo-pandas-index/pull/1) · [GitHub App check](https://github.com/commitkin/demo-pandas-index/pull/1/checks?check_run_id=150407542996) · [Downstream Actions job](https://github.com/commitkin/demo-skfolio/actions/runs/48905591175/job/150407559824)

Commitkin reported `regression / candidate_failed` on PR head `7af38b3`. Its Linux runner built the [base](replay/evidence/production/base.txt) and candidate with the same dependencies. The base passed. Both [candidate](replay/evidence/production/candidate.txt) and [retry](replay/evidence/production/candidate-retry.txt) raised `ValueError: sort array is read-only` at `names_2.sort()`.

A [separate container](replay/evidence/production/control.txt) installed the candidate wheel retained from the production check and ran the one-line skfolio repair. It passed with the same wheel SHA-256 and the same dependency content fingerprint. The tested merge tree matches the PR head tree. [Exact revisions, versions, fingerprints and verdict](replay/evidence/production/result.json).

## Historical isolation

| pandas input | skfolio test | Result |
| --- | --- | --- |
| [PyPI 3.0.6](https://pypi.org/project/pandas/3.0.6/) | Original | [Pass](replay/evidence/macos/pypi-3.0.6.txt) |
| [PyPI 3.1.0](https://pypi.org/project/pandas/3.1.0/) | Original | [Read-only sort failure](replay/evidence/macos/pypi-3.1.0.txt) |
| [Exact parent](https://github.com/pandas-dev/pandas/commit/1b89229d1c9fa5e81fc450d7f8b779f25d67b529) | Original | [Pass](replay/evidence/macos/parent.txt) |
| [Merged PR 65994](https://github.com/pandas-dev/pandas/commit/b108e252ae6b89cbde809956befae361c6b7d906) | Original | [Read-only sort failure](replay/evidence/macos/candidate.txt), [same failure on reinstall](replay/evidence/macos/candidate-retry.txt) |
| Same merged wheel | One-line `copy=True` fix | [Pass](replay/evidence/macos/control.txt) |

The exact parent and merged snapshots isolate PR 65994 as sufficient to trigger this test failure in the reconstructed environment. These six runs used CPython 3.13.18 on macOS arm64. Each transcript identifies the imported pandas module, its Git revision, its wheel SHA-256, and a fingerprint of the other installed packages. All six fingerprints match. The merged, retry and control wheel digests also match.

The [upstream archive digests](replay/upstream.json) pin both pandas snapshots and skfolio. Comparing the replay repos with those archives found 1,584 identical pandas package, Meson and build-input files at each revision and 504 identical skfolio source, test and configuration files. The source archives supply the package files. The demo adds archive-version metadata for Meson.

## Reproduce

Clone this consumer repository and run the following command with Python 3.12+ and Docker. Pass a new directory outside the checkout for source, wheels and six full test transcripts. On Apple Silicon Docker uses Linux x86-64 emulation.

```sh
python3 replay/reproduce.py ../skfolio-results
```

The command runs the release wheels and builds both exact pandas snapshots from source. It installs each wheel in a fresh offline container, checks the dependency fingerprints and uses the very same merged wheel for the original test, retry and fixed test.

[Verified standalone Linux x86-64 results for all six cases](replay/evidence/standalone-linux.json).
