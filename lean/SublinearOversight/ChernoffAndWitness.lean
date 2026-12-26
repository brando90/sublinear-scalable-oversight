import SublinearOversight.TwoSided
import SublinearOversight.JudgeAwareAudit

/-!
  SublinearOversight.ChernoffAndWitness

  Exact finite-sample exponential concentration, without-replacement
  hypergeometric dominance, witness-certified zero-false-positive recovery,
  cost-adjusted quadratic separation, and conservative-margin transfer bounds.
  All statements are proved in pure Lean 4 integer/natural arithmetic using
  only standard axioms.
-/

namespace SublinearOversight.ChernoffAndWitness

open SublinearOversight

private theorem int_pow_nonneg_of_nonneg {u : Int} (hu : 0 ≤ u) (n : Nat) : 0 ≤ u ^ n :=
  Int.pow_nonneg hu

private theorem int_pow_mono_exp {u : Int} (hu : 1 ≤ u) {m n : Nat} (h : m ≤ n) :
    u ^ m ≤ u ^ n := by
  induction h with
  | refl => exact Int.le_refl _
  | @step k _ ih =>
    rw [Int.pow_succ]
    have hnn : 0 ≤ u ^ k := int_pow_nonneg_of_nonneg (by omega) k
    have hmul : u ^ k * 1 ≤ u ^ k * u := Int.mul_le_mul_of_nonneg_left hu hnn
    rw [Int.mul_one] at hmul
    exact Int.le_trans ih hmul

private theorem binomSumInt_congr_range (a D : Int) (q : Nat) {f g : Int → Int}
    (h : ∀ k : Int, 0 ≤ k → k ≤ (q : Int) → f k = g k) :
    binomSumInt a D q f = binomSumInt a D q g := by
  induction q generalizing f g with
  | zero =>
    simp only [binomSumInt]
    exact h 0 (by omega) (by omega)
  | succ n ih =>
    simp only [binomSumInt]
    have h1 : binomSumInt a D n (fun k => f (k + 1)) = binomSumInt a D n (fun k => g (k + 1)) :=
      ih (fun k hk0 hkn => h (k + 1) (by omega) (by omega))
    have h2 : binomSumInt a D n f = binomSumInt a D n g :=
      ih (fun k hk0 hkn => h k hk0 (by omega))
    rw [h1, h2]

private theorem binomSumInt_mono_range (a D : Int) (q : Nat) (ha : 0 ≤ a) (haD : a ≤ D)
    {f g : Int → Int} (h : ∀ k : Int, 0 ≤ k → k ≤ (q : Int) → f k ≤ g k) :
    binomSumInt a D q f ≤ binomSumInt a D q g := by
  induction q generalizing f g with
  | zero =>
    simp only [binomSumInt]
    exact h 0 (by omega) (by omega)
  | succ n ih =>
    simp only [binomSumInt]
    have h1 := ih (fun k hk0 hkn => h (k + 1) (by omega) (by omega))
    have h2 := ih (fun k hk0 hkn => h k hk0 (by omega))
    have hba : 0 ≤ D - a := by omega
    exact Int.add_le_add
      (Int.mul_le_mul_of_nonneg_left h1 ha)
      (Int.mul_le_mul_of_nonneg_left h2 hba)

/-- Exact integer moment-generating identity for binomial sums. -/
theorem binomSumInt_mgf (a D u : Int) (q : Nat) :
    binomSumInt a D q (fun k => u ^ k.toNat) = (u * a + (D - a)) ^ q := by
  induction q with
  | zero => simp [binomSumInt]
  | succ n ih =>
    simp only [binomSumInt]
    have hshift :
        binomSumInt a D n (fun k => u ^ (k + 1).toNat) =
        u * binomSumInt a D n (fun k => u ^ k.toNat) := by
      rw [← binomSumInt_mul_const]
      apply binomSumInt_congr_range
      intro k hk0 _
      have hto : (k + 1).toNat = k.toNat + 1 := by omega
      rw [hto, Int.pow_succ, Int.mul_comm]
    rw [hshift, ih, Int.pow_succ]
    have h1 : a * (u * (u * a + (D - a)) ^ n) = (u * a) * (u * a + (D - a)) ^ n := by ac_rfl
    rw [h1, ← Int.add_mul, Int.mul_comm]

