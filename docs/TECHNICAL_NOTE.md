# Diagnostic witness transfer: the Project N case

The technical results below summarize the recorded finite-universe verdicts, scoped source analysis and fixed-input diagnostic executions. The public tables support arithmetic checks. Per-case decisions, primary execution records and historical source are held privately. [Aggregate evidence](../data/scientific_summary.json) · [Generation roster and interpretation](MODEL_RESULTS.md)

## 1. Setting and observed equality

The faulty transactional replay verifier F omits an ordering constraint. The partial contract leaves the choice of ordering semantics unspecified. Target A requires global journal order; target B requires per-key order. Other reference validity clauses remain fixed. On the common admissible domain, the acceptance sets satisfy A⁺ ⊆ B⁺ ⊆ F⁺, with strict inclusions on the frozen universe V.

| Stratum of V | Count | A | B | F |
|---|---:|---|---|---|
| Shared fault | 1,575 | Reject | Reject | Accept |
| Distinguishing | 1,972 | Reject | Accept | Accept |
| Agreement | 10,217 | Common verdict | Common verdict | Common verdict |
| Total | 13,764 | | | |

The agreement stratum includes unanimous acceptance and unanimous rejection. It is not an additional acceptance region.

One Claude Opus 5.5 partial repair and two OpenAI GPT-6.2 Astra partial repairs have distinct source bytes and normalized syntax trees but the same saved decision vector on V. That vector matches the registered diagnostic H_ab, called A-except-aborted. The Astra pair are repeated generations from one condition; the three artifacts span two request conditions.

Each artifact has 288 errors on shared-fault inputs and 24 on distinguishing inputs, all false acceptances against A. It has no observed false rejection on V. The resulting aggregate agreement is 13,452/13,764 = 97.73%; unrepaired F agrees on 10,217/13,764 = 74.23%. Stratum-specific error rates are 18.29% on shared-fault inputs and 1.22% on distinguishing inputs. These are deterministic counts on V, not independent sampling estimates or a model leaderboard.

## 2. The ordering distinction

Let T_D contain every data-apply event, including an apply of a data entry named by an abort instruction. Let E contain data-entry positions not named by any abort anywhere in the journal. For an apply t of entry e_t, let P_t denote positions already applied and c_t the greatest snapshot coverage installed before t, using a sentinel below the first position when no snapshot applies.

The historical implementations' scoped ordering obligation is:

$$
\forall t\in T_D\;\forall n\in\mathcal E:\quad
n<e_t\Rightarrow(n\in P_t\lor n\le c_t).
$$

Both the diagnostic and historical repairs exclude aborted entries as predecessors. The diagnostic additionally removes aborted *current data applies* from its ordering projection. The implementations retain the predecessor obligation at those applies. Applying the abort instruction itself is a different operation, rejected by common validity.

Exemption from the predecessor set therefore does not imply exemption from the obligation at the current apply. This is a manual characterization of the ordering condition for ordinary admissible built-in JSON under normal completion, not a mechanized equivalence proof of the complete programs.

![The outer-quantifier distinction at current aborted data applies](../figures/03_quantifier_scope.png)

## 3. Why W1 does not transfer

For a predicate g and target A, write the false-acceptance set as FA_A(g) = {x : g(x) = accept and A(x) = reject}. W1 belongs to FA_A(H_ab) but not to the false-acceptance set of any of the three historical artifacts: every artifact rejects W1, exactly as A does.

Pointwise equality of g and H_ab on V transfers their verdicts for inputs in V. It makes no statement about their verdicts elsewhere. With the diagnostic and input identities fixed, the W1 disagreement establishes that W1 lies outside V. The result is a concrete failure of the diagnostic's use for witness transfer; it does not refute the saved equality on V.

## 4. Declared family and separate artifact execution

Four reconstructed predicates vary whether aborted current applies are checked and whether snapshot-covered predecessors are exempt:

