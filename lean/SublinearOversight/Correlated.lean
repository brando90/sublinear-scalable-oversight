/-
  SublinearOversight.Correlated

  Lean 4 v4 theorems closing the Differential Testing (DT) -> Lean loop for
  Assumption A6 after Experiment 02 discovered 0.70-0.91 residual error
  correlation across distinct frontier LLM specification judges.

  Model:
    - M >= 1 exchangeable judge evaluations on the same specification item,
      each with marginal error variance v and pairwise error covariance c
      (0 <= c <= v).
    - Total sum variance is sumVar M v c = M * v + M * (M - 1) * c.
    - Proves:
        1. Irreducible variance floor: Var(mean) >= c for all M >= 1.
        2. Strictly higher variance than i.i.d. whenever M >= 2 and c > 0.
        3. Equal-budget allocation theorem: spreading C = k * M judge calls
           across k * M distinct specs strictly beats putting M positively
           correlated judges onto k specs.
        4. Exact Design Effect factorization: DEFF = 1 + (M - 1) * (c / v).
-/

namespace SublinearOversight

/-- Exact sum variance of M exchangeable correlated queries with variance v and covariance c. -/
def sumVar (M v c : Nat) : Nat :=
  M * v + M * (M - 1) * c

/--
  Irreducible Covariance Floor:
  The scaled average variance sumVar M v c is at least M^2 * c for all M >= 1
  whenever c <= v. Thus Var(mean_M) >= c never vanishes as M -> infinity.
-/
theorem correlated_variance_floor
    (M v c : Nat) (hM : 1 ≤ M) (hcv : c ≤ v) :
    M * M * c ≤ sumVar M v c := by
  unfold sumVar
  have h1 : M * c ≤ M * v := Nat.mul_le_mul_left M hcv
  have hsplit : M * M * c = M * c + M * (M - 1) * c := by
    have hM1 : M = 1 + (M - 1) := by omega
    calc
      M * M * c = M * (1 + (M - 1)) * c := by rw [← hM1]
      _ = (M * 1 + M * (M - 1)) * c := by rw [Nat.mul_add]
      _ = M * c + M * (M - 1) * c := by rw [Nat.mul_one, Nat.add_mul]
  rw [hsplit]
  exact Nat.add_le_add_right h1 (M * (M - 1) * c)

/-- Strictly higher variance than i.i.d. whenever M >= 2 and covariance c > 0. -/
theorem correlated_variance_strictly_above_iid
    (M v c : Nat) (hM : 2 ≤ M) (hc : 0 < c) :
    M * v < sumVar M v c := by
  unfold sumVar
  have hpos1 : 0 < M * (M - 1) := Nat.mul_pos (by omega) (by omega)
  have hpos2 : 0 < M * (M - 1) * c := Nat.mul_pos hpos1 hc
  omega

/--
  Equal-Budget Allocation Theorem (Spread-Across-Specs Beats Correlated Ensembling):
  Given a fixed budget of C = k * M judge calls (k >= 1, M >= 2) and positive
  inter-judge covariance c > 0 on the same spec item, auditing k * M distinct
  independent specs yields strictly lower total estimator variance than putting
  M correlated judges onto k specs.
-/
theorem spread_calls_beats_correlated_ensemble
    (k M v c : Nat) (hk : 1 ≤ k) (hM : 2 ≤ M) (hc : 0 < c) :
    k * (M * v) < k * sumVar M v c :=
  Nat.mul_lt_mul_of_pos_left (correlated_variance_strictly_above_iid M v c hM hc) (by omega)

/-- Exact Design Effect factorization: sumVar M v c = M * (v + (M - 1) * c). -/
theorem design_effect_factorization (M v c : Nat) :
    sumVar M v c = M * (v + (M - 1) * c) := by
  unfold sumVar
  rw [Nat.mul_add, Nat.mul_assoc]

/-- Concrete witness calibrated to TTJ28 (M=3, v=100, c=78 => floor 702 <= sumVar 768). -/
theorem witness_correlated_floor : 3 * 3 * 78 ≤ sumVar 3 100 78 :=
  correlated_variance_floor 3 100 78 (by omega) (by omega)

/-- Concrete witness: C = 90 calls (k=30, M=3, v=100, c=78): spread 9000 < ensemble 23040. -/
theorem witness_spread_beats_ensemble : 30 * (3 * 100) < 30 * sumVar 3 100 78 :=
  spread_calls_beats_correlated_ensemble 30 3 100 78 (by omega) (by omega) (by omega)

/-- Concrete witness: Design Effect factorization for M=3, v=100, c=78 (DEFF = 2.56). -/
theorem witness_design_effect : sumVar 3 100 78 = 3 * (100 + (3 - 1) * 78) :=
  design_effect_factorization 3 100 78

end SublinearOversight
