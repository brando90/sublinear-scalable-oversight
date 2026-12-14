/-
  SublinearOversight.TwoSided

  Lean 4 v2 theorems closing the Differential Testing (DT) -> Lean loop after
  Experiment 02 empirically falsified Assumption A5 (zero false-positive rate)
  and Assumption A4 (zero blind spots / constant sensitivity) on real frontier
  LLM judges.

  Contents:
    1. `one_strike_false_reject_blowup`: proves why Lean v1 1-strike auditing
       collapses on 100%-valid fleets whenever false-positive rate a/D > 0.
    2. Exact integer unnormalized binomial expectation `binomSumInt` + exact
       finite-sample variance `binomSumInt_var` + Chebyshev bound `binomSumInt_chebyshev`.
    3. `two_sided_threshold_false_reject_bound`, `two_sided_threshold_false_accept_bound`,
       and `two_sided_threshold_uniform_bound`: proves that a two-sided midpoint
       empirical-rate threshold auditor recovers N-independent sublinear guarantees
       whenever effective defective flag rate a1/D strictly exceeds valid flag rate a0/D.
    4. Named concrete satisfiability witnesses calibrated to realistic judge rates.
-/

import SublinearOversight.Core

namespace SublinearOversight

/--
  Why Lean v1 1-strike auditing fails when false-positive rate alpha = a / D > 0:
  If a 100%-valid output has per-query judge false-positive rate a / D (a <= D)
  and m >= 1 satisfies D <= m * a, then under a 1-strike rejection rule with
  q = t * m queries, the probability of accepting the valid output is at most 2^(-t)
  (so false-rejection rate is at least 1 - 2^(-t)).
-/
theorem one_strike_false_reject_blowup
    (D a m t : Nat)
    (haD : a ≤ D) (hm : 1 ≤ m) (hcov : D ≤ m * a) :
    (D - a) ^ (t * m) * 2 ^ t ≤ D ^ (t * m) := by
  have h := sublinear_noisy_audit_bound 1 1 D a m t (Nat.le_refl 1) haD hm (by simpa using hcov)
  simpa using h

/-- Exact unnormalized binomial expectation sum_{k=0}^q C(q,k) a^k (D-a)^(q-k) f(k). -/
def binomSumInt (a D : Int) : Nat → (Int → Int) → Int
  | 0, f => f 0
  | q + 1, f => a * binomSumInt a D q (fun k => f (k + 1)) + (D - a) * binomSumInt a D q f

theorem binomSumInt_const (a D : Int) (q : Nat) (c : Int) :
    binomSumInt a D q (fun _ => c) = c * D ^ q := by
  induction q with
  | zero => simp [binomSumInt]
  | succ k ih =>
    simp only [binomSumInt, ih]
    have hpow : D ^ (k + 1) = D ^ k * D := Int.pow_succ D k
    rw [hpow, ← Int.add_mul]
    have hsum : a + (D - a) = D := by omega
    rw [hsum]
    ac_rfl

theorem binomSumInt_add (a D : Int) (q : Nat) (f g : Int → Int) :
    binomSumInt a D q (fun k => f k + g k) =
      binomSumInt a D q f + binomSumInt a D q g := by
  induction q generalizing f g with
  | zero => simp [binomSumInt]
  | succ n ih =>
    simp only [binomSumInt]
    rw [ih (fun k => f (k + 1)) (fun k => g (k + 1)), ih f g]
    rw [Int.mul_add, Int.mul_add]
    omega

theorem binomSumInt_mul_const (a D : Int) (q : Nat) (c : Int) (f : Int → Int) :
    binomSumInt a D q (fun k => c * f k) = c * binomSumInt a D q f := by
  induction q generalizing f with
  | zero => simp [binomSumInt]
  | succ n ih =>
    simp only [binomSumInt]
    rw [ih (fun k => f (k + 1)), ih f]
    rw [Int.mul_add]
    have h1 : a * (c * binomSumInt a D n (fun k => f (k + 1))) =
        c * (a * binomSumInt a D n (fun k => f (k + 1))) := by ac_rfl
    have h2 : (D - a) * (c * binomSumInt a D n f) =
        c * ((D - a) * binomSumInt a D n f) := by ac_rfl
    rw [h1, h2]