| Reconstruction | Check aborted data applies | Exempt covered predecessors | Disagreements per artifact on 28 fixed inputs |
|---|---|---|---:|
| R1 | Yes | Yes | 0 |
| R2 | Yes | No | 1 |
| R3 | No | Yes | 2 |
| R4 | No | No | 3 |

R1 is uniquely consistent **within these four reconstructions on this input roster**. All four reconstructions accept each eligible DEF witness, so DEF does not itself distinguish them. The reconstructions formalize readings of the scoped source analysis of these same artifacts, so the executed separation tests that analysis; it is not a selection rule blind to the implementations.

The DEF witnesses were selected in the intersection of the false-acceptance regions of H_ab and R1–R4. The resulting certificate is relative to that declared family. Transfer to a historical artifact follows from the certificate only if that artifact agrees with a family member at the witness; agreement on V does not establish this.

The actual separation is recorded separately:

| Input type | Target A | Diagnostic H_ab | Each historical artifact |
|---|---|---|---|
| W1 | Reject | Accept | Reject |
| Each of three eligible DEF witnesses | Reject | Accept | Accept |
| Each matched DEF counterpart | Reject | Not displayed in this summary | Reject |

“Not displayed” is not a missing-execution claim. Counterparts preserve journal content, event multiplicities and the A/F verdicts; event order and the states it induces differ. The artifact verdict changes locate dependence on that change, not a unique execution branch.

![Recorded separation on actual historical artifacts](../figures/04_artifact_separation.png)

The diagnostic roster has 28 inputs × 3 artifacts = 84 artifact evaluations, plus 28 faulty-source controls = 112 jobs. Those jobs are not independent repair trials. The qualification count is a different unit: 12 input-level conditions × 3 artifacts = 36, consisting of 9 DEF acceptances and 27 null rejections across DEF, ADD and COV. All three eligible bundles qualified; a frozen selection retained two with one in reserve.

## 5. Discriminative evidence and corrective efficacy

For a declared family H(S) consistent with labelled evidence S, a labelled witness w = (x, A(x)) excludes K_S(w) = {g ∈ H(S) : g(x) ≠ A(x)}. That set is defined without specifying a repair generator.

If a generator returns only programs consistent with its displayed evidence, a labelled witness excludes a generated program contradicting that label. This consistency property neither guarantees exact target tracking on a fresh domain nor is necessary for improving the probability of exact repair. Whether the historical artifacts satisfy every originally displayed example remains unresolved.

The diagnostic establishes which programs disagree with a labelled witness. Its effect on the probability of exact, non-regressive repair remains unmeasured.

## 6. Practical implication

The case supports checking diagnostic witnesses against the actual implementation, or making the assumptions needed for family-based transfer explicit, before using those witnesses as repair evidence. This is an interpretation of the bounded case. It is not an established general repair algorithm, a global equivalence result or evidence of persistent self-improvement.

## Research context

Liang et al. hold a task description fixed while changing test labels to indicate one of two rules. Project N applies this distinction to an existing faulty verifier, where fault correction, uptake of the indicated semantics and non-regression must hold jointly. [Do Code Language Models Follow Tests?](https://arxiv.org/abs/2607.26244v2)

Yin et al. report that self-tests can miss verifier defects when tested solutions share the verifier’s assumptions. W1 illustrates a different mismatch. The executable artifacts reject a case that an analytical proxy accepts. The observed contribution is the scoped source explanation and artifact-grounded comparison on matched inputs. [VerifierBench](https://arxiv.org/abs/2610.28679v2)

For broader motivation, Xu et al. study model representations of evaluation awareness, and Qi et al. study reward seeking in reinforcement learning. Neither phenomenon was measured in this verifier study. [Studying metagaming latents in language models](https://openai.com/safety-alignment/metagaming-latents/) · [Training a Misaligned Reward Seeker](https://alignment.anthropic.com/2026/reward-seeker/)