/-- Exact reverse moment-generating identity for lower-tail Chernoff bounds. -/
theorem binomSumInt_mgf_rev (a D u : Int) (q : Nat) :
    binomSumInt a D q (fun k => u ^ (q - k.toNat)) = (a + u * (D - a)) ^ q := by
  induction q with
  | zero => simp [binomSumInt]
  | succ n ih =>
    simp only [binomSumInt]
    have h1 :
        binomSumInt a D n (fun k => u ^ (n + 1 - (k + 1).toNat)) =
        binomSumInt a D n (fun k => u ^ (n - k.toNat)) := by
      apply binomSumInt_congr_range
      intro k hk0 _
      have hto : n + 1 - (k + 1).toNat = n - k.toNat := by omega
      rw [hto]
    have h2 :
        binomSumInt a D n (fun k => u ^ (n + 1 - k.toNat)) =
        u * binomSumInt a D n (fun k => u ^ (n - k.toNat)) := by
      rw [← binomSumInt_mul_const]
      apply binomSumInt_congr_range
      intro k hk0 hkn
      have hto : n + 1 - k.toNat = (n - k.toNat) + 1 := by omega
      rw [hto, Int.pow_succ, Int.mul_comm]
    rw [h1, h2, ih, Int.pow_succ]
    have hr : (D - a) * (u * (a + u * (D - a)) ^ n) =
        (u * (D - a)) * (a + u * (D - a)) ^ n := by ac_rfl
    rw [hr, ← Int.add_mul, Int.mul_comm]

/-- Exact integer upper-tail Chernoff bound for binomial sums (u >= 1). -/
theorem binomSumInt_chernoff_upper (a D u : Int) (q t : Nat)
    (ha : 0 ≤ a) (haD : a ≤ D) (hu : 1 ≤ u) :
    u ^ t * binomSumInt a D q (fun k => if (t : Int) ≤ k then 1 else 0) ≤
      (u * a + (D - a)) ^ q := by
  rw [← binomSumInt_mul_const, ← binomSumInt_mgf]
  apply binomSumInt_mono_range a D q ha haD
  intro k hk0 _
  by_cases htk : (t : Int) ≤ k
  · simp only [htk, ↓reduceIte, Int.mul_one]
    exact int_pow_mono_exp hu (by omega)
  · simp only [htk, ↓reduceIte, Int.mul_zero]
    exact int_pow_nonneg_of_nonneg (by omega) k.toNat

/-- Exact integer lower-tail Chernoff bound for binomial sums (u >= 1, t <= q). -/
theorem binomSumInt_chernoff_lower (a D u : Int) (q t : Nat)
    (ha : 0 ≤ a) (haD : a ≤ D) (hu : 1 ≤ u) (ht : t ≤ q) :
    u ^ (q - t) * binomSumInt a D q (fun k => if k ≤ (t : Int) then 1 else 0) ≤
      (a + u * (D - a)) ^ q := by
  rw [← binomSumInt_mul_const, ← binomSumInt_mgf_rev]
  apply binomSumInt_mono_range a D q ha haD
  intro k hk0 hkq
  by_cases hkt : k ≤ (t : Int)
  · simp only [hkt, ↓reduceIte, Int.mul_one]
    exact int_pow_mono_exp hu (by omega)
  · simp only [hkt, ↓reduceIte, Int.mul_zero]
    exact int_pow_nonneg_of_nonneg (by omega) (q - k.toNat)

/--
  Majority-of-R-Blocks Exponential Amplification:
  When each independent two-sided block fails with probability at most 1/4
  (as guaranteed by `two_sided_threshold_uniform_bound` at q0 = ceil(4/Delta^2)),
  the majority of R blocks fails with probability at most (7/8)^R.
  In exact cleared-denominator integer form (dividing by 4^R * 2^R = 8^R):
    2^R * binomSumInt 1 4 R (if R <= 2*k then 1 else 0) <= 7^R.