theorem binomSumInt_congr (a D : Int) (q : Nat) {f g : Int → Int} (h : ∀ k, f k = g k) :
    binomSumInt a D q f = binomSumInt a D q g := by
  induction q generalizing f g with
  | zero => simp [binomSumInt, h 0]
  | succ n ih =>
    simp only [binomSumInt]
    rw [ih (fun k => h (k + 1)), ih h]

theorem binomSumInt_mono (a D : Int) (q : Nat) (ha : 0 ≤ a) (haD : a ≤ D)
    {f g : Int → Int} (h : ∀ k, f k ≤ g k) :
    binomSumInt a D q f ≤ binomSumInt a D q g := by
  induction q generalizing f g with
  | zero => exact h 0
  | succ n ih =>
    simp only [binomSumInt]
    have h1 := ih (fun k => h (k + 1))
    have h2 := ih h
    have hba : 0 ≤ D - a := by omega
    exact Int.add_le_add
      (Int.mul_le_mul_of_nonneg_left h1 ha)
      (Int.mul_le_mul_of_nonneg_left h2 hba)

private theorem int_sq_comb (a D u : Int) :
    a * ((u + (D - a)) * (u + (D - a))) + (D - a) * ((u - a) * (u - a)) =
      D * (u * u) + a * (D - a) * D := by
  let b := D - a
  have hD : a + b = D := by omega
  have hL1 : (u + b) * (u + b) = u * u + u * b + b * u + b * b := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add]; omega
  have hL2 : (u - a) * (u - a) = u * u - u * a - a * u + a * a := by
    rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
  change a * ((u + b) * (u + b)) + b * ((u - a) * (u - a)) = D * (u * u) + a * b * D
  rw [hL1, hL2]
  have hE1 : a * (u * u + u * b + b * u + b * b) =
      a * (u * u) + a * (u * b) + a * (b * u) + a * (b * b) := by
    rw [Int.mul_add, Int.mul_add, Int.mul_add]
  have hE2 : b * (u * u - u * a - a * u + a * a) =
      b * (u * u) - b * (u * a) - b * (a * u) + b * (a * a) := by
    rw [Int.mul_add, Int.mul_sub, Int.mul_sub]
  rw [hE1, hE2]
  have hc1 : a * (u * b) = b * (u * a) := by ac_rfl
  have hc2 : a * (b * u) = b * (a * u) := by ac_rfl
  have hR1 : D * (u * u) = a * (u * u) + b * (u * u) := by
    rw [← hD, Int.add_mul]
  have hR2 : a * b * D = b * (a * a) + a * (b * b) := by
    rw [← hD, Int.mul_add]
    have hx : a * b * a = b * (a * a) := by ac_rfl
    have hy : a * b * b = a * (b * b) := by ac_rfl
    rw [hx, hy]
  rw [hc1, hc2, hR1, hR2]
  omega

