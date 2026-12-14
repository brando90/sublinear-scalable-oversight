import SublinearOversight.TwoSided

namespace SublinearOversight

/-- For independent flags with given clean and defective fleet rates a₀/D and
a₁/D, the strict midpoint rule has each error at most 1/20. The binomial
sums below are unnormalized, with common denominator D^q. For a fixed
positive gap the sufficient budget has no dependence on fleet size. -/
theorem midpoint_budget_95 (a₀ a₁ D : Int) (q : Nat)
    (ha₀ : 0 ≤ a₀) (hgap : a₀ < a₁) (ha₁D : a₁ ≤ D) (hq : 0 < q)
    (budget : 20 * D * D ≤ (q : Int) * (a₁ - a₀) * (a₁ - a₀)) :
    20 * binomSumInt a₀ D q
      (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) ≤ D ^ q ∧
    20 * binomSumInt a₁ D q
      (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) ≤ D ^ q := by
  have both := two_sided_threshold_uniform_bound a₀ a₁ D q ha₀ hgap ha₁D hq
  have pos : 0 < D * D := Int.mul_pos (by omega) (by omega)
  have scale (b : Int) (h : (q : Int) * (a₁ - a₀) * (a₁ - a₀) * b ≤ D * D * D ^ q) :
      20 * b ≤ D ^ q := by
    by_cases hb : 0 ≤ b
    · apply Int.le_of_mul_le_mul_left _ pos
      calc
        D * D * (20 * b) = 20 * D * D * b := by ac_rfl
        _ ≤ _ := Int.le_trans (Int.mul_le_mul_of_nonneg_right budget hb) h
    · have : 0 ≤ D ^ q := Int.pow_nonneg (by omega)
      omega
  exact ⟨scale _ both.1, scale _ both.2⟩

/-- Uniform draws with replacement and perfect detection on contact.
A miss probability at most 1/20 requires at least 19N/20 draws.
This necessary linear bound is weaker than inverting the exact tail. -/
theorem single_defect_95 (N q : Nat) (hN : 0 < N)
    (miss : 20 * (N - 1) ^ q ≤ N ^ q) : 19 * N ≤ 20 * q := by
  by_cases hq : q ≤ N
  · have h : 20 * (N - q) * N ^ q ≤ N * N ^ q := by
      calc
        _ = 20 * ((N - q) * N ^ q) := by ac_rfl
        _ ≤ 20 * ((N - 1) ^ q * N) :=
          Nat.mul_le_mul_left 20 (bernoulli_sub_one_lb N q hq)
        _ = N * (20 * (N - 1) ^ q) := by ac_rfl
        _ ≤ _ := Nat.mul_le_mul_left N miss
    have := Nat.le_of_mul_le_mul_right h (Nat.pow_pos hN)
    omega
  · omega

/-- Argon scenario, α = 1/96, s = 27/41, defect fraction = 3/10. -/
theorem witness_midpoint_95 :
    20 * binomSumInt 410 39360 530
      (fun k => if 2 * 39360 * k > 530 * (410 + 8063) then 1 else 0) ≤ 39360 ^ 530 ∧
    20 * binomSumInt 8063 39360 530
      (fun k => if 2 * 39360 * k ≤ 530 * (410 + 8063) then 1 else 0) ≤ 39360 ^ 530 :=
  midpoint_budget_95 410 8063 39360 530 (by decide) (by decide)
    (by decide) (by decide) (by decide)

set_option exponentiation.threshold 300 in
/-- A satisfiable instance at the smallest simulated fleet size. -/
theorem witness_single_95 :
    20 * (100 - 1 : Nat) ^ 300 ≤ 100 ^ 300 ∧ 19 * (100 : Nat) ≤ 20 * 300 := by
  have miss : 20 * (100 - 1 : Nat) ^ 300 ≤ 100 ^ 300 := by decide
  exact ⟨miss, single_defect_95 100 300 (by decide) miss⟩

end SublinearOversight