-/
theorem majority_block_amplification (R : Nat) :
    (2 : Int) ^ R * binomSumInt 1 4 R (fun k => if (R : Int) ≤ 2 * k then 1 else 0) ≤
      (7 : Int) ^ R := by
  have hmgf : binomSumInt 1 4 R (fun k => (4 : Int) ^ k.toNat) = (7 : Int) ^ R := by
    have h := binomSumInt_mgf 1 4 4 R
    have h7 : (4 : Int) * 1 + (4 - 1) = 7 := by decide
    rw [h7] at h
    exact h
  rw [← binomSumInt_mul_const, ← hmgf]
  apply binomSumInt_mono_range 1 4 R (by decide) (by decide)
  intro k hk0 _
  by_cases hmaj : (R : Int) ≤ 2 * k
  · simp only [hmaj, ↓reduceIte, Int.mul_one]
    have h4 : (4 : Int) ^ k.toNat = (2 : Int) ^ (2 * k.toNat) := by
      have hsq : (4 : Int) = (2 : Int) ^ 2 := by decide
      rw [hsq, ← Int.pow_mul]
    rw [h4]
    exact int_pow_mono_exp (by decide) (by omega)
  · simp only [hmaj, ↓reduceIte, Int.mul_zero]
    exact int_pow_nonneg_of_nonneg (by decide) k.toNat

/-- Numerator of the without-replacement hypergeometric miss probability. -/
def hyperMissNum (N B : Nat) : Nat → Nat
  | 0 => 1
  | q + 1 => hyperMissNum N B q * (N - B - q)

/-- Denominator of the without-replacement hypergeometric miss probability. -/
def hyperDen (N : Nat) : Nat → Nat
  | 0 => 1
  | q + 1 => hyperDen N q * (N - q)

private theorem hyper_step_le (N B i : Nat) (hBN : B ≤ N) (hi : i < N) :
    (N - B - i) * N ≤ (N - B) * (N - i) := by
  by_cases h : N - B ≤ i
  · have hz : N - B - i = 0 := by omega
    rw [hz, Nat.zero_mul]
    exact Nat.zero_le _
  · have hlt : i < N - B := by omega
    let r := N - B - i
    have hNB : N - B = r + i := by omega
    have hN : N = r + i + B := by omega
    have hNi : N - i = r + B := by omega
    rw [hNB, hNi]
    have h1 : (r + i) * (r + B) = r * (r + i + B) + B * i := by
      rw [Nat.add_mul, Nat.mul_add, Nat.mul_add, Nat.mul_add, Nat.mul_add]
      have hc1 : i * r = r * i := Nat.mul_comm i r
      have hc2 : i * B = B * i := Nat.mul_comm i B
      omega
    have hsub : r + i - i = r := by omega
    rw [hsub]
    have h2 : r * N = r * (r + i + B) := by rw [← hN]
    omega

/--
  Finite-Fleet Without-Replacement Dominance:
  Sampling q distinct items without replacement from N items with B defects
  has miss probability at most ((N - B)/N)^q (with-replacement miss probability).
-/
theorem hypergeometric_le_with_replacement (N B q : Nat) (hBN : B ≤ N) (hqN : q ≤ N) :
    hyperMissNum N B q * N ^ q ≤ (N - B) ^ q * hyperDen N q := by
  induction q with
  | zero => simp [hyperMissNum, hyperDen]
  | succ k ih =>
    have ihk := ih (by omega)
    have hstep := hyper_step_le N B k hBN (by omega)
    simp only [hyperMissNum, hyperDen, Nat.pow_succ]
    calc
      (hyperMissNum N B k * (N - B - k)) * (N ^ k * N)
          = (hyperMissNum N B k * N ^ k) * ((N - B - k) * N) := by ac_rfl
      _ ≤ ((N - B) ^ k * hyperDen N k) * ((N - B) * (N - k)) :=
            Nat.mul_le_mul ihk hstep
      _ = ((N - B) ^ k * (N - B)) * (hyperDen N k * (N - k)) := by ac_rfl