/-- Exact finite-sample variance identity for binomial sums (pointwise cross-term cancellation). -/
theorem binomSumInt_var (a D : Int) (q : Nat) :
    binomSumInt a D q (fun k => (D * k - (q : Int) * a) * (D * k - (q : Int) * a)) =
      (q : Int) * a * (D - a) * D ^ q := by
  induction q with
  | zero => simp [binomSumInt]
  | succ n ih =>
    simp only [binomSumInt]
    rw [← binomSumInt_mul_const a D n a, ← binomSumInt_mul_const a D n (D - a), ← binomSumInt_add]
    have hstep :
        binomSumInt a D n
          (fun k =>
            a * ((D * (k + 1) - ((n + 1 : Nat) : Int) * a) * (D * (k + 1) - ((n + 1 : Nat) : Int) * a)) +
            (D - a) * ((D * k - ((n + 1 : Nat) : Int) * a) * (D * k - ((n + 1 : Nat) : Int) * a))) =
        binomSumInt a D n
          (fun k => D * ((D * k - (n : Int) * a) * (D * k - (n : Int) * a)) + a * (D - a) * D) := by
      apply binomSumInt_congr
      intro k
      have hcast : ((n + 1 : Nat) : Int) = (n : Int) + 1 := by omega
      rw [hcast]
      have h1 : D * (k + 1) - ((n : Int) + 1) * a = (D * k - (n : Int) * a) + (D - a) := by
        rw [Int.mul_add, Int.add_mul, Int.mul_one, Int.one_mul]; omega
      have h2 : D * k - ((n : Int) + 1) * a = (D * k - (n : Int) * a) - a := by
        rw [Int.add_mul, Int.one_mul]; omega
      rw [h1, h2]
      exact int_sq_comb a D (D * k - (n : Int) * a)
    rw [hstep, binomSumInt_add, binomSumInt_mul_const, binomSumInt_const, ih]
    have hcast : ((n + 1 : Nat) : Int) = (n : Int) + 1 := by omega
    have hpow : D ^ (n + 1) = D ^ n * D := Int.pow_succ D n
    rw [hcast, hpow]
    have hR : ((n : Int) + 1) * a * (D - a) * (D ^ n * D) =
        D * ((n : Int) * a * (D - a) * D ^ n) + a * (D - a) * D * D ^ n := by
      rw [Int.add_mul, Int.one_mul, Int.add_mul, Int.add_mul]
      have ht1 : (n : Int) * a * (D - a) * (D ^ n * D) = D * ((n : Int) * a * (D - a) * D ^ n) := by ac_rfl
      have ht2 : a * (D - a) * (D ^ n * D) = a * (D - a) * D * D ^ n := by ac_rfl
      rw [ht1, ht2]
    exact hR.symm

private theorem int_sq_ge_of_abs_ge {gap x : Int} (hgap : 0 ≤ gap)
    (h : gap ≤ x ∨ gap ≤ -x) : gap * gap ≤ x * x := by
  cases h with
  | inl hx =>
    have hx0 : 0 ≤ x := Int.le_trans hgap hx
    exact Int.le_trans (Int.mul_le_mul_of_nonneg_left hx hgap) (Int.mul_le_mul_of_nonneg_right hx hx0)
  | inr hx =>
    have hnx0 : 0 ≤ -x := Int.le_trans hgap hx
    have hle := Int.le_trans (Int.mul_le_mul_of_nonneg_left hx hgap) (Int.mul_le_mul_of_nonneg_right hx hnx0)
    have hneg : (-x) * (-x) = x * x := Int.neg_mul_neg x x
    rw [hneg] at hle
    exact hle

private theorem int_mul_self_nonneg (x : Int) : 0 ≤ x * x := by
  by_cases h : 0 ≤ x
  · exact Int.mul_nonneg h h
  · have h2 : 0 ≤ -x := by omega
    rw [← Int.neg_mul_neg]
    exact Int.mul_nonneg h2 h2

/-- Exact integer Chebyshev inequality for binomial sums. -/
theorem binomSumInt_chebyshev
    (a D gap : Int) (q : Nat)
    (ha : 0 ≤ a) (haD : a ≤ D) (hgap : 0 ≤ gap)
    (P : Int → Prop) [DecidablePred P]
    (hP : ∀ k, P k → gap ≤ D * k - (q : Int) * a ∨ gap ≤ (q : Int) * a - D * k) :
    gap * gap * binomSumInt a D q (fun k => if P k then 1 else 0) ≤
      (q : Int) * a * (D - a) * D ^ q := by
  rw [← binomSumInt_mul_const, ← binomSumInt_var]
  apply binomSumInt_mono a D q ha haD
  intro k
  by_cases hk : P k
  · simp only [hk, ↓reduceIte, Int.mul_one]
    have hcond := hP k hk
    have hcond' : gap ≤ D * k - (q : Int) * a ∨ gap ≤ -(D * k - (q : Int) * a) := by
      cases hcond with
      | inl h1 => exact Or.inl h1
      | inr h2 => exact Or.inr (by omega)
    exact int_sq_ge_of_abs_ge hgap hcond'
  · simp only [hk, ↓reduceIte, Int.mul_zero]
    exact int_mul_self_nonneg (D * k - (q : Int) * a)

