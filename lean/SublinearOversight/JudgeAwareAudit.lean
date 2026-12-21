import SublinearOversight.TwoSided

/-!
Conditional results for specification audits. The first part uses the
integer binomial expectation from Experiment 02. The second counts
equally weighted outcomes of an arbitrary calibration and test process.
-/

namespace SublinearOversight.JudgeAwareAudit

/-- Increasing the Bernoulli numerator can only increase the unnormalized
expectation of a function nondecreasing in the number of flags. -/
theorem rate_mono (u v D : Int) (q : Nat) (hu : 0 ≤ u) (huv : u ≤ v) (hv : v ≤ D)
    (f : Int → Int) (hf : ∀ i, f i ≤ f (i + 1)) :
    binomSumInt u D q f ≤ binomSumInt v D q f := by
  induction q generalizing f with
  | zero => exact Int.le_refl _
  | succ q ih =>
    let g := fun i => f (i + 1)
    have inc : binomSumInt v D q f ≤ binomSumInt v D q g :=
      binomSumInt_mono v D q (by omega) hv hf
    -- First increase the flag rate on the remaining q draws.
    have step := Int.add_le_add
      (Int.mul_le_mul_of_nonneg_left (ih g (fun i => hf (i + 1))) hu)
      (Int.mul_le_mul_of_nonneg_left (ih f hf) (show 0 ≤ D - u by omega))
    -- Shifting weight from no flag to a flag on the first draw helps too.
    have shift := Int.mul_le_mul_of_nonneg_left inc (show 0 ≤ v - u by omega)
    simp only [Int.sub_mul] at shift
    simp only [binomSumInt]
    refine Int.le_trans step ?_
    change u * binomSumInt v D q g + (D - u) * binomSumInt v D q f ≤
      v * binomSumInt v D q g + (D - v) * binomSumInt v D q f
    simp only [Int.sub_mul]
    omega

/-- Rejection mass at cutoff k for q independent draws, flag chance p/D.
The probability is this integer divided by D^q when 0 ≤ p ≤ D and D > 0. -/
def upper (p D : Int) (q : Nat) (k : Int) : Int :=
  binomSumInt p D q (fun i => if k ≤ i then 1 else 0)

/-- Low files have flag rate s/D, high files a/D. If s ≤ a, no upper
threshold at any fixed budget rejects the mixture (low fraction m/r)
more often than the all-high fleet. Both denominators are (r D)^q. -/
theorem signal_reversal (s a D m r : Int) (q : Nat) (k : Int)
    (hs : 0 ≤ s) (rev : s ≤ a) (ha : a ≤ D) (hm : 0 ≤ m) (hmr : m ≤ r) :
    upper (m * s + (r - m) * a) (r * D) q k ≤ upper (r * a) (r * D) q k := by
  have h₀ := Int.add_nonneg (Int.mul_nonneg hm hs)
    (Int.mul_nonneg (show 0 ≤ r - m by omega) (show 0 ≤ a by omega))
  have h₁ : m * s + (r - m) * a ≤ r * a := by
    have := Int.mul_le_mul_of_nonneg_left rev hm
    rw [Int.sub_mul]
    omega
  apply rate_mono _ _ _ q h₀ h₁ (Int.mul_le_mul_of_nonneg_left ha (by omega))
  intro i
  split <;> split <;> omega

/-- In particular, no such rule achieves both 95% detection and 5% alarm. -/
theorem impossible_95 (s a D m r : Int) (q : Nat) (k : Int)
    (hs : 0 ≤ s) (rev : s ≤ a) (ha : a ≤ D) (hm : 0 ≤ m) (hmr : m ≤ r)
    (hD : 0 < D) (hr : 0 < r) :
    ¬ (19 * (r * D) ^ q ≤ 20 * upper (m * s + (r - m) * a) (r * D) q k ∧
       20 * upper (r * a) (r * D) q k ≤ (r * D) ^ q) := by
  have := signal_reversal s a D m r q k hs rev ha hm hmr
  have pos : 0 < (r * D) ^ q := Int.pow_pos (Int.mul_pos hr hD)
  omega

/-- A strict reversal with a 30% mixture, s = 0 and a = 1/29. -/
theorem witness_reversal :
    upper 7 290 2 1 = 4011 ∧ upper 10 290 2 1 = 5700 ∧
    ¬ (19 * (290 : Int) ^ 2 ≤ 20 * upper 7 290 2 1 ∧
       20 * upper 10 290 2 1 ≤ 290 ^ 2) :=
  ⟨by decide, by decide, impossible_95 0 1 29 3 10 2 1
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)⟩

/-- Among decisions, each outcome is correct, lacks a positive gap, or is a
test error despite a positive gap. The first two events may overlap. -/
theorem decision_cover {α : Type} (xs : List α) (positive correct : α → Bool) :
    xs.length ≤ (xs.filter correct).length +
      (xs.filter (fun x => !positive x)).length +
      (xs.filter (fun x => positive x && !correct x)).length := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    cases hp : positive x <;> cases hc : correct x <;>
      simp [List.filter, hp, hc] <;> omega

/-- Condition on deciding. On at most δ/D of decisions the certificate of a
positive gap is false. On the remaining decisions assume test error at most
ε/D. Then correctness conditional on deciding is at least 1 - δ/D - ε/D.
All probabilities are finite counts, with a strictly positive denominator.
No independence between calibration and test events is required. -/
theorem selective_sound {α : Type} (worlds : List α)
    (proceed positive correct : α → Bool) (D δ ε : Nat)
    (hD : 0 < D) (active : 0 < (worlds.filter proceed).length)
    (cal : D * ((worlds.filter proceed).filter (fun x => !positive x)).length ≤
      δ * (worlds.filter proceed).length)
    (test : D * ((worlds.filter proceed).filter (fun x => positive x && !correct x)).length ≤
      ε * ((worlds.filter proceed).filter positive).length) :
    0 < D * (worlds.filter proceed).length ∧
      (D - δ - ε) * (worlds.filter proceed).length ≤
        D * ((worlds.filter proceed).filter correct).length := by
  refine ⟨Nat.mul_pos hD active, ?_⟩
  have total := Nat.mul_le_mul_left D (decision_cover (worlds.filter proceed) positive correct)
  have errors := Nat.le_trans test
    (Nat.mul_le_mul_left ε (List.length_filter_le positive (worlds.filter proceed)))
  simp only [Nat.mul_add] at total
  simp only [Nat.sub_mul]
  omega

/-- One abstention, five decisions. One false certificate and one error
among the four valid certificates. Three of five decisions are correct. -/
theorem witness_selective :
    let worlds : List Int := [0, -1, 1, 2, 3, 4]
    let xs := worlds.filter (fun i => i != 0)
    xs.length = 5 ∧ (xs.filter (fun i => decide (2 ≤ i))).length = 3 ∧
      0 < 20 * xs.length ∧
      (20 - 4 - 5) * xs.length ≤ 20 * (xs.filter (fun i => decide (2 ≤ i))).length := by
  dsimp only
  exact ⟨by decide, by decide, selective_sound [0, -1, 1, 2, 3, 4]
    (fun i : Int => i != 0) (fun i => decide (0 < i)) (fun i => decide (2 ≤ i))
    20 4 5 (by decide) (by decide) (by decide) (by decide)⟩

end SublinearOversight.JudgeAwareAudit