/-- Exact finite-fleet certainty: sampling more than N - B distinct items guarantees detection. -/
theorem hypergeometric_certain_detection (N B q : Nat) (hq : N - B < q) :
    hyperMissNum N B q = 0 := by
  induction q with
  | zero => omega
  | succ k ih =>
    simp only [hyperMissNum]
    by_cases hk : N - B = k
    · have hz : N - B - k = 0 := by omega
      rw [hz, Nat.mul_zero]
    · have hlt : N - B < k := by omega
      rw [ih hlt, Nat.zero_mul]

/-- Exact zero false-reject mass under mechanically enforced alpha_cert = 0. -/
theorem witness_zero_fp_exact (D : Int) (q : Nat) :
    JudgeAwareAudit.upper 0 D q 1 = 0 := by
  unfold JudgeAwareAudit.upper
  have hgen : ∀ (m : Nat) (k : Int), 1 ≤ k → binomSumInt 0 D m (fun i => if k ≤ i then 1 else 0) = 0 := by
    intro m
    induction m with
    | zero =>
      intro k hk
      simp only [binomSumInt]
      have hfalse : ¬ (k ≤ (0 : Int)) := by omega
      simp [hfalse]
    | succ n ih =>
      intro k hk
      simp only [binomSumInt, Int.zero_mul, Int.zero_add]
      rw [ih k hk, Int.mul_zero]
  exact hgen q 1 (by decide)

/--
  Constructive Witness-Certified Sublinear Recovery:
  When a mechanical/executable verifier enforces alpha_cert = 0, 1-strike
  auditing has identically zero false-reject mass for every budget q and
  every clean distribution, while achieving miss probability <= 2^(-t)
  in q = t * m queries independent of N whenever D * N <= m * (s_w * B).
-/
theorem witness_zero_fp_sublinear
    (N B D s_w m t : Nat)
    (hB : B ≤ N) (hsD : s_w ≤ D) (hm : 1 ≤ m)
    (hcov : D * N ≤ m * (s_w * B)) :
    JudgeAwareAudit.upper 0 (D : Int) (t * m) 1 = 0 ∧
    (D * N - s_w * B) ^ (t * m) * 2 ^ t ≤ (D * N) ^ (t * m) :=
  ⟨witness_zero_fp_exact (D : Int) (t * m),
   sublinear_noisy_audit_bound N B D s_w m t hB hsD hm hcov⟩

/--
  Cost-Adjusted Quadratic Separation (O(1/eps) vs Omega(1/eps^2)):
  If noisy two-sided auditing requires q_noisy >= C2 / (eps^2 * gamma^2)
  and witness-certified 1-strike auditing with cost multiplier c_w uses
  q_w <= C1 / (eps * s_w), then whenever defect density eps = B / N falls
  below (C2 * s_w) / (c_w * C1 * gamma^2), total witness cost c_w * q_w
  strictly beats scalar noisy query cost q_noisy.