private theorem int_four_mul_le_sq (a D : Int) : 4 * a * (D - a) ≤ D * D := by
  have hnn : 0 ≤ (D - 2 * a) * (D - 2 * a) := int_mul_self_nonneg (D - 2 * a)
  have hid : (D - 2 * a) * (D - 2 * a) + 4 * a * (D - a) = D * D := by
    have h1 : (D - 2 * a) * (D - 2 * a) = D * D - D * (2 * a) - (2 * a) * D + (2 * a) * (2 * a) := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    have h2 : 4 * a * (D - a) = 4 * a * D - 4 * a * a := by
      rw [Int.mul_sub]
    have hc1 : D * (2 * a) = 2 * (a * D) := by ac_rfl
    have hc2 : (2 * a) * D = 2 * (a * D) := by ac_rfl
    have hc3 : 4 * a * D = 4 * (a * D) := by ac_rfl
    have hc4 : (2 * a) * (2 * a) = 4 * (a * a) := by
      have : (2 * a) * (2 * a) = (2 * 2) * (a * a) := by ac_rfl
      simpa using this
    have hc5 : 4 * a * a = 4 * (a * a) := by ac_rfl
    rw [h1, h2, hc1, hc2, hc3, hc4, hc5]
    omega
  omega

/-- Scaled Chebyshev inequality using doubled deviation |2*D*k - 2*q*a| >= gap. -/
private theorem binomSumInt_chebyshev_doubled
    (a D gap : Int) (q : Nat)
    (ha : 0 ≤ a) (haD : a ≤ D) (hgap : 0 ≤ gap)
    (P : Int → Prop) [DecidablePred P]
    (hP : ∀ k, P k → gap ≤ 2 * D * k - 2 * (q : Int) * a ∨ gap ≤ 2 * (q : Int) * a - 2 * D * k) :
    gap * gap * binomSumInt a D q (fun k => if P k then 1 else 0) ≤
      4 * ((q : Int) * a * (D - a) * D ^ q) := by
  rw [← binomSumInt_mul_const, ← binomSumInt_var, ← binomSumInt_mul_const]
  apply binomSumInt_mono a D q ha haD
  intro k
  have h4sq : 4 * ((D * k - (q : Int) * a) * (D * k - (q : Int) * a)) =
      (2 * D * k - 2 * (q : Int) * a) * (2 * D * k - 2 * (q : Int) * a) := by
    have h2 : 2 * D * k - 2 * (q : Int) * a = 2 * (D * k - (q : Int) * a) := by
      rw [Int.mul_sub]; ac_rfl
    rw [h2]
    have hmul : (2 * (D * k - (q : Int) * a)) * (2 * (D * k - (q : Int) * a)) =
        (2 * 2) * ((D * k - (q : Int) * a) * (D * k - (q : Int) * a)) := by ac_rfl
    simpa using hmul.symm
  rw [h4sq]
  by_cases hk : P k
  · simp only [hk, ↓reduceIte, Int.mul_one]
    have hcond := hP k hk
    have hcond' : gap ≤ 2 * D * k - 2 * (q : Int) * a ∨ gap ≤ -(2 * D * k - 2 * (q : Int) * a) := by
      cases hcond with
      | inl h1 => exact Or.inl h1
      | inr h2 => exact Or.inr (by omega)
    exact int_sq_ge_of_abs_ge hgap hcond'
  · simp only [hk, ↓reduceIte, Int.mul_zero]
    exact int_mul_self_nonneg (2 * D * k - 2 * (q : Int) * a)

