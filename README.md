# Signal Atlas

A graph-signal matching review desk built after reading Liu, Scaglione and Peisert’s *Privacy Leakage in Graph Signal to Graph Matching Problems* (ICASSP 2024).

[Interactive application](https://harsh23kashyap.github.io/correlated-signal-review/) · [Findings](FINDINGS.md) · [Prospective protocol](PROTOCOL.md)

The paper asks how correlated excitations affect node matching. I tested two controlled directions at the same correlation strength: a constant common mode and a balanced signed common mode. In the registered comparison, mean accuracy on structurally asymmetric vertices fell from **77.81% iid to 36.56% signed correlation**. The constant-mode control stayed close to iid. This is a limitation study, not a new or better matching algorithm.

The complete construction has **139 mathematical graphs, 8,340 covariance conditions and 48,060 all-K matching rows**. No real identities, social-network users or grid measurements are involved. All graphs and registered conditions can be inspected in the application.

## Open the application

- Start with a saved example on the [public website](https://harsh23kashyap.github.io/correlated-signal-review/), or search the graph atlas. Change excitation direction, correlation strength, sample count, seed and K.
- Select an anonymous row to compare its saved assignment with its known synthetic origin. Inspect scores, graph-only orbits and the stronger known-filter control.
- Review repeated-eigenvalue and tied-objective warnings. Neither a matching score nor a unique optimum is an identity certificate.
- Step through the explanation, turn motion off, save a local note, or export the exact case and calculated results. No inputs or notes are uploaded. The local presentation editor can download a styled static page with disabled controls; use the hosted application for calculations.

The application replays the frozen first execution. It does not infer identities from new/private data. Each graph file is verified against its declared SHA256 before use. Full results and stronger controls remain visible rather than only favorable examples.

## Reproduce

Python 3.12 and Node 24 are used in CI. CPU only; no model, GPU or external API is needed.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python verify_release.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python check_results.py results
node check_browser_math.mjs
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python reproduce.py --out fresh-run
python3 -m http.server 8000 --directory site
```

Open `http://localhost:8000`. A fresh execution must use a nonexistent output directory. It retains its outcomes, independent validation and portability receipt.

`check_results.py` does not import the runner. It enumerates all graph automorphisms and assignment permutations, regenerates the frozen random streams, expands the covariance formula independently, checks eigen residuals and derives the primary through exact rational aggregation. `check_browser_math.mjs` reconstructs every saved score matrix and covariance-control optimum. `verify_release.py` checks scientific seals, every graph projection, all aggregate groups, the sensitivity calculation and the served-file manifest.

## Scope and controls

The topology cohort contains every connected NetworkX 3.5 atlas graph with 4–6 vertices, one labeled representative per isomorphism class. Three seeds, five excitation arms, three prefix sample sizes and exact population covariances are retained. The source-inspired low-pass filter is `(I + 0.1L)^-1`, with noise variance `0.01`. All K are saved; the primary fixes `K = n-1` and 512 samples.

Only 93 graphs have a nonempty exact asymmetric set. Others receive undefined, not perfect, asymmetric-node accuracy. Full automorphism orbits and isolated-swap detection are distinct. The source already acknowledges its swap approximation; this project does not claim to discover that limitation.

The full-K control and the known-filter covariance matcher often perform better. The latter uses filter values and the iid scale, so its advantage is not an equal-information comparison. It is also misspecified under correlation. The posthoc nondegenerate sensitivity is labeled separately and does not replace the primary.

## Numerical warnings and portability

The first run emitted NumPy matmul warning flags but completed with finite outcomes. The warnings are preserved in `executed/first-execution-status.json`. All saved moments and covariances passed independent reconstruction; maximum absolute residual was `7.11e-15`. The cause of the warning flags has not been established, and outcomes were not changed to remove them.

Repeated eigenvalues and assignment ties are retained. Absolute eigenvectors do not remove rotations within repeated eigenspaces. The portability rules were fixed before execution: all moments/covariances and nondegenerate scores must agree within the registered tolerance; unique nondegenerate assignments must agree. Degenerate and tied raw assignments are separately reported, not forced to match a preferred answer. A passing receipt does not mean every raw eigenvector or assignment is portable across libraries.

## Source and attribution

Hang Liu, Anna Scaglione and Sean Peisert, **Privacy Leakage in Graph Signal to Graph Matching Problems**, ICASSP 2024. DOI [10.1109/ICASSP48485.2024.10447364](https://doi.org/10.1109/ICASSP48485.2024.10447364). [Coauthor-hosted paper](https://www.cs.ucdavis.edu/~peisert/research/2024-ICASSP-Privacy-Leakage-Graph.pdf).

I read all five paper pages and references, both figures, and the mathematical sections. The matching equation is reimplemented here; no author code or original ER/Facebook experiment was run. The short paper does not specify a unique executable K rule, so the own convention is explicit. These finite Gaussian/correlated simulations do not certify its asymptotic theorem.

This is a small-graph synthetic diagnostic, not a real-person identification service, population-prevalence estimate or production privacy guarantee. Larger graphs, different filters, temporal correlation, real measurements and external usability remain untested.

Own code is MIT licensed. NetworkX graph-atlas attribution and its BSD license are in `NETWORKX_LICENSE.txt`. Locally hosted Big Shoulders and Public Sans retain their OFL and source notices in `site/fonts/`.

The first Linux reproduction is retained in [PORTABILITY.json](PORTABILITY.json). It changed 22,603 of 25,500 degenerate raw assignments, while all 1,638 unique nondegenerate assignments agreed. The primary difference was −39.78 pp on that run versus −41.25 pp in the saved macOS outcome. The website labels the saved platform explicitly.