-/
theorem witness_cost_crossover
    (N B c_w C1 C2 s_w gamma_sq q_w q_noisy : Nat)
    (hB : 0 < B) (hs : 0 < s_w) (hg : 0 < gamma_sq)
    (h_noisy : C2 * N * N ≤ q_noisy * B * B * gamma_sq)
    (h_wit : q_w * B * s_w ≤ C1 * N)
    (h_cross : c_w * C1 * B * gamma_sq < C2 * N * s_w) :
    c_w * q_w < q_noisy := by
  have hN : 0 < N := by
    by_cases h0 : N = 0
    · subst h0; simp at h_cross
    · omega
  have hpos : 0 < B * B * gamma_sq * s_w :=
    Nat.mul_pos (Nat.mul_pos (Nat.mul_pos hB hB) hg) hs
  have h1 : (c_w * q_w) * (B * B * gamma_sq * s_w) ≤ c_w * C1 * N * B * gamma_sq := by
    have hm := Nat.mul_le_mul_left c_w h_wit
    have hm2 := Nat.mul_le_mul_right (B * gamma_sq) hm
    calc
      (c_w * q_w) * (B * B * gamma_sq * s_w)
          = (c_w * (q_w * B * s_w)) * (B * gamma_sq) := by ac_rfl
      _ ≤ (c_w * (C1 * N)) * (B * gamma_sq) := hm2
      _ = c_w * C1 * N * B * gamma_sq := by ac_rfl
  have h2 : c_w * C1 * N * B * gamma_sq < C2 * N * N * s_w := by
    have hm := Nat.mul_lt_mul_of_pos_right h_cross hN
    calc
      c_w * C1 * N * B * gamma_sq = (c_w * C1 * B * gamma_sq) * N := by ac_rfl
      _ < (C2 * N * s_w) * N := hm
      _ = C2 * N * N * s_w := by ac_rfl
  have h3 : C2 * N * N * s_w ≤ q_noisy * (B * B * gamma_sq * s_w) := by
    have hm := Nat.mul_le_mul_right s_w h_noisy
    calc
      C2 * N * N * s_w ≤ (q_noisy * B * B * gamma_sq) * s_w := hm
      _ = q_noisy * (B * B * gamma_sq * s_w) := by ac_rfl
  have htot : (c_w * q_w) * (B * B * gamma_sq * s_w) < q_noisy * (B * B * gamma_sq * s_w) :=
    Nat.lt_of_le_of_lt h1 (Nat.lt_of_lt_of_le h2 h3)
  exact Nat.lt_of_mul_lt_mul_right htot

/--
  Conservative Margin Transfer Under Bounded Shift:
  If a calibrated two-sided midpoint threshold uses conservative clean upper bound
  a0 and defective lower bound a1 (0 <= a0 < a1 <= D), and a shifted test
  distribution satisfies a0' <= a0 and a1 <= a1', then both false-reject and
  false-accept probabilities on the shifted test distribution satisfy the exact
  calibrated uniform bound.