/--
  Lean 4 v2 Completeness (False-Reject Bound on 100%-Valid Fleet with alpha = a0 / D > 0):
  Using the midpoint empirical-rate threshold (reject iff 2*D*k > q*(a0 + a1)),
  the false-reject probability on a valid fleet is at most 4*a0*(D - a0) / (q*(a1 - a0)^2),
  independent of output size N.
-/
theorem two_sided_threshold_false_reject_bound
    (a₀ a₁ D : Int) (q : Nat)
    (ha₀ : 0 ≤ a₀) (hgap : a₀ < a₁) (ha₁D : a₁ ≤ D) (hq : 0 < q) :
    (q : Int) * (a₁ - a₀) * (a₁ - a₀) *
      binomSumInt a₀ D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) ≤
      4 * a₀ * (D - a₀) * D ^ q := by
  have hqpos : (0 : Int) < (q : Int) := by omega
  have hgap_nn : 0 ≤ (q : Int) * (a₁ - a₀) := Int.mul_nonneg (by omega) (by omega)
  have hcheb := binomSumInt_chebyshev_doubled a₀ D ((q : Int) * (a₁ - a₀)) q ha₀ (by omega) hgap_nn
    (fun k => 2 * D * k > (q : Int) * (a₀ + a₁))
    (by
      intro k hk
      left
      have h1 : (q : Int) * (a₁ - a₀) = (q : Int) * (a₀ + a₁) - 2 * (q : Int) * a₀ := by
        have hassoc : 2 * (q : Int) * a₀ = 2 * ((q : Int) * a₀) := Int.mul_assoc 2 (q : Int) a₀
        rw [Int.mul_sub, Int.mul_add, hassoc]; omega
      omega)
  have hqmul :
      (q : Int) * ((q : Int) * (a₁ - a₀) * (a₁ - a₀) *
        binomSumInt a₀ D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0)) ≤
      (q : Int) * (4 * a₀ * (D - a₀) * D ^ q) := by
    have hL :
        (q : Int) * ((q : Int) * (a₁ - a₀) * (a₁ - a₀) *
          binomSumInt a₀ D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0)) =
        ((q : Int) * (a₁ - a₀)) * ((q : Int) * (a₁ - a₀)) *
          binomSumInt a₀ D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) := by
      ac_rfl
    have hR : (q : Int) * (4 * a₀ * (D - a₀) * D ^ q) = 4 * ((q : Int) * a₀ * (D - a₀) * D ^ q) := by
      ac_rfl
    rw [hL, hR]
    exact hcheb
  exact Int.le_of_mul_le_mul_left hqmul hqpos

/--
  Lean 4 v2 Soundness (False-Accept Bound on eps-Far Defective Fleet, Independent of N):
  Using the midpoint empirical-rate threshold (accept iff 2*D*k <= q*(a0 + a1)),
  the false-accept probability on an eps-far defective fleet with flag rate a1 / D > a0 / D
  is at most 4*a1*(D - a1) / (q*(a1 - a0)^2), independent of output size N.
-/
theorem two_sided_threshold_false_accept_bound
    (a₀ a₁ D : Int) (q : Nat)
    (ha₀ : 0 ≤ a₀) (hgap : a₀ < a₁) (ha₁D : a₁ ≤ D) (hq : 0 < q) :
    (q : Int) * (a₁ - a₀) * (a₁ - a₀) *
      binomSumInt a₁ D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) ≤
      4 * a₁ * (D - a₁) * D ^ q := by
  have hqpos : (0 : Int) < (q : Int) := by omega
  have hgap_nn : 0 ≤ (q : Int) * (a₁ - a₀) := Int.mul_nonneg (by omega) (by omega)
  have hcheb := binomSumInt_chebyshev_doubled a₁ D ((q : Int) * (a₁ - a₀)) q (by omega) ha₁D hgap_nn
    (fun k => 2 * D * k ≤ (q : Int) * (a₀ + a₁))
    (by
      intro k hk
      right
      have h1 : (q : Int) * (a₁ - a₀) = 2 * (q : Int) * a₁ - (q : Int) * (a₀ + a₁) := by
        have hassoc : 2 * (q : Int) * a₁ = 2 * ((q : Int) * a₁) := Int.mul_assoc 2 (q : Int) a₁
        rw [Int.mul_sub, Int.mul_add, hassoc]; omega
      omega)
  have hqmul :
      (q : Int) * ((q : Int) * (a₁ - a₀) * (a₁ - a₀) *
        binomSumInt a₁ D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0)) ≤
      (q : Int) * (4 * a₁ * (D - a₁) * D ^ q) := by
    have hL :
        (q : Int) * ((q : Int) * (a₁ - a₀) * (a₁ - a₀) *
          binomSumInt a₁ D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0)) =
        ((q : Int) * (a₁ - a₀)) * ((q : Int) * (a₁ - a₀)) *
          binomSumInt a₁ D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) := by
      ac_rfl
    have hR : (q : Int) * (4 * a₁ * (D - a₁) * D ^ q) = 4 * ((q : Int) * a₁ * (D - a₁) * D ^ q) := by
      ac_rfl
    rw [hL, hR]
    exact hcheb
  exact Int.le_of_mul_le_mul_left hqmul hqpos

