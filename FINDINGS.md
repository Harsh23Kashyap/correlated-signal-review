# Correlation direction changes the match

The registered primary comparison fell from **77.81% iid** to **36.56% signed-common-mode accuracy**, a **41.25 percentage-point decrease**, at 512 samples and K = n−1. These are means over 93 eligible mathematical graphs, after averaging three seeds within each graph. Five graphs improved, twelve tied and seventy-six declined. All 139 graph records remain saved; 46 have no exact asymmetric vertices and receive undefined, not perfect, asymmetric-node accuracy.

The equally strong constant-mode arm reached 80.44% under the same finite conditions. At the population-covariance level its excitation covariance commutes with the Laplacian. This control demonstrates why correlation magnitude alone is an incomplete description. It does not establish that constant correlation generally improves a real system.

More samples did not eliminate the signed-mode mismatch in this family: at 4,096 samples, primary iid accuracy was 93.46% and signed 0.75 accuracy 38.17%. This is not a universal impossibility result. It is behavior of the frozen small-graph/low-pass/Gaussian construction.

## Stronger controls and ambiguity

At 512 samples the full-K source-inspired control obtained 82.62% iid and 43.46% signed 0.75. The full-covariance control obtained 99.73% and 53.32% respectively. That control knows filter values and the iid scale; the spectral method uses frequency-response ordering. Its advantage must not be presented as an equal-information algorithm improvement. The covariance control is also misspecified when excitations are correlated.

Isolated transpositions overestimate the asymmetric vertex set on 44 of 139 graphs compared with full automorphism orbits. The source already acknowledges this limitation. Graph-only symmetry can be broken by node-tied priors or side information; no privacy guarantee follows from an orbit label alone.

Seventy-four reference graphs have repeated Laplacian eigenvalues. Eight-hundred-thirty-two observed covariance conditions also have repeated eigenvalues at the registered 1e−10 threshold. Absolute eigenvectors remove sign ambiguity but not basis rotations inside a repeated eigenspace. Raw assignments on these cases are retained and must not be described as portable unique identities.

A posthoc descriptive check on 54 primary-eligible graphs without repeated reference eigenvalues gives 75.10% iid versus 33.80% signed 0.75, a 41.31-point decrease. This is labeled sensitivity analysis and does not replace the original primary. The full first-outcome census is unchanged.

## Execution and validation

The topology cohort is every connected NetworkX3.5 atlas graph with 4–6 vertices: 6, 21 and 112, totaling 139. Five excitation arms, three fixed seeds, three sample sizes plus exact population covariance yield 8,340 conditions and 48,060 all-K matching rows. Signal moments are saved separately in 1,251 records.

Protocol commit cb2dd01 preceded frozen runner/checker/cohort d77cb5c and first complete outcome 5d99e22. No preliminary scientific outcomes were inspected and no cohort/rule was tuned afterward. Every row passed an independently arranged check: brute-force automorphisms, regenerated random streams, expanded covariance formula, eigen residuals, scalar-loop scores, all permutation optima, identity/orbit counts, privileged covariance minima and exact-rational primary aggregation. Maximum absolute residual was 7.11e−15.

The first execution emitted divide/overflow/invalid warnings from NumPy matmul but completed with finite JSON outcomes. Those warnings are preserved in executed/first-execution-status.json. They were not suppressed or repaired by rewriting outcomes. The independent stream/moment/covariance checks verified the saved numerical results; the cause of the warning flags has not been established.

Fresh-run portability follows the rules frozen before execution: compare all moments/covariances and nondegenerate score calculations; require the same unique nondegenerate assignments. Degenerate/tied assignments are retained and reported separately. A successful portability check is not a claim that every raw eigenvector or assignment is identical across platforms.

## Interpretation

This extends the paper's correlated-excitation question with a controlled finite study and a source-bound review tool. It does not reproduce the paper's 50-node ER or 348-user Facebook experiments, introduce a new matcher, validate the asymptotic theorem or identify real people. The graph cohort and all signals are mathematical/synthetic. Larger networks, different filters, real grid measurements, correlated observations across time and external user studies remain untested.

## First Linux reproduction

The first Linux run (49441252718, head 0c1283d) passed the registered portability rules. All covariance/moment checks and nondegenerate score checks agreed within 8.09e−13; all 1,638 unique nondegenerate assignments matched. Of 25,500 degenerate rows, 22,603 raw assignments changed. Another 20,922 nondegenerate rows had near-tied global objectives and were not required to select the same raw permutation. The aggregate primary difference was −39.78 percentage points, versus −41.25 in the saved macOS first outcome. This is a material platform qualification, not full raw-assignment reproduction. The first outcomes and their 17 seals remain unchanged. See PORTABILITY.json for the actual receipt.