-/
theorem margin_transfer_sound
    (a₀' a₀ a₁ a₁' D : Int) (q : Nat)
    (ha₀' : 0 ≤ a₀') (hshift0 : a₀' ≤ a₀) (hgap : a₀ < a₁)
    (hshift1 : a₁ ≤ a₁') (ha₁'D : a₁' ≤ D) (hq : 0 < q) :
    (q : Int) * (a₁ - a₀) * (a₁ - a₀) *
      binomSumInt a₀' D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) ≤
      D * D * D ^ q ∧
    (q : Int) * (a₁ - a₀) * (a₁ - a₀) *
      binomSumInt a₁' D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) ≤
      D * D * D ^ q := by
  have hbase := two_sided_threshold_uniform_bound a₀ a₁ D q (by omega) hgap (by omega) hq
  have hcoef : 0 ≤ (q : Int) * (a₁ - a₀) * (a₁ - a₀) :=
    Int.mul_nonneg (Int.mul_nonneg (by omega) (by omega)) (by omega)
  constructor
  · have hmono0 :
        binomSumInt a₀' D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) ≤
        binomSumInt a₀ D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) := by
      apply JudgeAwareAudit.rate_mono a₀' a₀ D q ha₀' hshift0 (by omega)
      intro i
      have hstep : 2 * D * (i + 1) = 2 * D * i + 2 * D := by rw [Int.mul_add, Int.mul_one]
      split <;> split <;> omega
    exact Int.le_trans (Int.mul_le_mul_of_nonneg_left hmono0 hcoef) hbase.1
  · have hmono1 :
        binomSumInt a₁' D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) ≤
        binomSumInt a₁ D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) := by
      have hgt :
          binomSumInt a₁ D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) ≤
          binomSumInt a₁' D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) := by
        apply JudgeAwareAudit.rate_mono a₁ a₁' D q (by omega) hshift1 ha₁'D
        intro i
        have hstep : 2 * D * (i + 1) = 2 * D * i + 2 * D := by rw [Int.mul_add, Int.mul_one]
        split <;> split <;> omega
      have hsum : ∀ p : Int,
          binomSumInt p D q (fun k => if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then 1 else 0) +
          binomSumInt p D q (fun k => if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0) =
          D ^ q := by
        intro p
        rw [← binomSumInt_add]
        have hc :
            binomSumInt p D q (fun k =>
              (if 2 * D * k ≤ (q : Int) * (a₀ + a₁) then (1 : Int) else 0) +
              (if 2 * D * k > (q : Int) * (a₀ + a₁) then 1 else 0)) =
            binomSumInt p D q (fun _ => 1) := by
          apply binomSumInt_congr
          intro k
          by_cases hle : 2 * D * k ≤ (q : Int) * (a₀ + a₁)
          · have hng : ¬ (2 * D * k > (q : Int) * (a₀ + a₁)) := by omega
            simp [hle, hng]
          · have hgt' : 2 * D * k > (q : Int) * (a₀ + a₁) := by omega
            simp [hle, hgt']
        rw [hc, binomSumInt_const, Int.one_mul]
      have hs1 := hsum a₁
      have hs1' := hsum a₁'
      omega
    exact Int.le_trans (Int.mul_le_mul_of_nonneg_left hmono1 hcoef) hbase.2

/-! Concrete satisfiability witnesses for every theorem above. -/

/-- Witness: MGF identity at a=1, D=4, u=4, q=3 gives 7^3 = 343. -/
theorem witness_chernoff_mgf :
    binomSumInt 1 4 3 (fun k => (4 : Int) ^ k.toNat) = 343 := by
  rw [binomSumInt_mgf]
  decide

/-- Witness: Majority of R=23 blocks at error <= 1/4 achieves (7/8)^23 < 1/20. -/
theorem witness_majority_amp :
    (2 : Int) ^ 23 * binomSumInt 1 4 23 (fun k => if (23 : Int) ≤ 2 * k then 1 else 0) ≤
      (7 : Int) ^ 23 :=
  majority_block_amplification 23

/-- Witness: Hypergeometric dominance and certain detection on N=10, B=3, q=4 and q=8. -/
theorem witness_hypergeometric :
    hyperMissNum 10 3 4 * 10 ^ 4 ≤ (10 - 3) ^ 4 * hyperDen 10 4 ∧
    hyperMissNum 10 3 8 = 0 :=
  ⟨hypergeometric_le_with_replacement 10 3 4 (by decide) (by decide),
   hypergeometric_certain_detection 10 3 8 (by decide)⟩

/-- Witness: Certified dual-witness judge (alpha=0, s_w=95/100, eps=10%, q=33) has 0 FP and miss <= 1/8. -/
theorem witness_witness_zero_fp :
    JudgeAwareAudit.upper 0 100 (3 * 11) 1 = 0 ∧
    (100 * 1000 - 95 * 100) ^ (3 * 11) * 2 ^ 3 ≤ (100 * 1000) ^ (3 * 11) :=
  witness_zero_fp_sublinear 1000 100 100 95 11 3 (by decide) (by decide) (by decide) (by decide)

/-- Witness: At eps = 1% (B=10, N=1000), c_w=5, s_w=95, gamma_sq=25, C1=300, C2=10000, witness cost beats noisy cost. -/
theorem witness_crossover_example :
    5 * 300 < 4000000 :=
  witness_cost_crossover 1000 10 5 300 10000 95 25 300 4000000
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)

/-- Witness: Conservative margin calibration (a0=5/100, a1=25/100) transfers to shifted test (a0'=2/100, a1'=30/100). -/
theorem witness_margin_transfer :
    (100 : Int) * (25 - 5) * (25 - 5) *
      binomSumInt 2 100 100 (fun k => if 2 * 100 * k > (100 : Int) * (5 + 25) then 1 else 0) ≤
      100 * 100 * 100 ^ 100 ∧
    (100 : Int) * (25 - 5) * (25 - 5) *
      binomSumInt 30 100 100 (fun k => if 2 * 100 * k ≤ (100 : Int) * (5 + 25) then 1 else 0) ≤
      100 * 100 * 100 ^ 100 :=
  margin_transfer_sound 2 5 25 30 100 100
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)

end SublinearOversight.ChernoffAndWitness