/-- Uniform variance-free corollary: both false-reject and false-accept are <= D^2 / (q * (a1 - a0)^2). -/
theorem two_sided_threshold_uniform_bound
    (a₀ a₁ D : Int) (q : Nat)
    (ha₀ : 0 ≤ a₀) (hgap : a₀ < a₁) (ha₁D : a₁ ≤ D) (hq : 0 < q) :
    (q : Int) * (a₁ - a₀) * (a₁ - a₀) *
      binomSumInt a₀ D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) ≤
      D * D * D ^ q ∧
    (q : Int) * (a₁ - a₀) * (a₁ - a₀) *
      binomSumInt a₁ D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) ≤
      D * D * D ^ q := by
  have hDnn : 0 ≤ D ^ q := Int.pow_nonneg (by omega)
  constructor
  · exact Int.le_trans
      (two_sided_threshold_false_reject_bound a₀ a₁ D q ha₀ hgap ha₁D hq)
      (Int.mul_le_mul_of_nonneg_right (int_four_mul_le_sq a₀ D) hDnn)
  · exact Int.le_trans
      (two_sided_threshold_false_accept_bound a₀ a₁ D q ha₀ hgap ha₁D hq)
      (Int.mul_le_mul_of_nonneg_right (int_four_mul_le_sq a₁ D) hDnn)

/-- Concrete witness: alpha = 4/100 (GPT-6 Astra on TTJ28), m = 25, t = 4 (q = 100) => valid acceptance <= 1/16. -/
theorem witness_one_strike_blowup :
    (100 - 4) ^ (4 * 25) * 2 ^ 4 ≤ 100 ^ (4 * 25) :=
  one_strike_false_reject_blowup 100 4 25 4 (by omega) (by omega) (by omega)

/-- Concrete witness: TTJ28 Majority-2/3 regime (a0=1/100, a1=20/100, q=91) two-sided false-reject bound. -/
theorem witness_two_sided_false_reject :
    (91 : Int) * (20 - 1) * (20 - 1) *
      binomSumInt 1 100 91 (fun k => if 2 * 100 * k > (91 : Int) * (1 + 20) then 1 else 0) ≤
      4 * 1 * (100 - 1) * 100 ^ 91 :=
  two_sided_threshold_false_reject_bound 1 20 100 91 (by omega) (by omega) (by omega) (by omega)

/-- Concrete witness: TTJ28 Majority-2/3 regime (a0=1/100, a1=20/100, q=91) two-sided false-accept bound. -/
theorem witness_two_sided_false_accept :
    (91 : Int) * (20 - 1) * (20 - 1) *
      binomSumInt 20 100 91 (fun k => if 2 * 100 * k ≤ (91 : Int) * (1 + 20) then 1 else 0) ≤
      4 * 20 * (100 - 20) * 100 ^ 91 :=
  two_sided_threshold_false_accept_bound 1 20 100 91 (by omega) (by omega) (by omega) (by omega)

end SublinearOversight
