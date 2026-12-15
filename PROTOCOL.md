# Prospective protocol: correlation and graph-signal matching

Frozen before any scientific matching, symmetry or accuracy outcomes. The paper and both figures have been read. Source: Liu, Scaglione and Peisert, Privacy Leakage in Graph Signal to Graph Matching Problems, ICASSP2024, five-page coauthor-hosted PDF hashed in sources/acquisition.json. This is an own finite extension of the paper's correlated-excitation follow-up, not its ER/Facebook reproduction or author-code execution. CPU only; no model, MPS or private identities.

## Questions and primary comparison

Does the direction of excitation correlation change the absolute-eigenvector/Hungarian matching behavior? Distinguish an equicorrelated constant mode, which commutes with a combinatorial Laplacian, from a balanced signed common mode, which need not commute. Correlation magnitude alone need not characterize the change.

Primary: signed correlation r=.75 minus iid at M=512 and K=n−1, in true-asymmetric-node accuracy. Average seeds within graph, then give each eligible graph equal weight. Eligibility is a nonempty exact graph-asymmetric set, determined from topology rather than outcomes. Retain all graphs/rows with empty sets as null accuracy, not perfect accuracy. Report every seed, n stratum, per-graph differences and win/tie/loss counts; no post-outcome graph/K/seed selection. The finite constructed family is not a random sample of social or grid networks, so no population confidence interval or prevalence estimate is claimed.

## Complete topology cohort

Use NetworkX3.5 graph_atlas_g(): every connected simple undirected graph with n=4,5,6, one stored labeled representative per isomorphism class. Expected counts6,21,112, total139. Retain every member, including repeated spectra and both symmetric and asymmetric graphs. The topology itself is connected by cohort definition. Save atlas index, adjacency and source/package version before scoring. No graph is removed for a poor result or degeneracy. This is a public mathematical graph family, not measured infrastructure or person records.

For each graph compute Laplacian L=diag(A1)−A. The source-inspired low-pass filter is H=(I+.1L)^−1. Noise variance is .01. Reference eigenvectors are from numpy.linalg.eigh(L), ascending Laplacian eigenvalues, which corresponds to descending low-pass response. No author model/data/code is imported. Code/version choices and our K conventions are explicit.

## Graph symmetry and identifiability

Compute isolated-transposition symmetry as in Section3.1: swap i,j while fixing all other vertices and check exact adjacency equality. Separately obtain full graph automorphism orbits using NetworkX GraphMatcher. Independent checker enumerates all n! permutations and verifies graph preservation, exact orbits and single-swap sets. Exact asymmetric vertices have singleton full orbits. The source already acknowledges its single-swap detector is approximate; a measured gap is not a newly discovered flaw.

Graph orbits describe structural indistinguishability under graph-respecting, isotropic assumptions. A known node-tied correlated prior or other side information can break those symmetries. Do not turn graph-orbit membership into a universal privacy guarantee. Raw exact-label accuracy on symmetric vertices is reported separately from orbit-compatible alignment; neither proves a unique identity. Do not use real person names or try to identify actual users.

## Frozen signals, arms and permutations

Seeds20261215,20261216,20261217. Each graph/seed gets a deterministic independent PCG64 seed from SHA256 of the UTF8 string `order-signal-v1|<atlas_index>|<seed>|<stream>`, first8bytes interpreted little-endian. Streams are `base`, `factor`, `noise`, `permutation`, `signs`. Base Z and noise W are4096×n standard Gaussian matrices. Common factor c has4096 independent standard Gaussian values. A balanced signed vector v starts with floor(n/2) negative entries and the rest positive, shuffled using the signs stream; it is never a constant vector. Save seed integers and permutations for audit.

Five arms: iid(r=0), constant common mode(r=.25,.75,v=1), signed common mode(r=.25,.75,balancedv). X=sqrt(1−r)Z+sqrt(r)c v^T. The covariance is Sigma=(1−r)I+r vv^T and each input variance is1. Noise and Z/c are shared across paired arms. Signals are Y=XH+.1W. Prefix sample sizes64,512,4096, no centering because the model's mean is zero and the source uses the uncentered second moment. Hidden row permutation p maps anonymous index to reference vertex; observed covariance is C[p,p]. Record the inverse map too; do not confuse the trace objective's permutation orientation.

Each graph/seed/arm also has exact population covariance H Sigma H+.01I. Population outcomes are a separate phase, not finite-sample measurements. The constant-mode population covariance commutes with L; this provides an analytic negative control. Signed-mode commutator norm is measured rather than assumed nonzero on every graph. Gaussian simulations do not meet the theorem's literal almost-sure boundedness condition, and correlated arms violate identity covariance. This protocol does not certify Theorem1.

## Matching and stronger controls

For each observed covariance use descending eigenvectors U. For every K=1..n, form score B_ij=sum(k<K)|U_ik||V_jk|. Hungarian maximization returns an anonymous→reference assignment. Retain the full-K control and all K outcomes. Primary K=n−1 is fixed; an oracle best-K score, if displayed, must be labeled as using ground truth and not a selectable deployed policy. Do not silently choose K from outcomes. This is an explicit own setting, not the paper's K20 experiment or a literal implementation of its underspecified gap-selection rule.

Retain eigenvalues/vectors, selected scores, assignment/objective, actual-label counts, exact-asymmetric counts/accuracy and graph-orbit-compatible counts. Oracle row margin is min over true-asymmetric anonymous rows of true-match score minus the best competing reference score. It uses known truth and cannot be a practical confidence score. A nonpositive row margin does not imply global assignment impossibility. Record the global best-minus-second-best assignment gap by exhaustively enumerating permutations. A unique optimum of a possibly misspecified objective is not proof of correct identity.

Stronger controls: all K including full K, exact population covariance and a privileged full-covariance matcher minimizing Frobenius residual against the reference C0=H^2+.01I over all n! assignments. That control knows filter values and the iid covariance scale, whereas the source-inspired eigenvector method uses ordering; it is not an equal-information improvement claim. In correlated arms C0 is intentionally misspecified. An exact-mapping oracle is a ceiling, not an algorithm. Do not advertise a candidate as best if a stronger control is better.

Save all8340 covariance conditions:2085 population plus6255 sample. Across all K there are48060 matching rows (sum over graphs of n =801, multiplied by60 conditions). Save all139 graph symmetry records. Sample conditions include unpermuted observed covariance and sufficient statistics ZZ,Zc,cc,WW,ZW,cW, so an independently arranged covariance formula can check generation without importing the runner. No selective saved-case replacement.

## Independent checks and numerical rules

Write checker before execution; it must not import runner functions. Check graph family counts/hashes, exact n! automorphisms/single swaps, permutation bijections and complete Cartesian cohort. Reconstruct covariance from sufficient statistics using an algebraically expanded formula. Check eigendecomposition residuals and orthogonality, scalar-loop score construction, all n! assignment objectives, optimality, second-best gap, all identity/orbit accuracies, oracle margins, privileged covariance-control minima and all summary counts. Exact integer/graph/cohort checks; matrix/score/objective tolerance1e−10. Save maximum residuals. Stop on any failed gate and preserve the first outcomes before any amendment.

Repeated eigenvalues (adjacent gap <=1e−10) are retained and tagged. Raw entrywise-absolute eigenvectors are basis dependent within repeated eigenspaces; sign removal does not remove rotations. No arbitrary reference alignment/rotation is fitted using truth. Fresh local execution requires matching cohort and sufficient statistics and numerical agreement on nondegenerate conditions within1e−8; assignments require equality only when their best/second gap exceeds1e−8. Degenerate/tied matching results remain saved and separately reported as platform dependent, not silently corrected or treated as stable identities. All saved first outcomes must still pass the independent mathematical checks. These portability rules are fixed before first outcomes, not weakened after CI.

No rerun tuning, outcome peeking during collection, early stopping for favorable differences or new seeds. Fresh execution uses a new directory. Preserve first failures and source/code/environment hashes, then seal first validated outcomes.

## Application

Build a practical saved-case review desk: select a graph, noise/sample condition, seed, correlation mechanism and K; inspect a covariance/matching view, stable node identities, structural orbit sets and actual outcomes. Show the primary finding before detailed methods, expose stronger controls and degeneracy warnings, use finite click-to-play explanations and manual motion-off mode. Export an exact source-bound review with notes. Keep all full results downloadable. This is a synthetic release-risk diagnostic, not a real-person identification service, production privacy guarantee or new graph-matching theorem.
