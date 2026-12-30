import SublinearOversight.InformationLowerBound

/-!
  SublinearOversight.TolerantAudit

  Machine-checked theory of tolerant specification auditing (distinguishing an
  acceptable baseline defect rate eps0 = B0/N > 0 from an unacceptable rate
  eps1 = B1/N > eps0) and one-sided certified distance bounds ("between vanilla
  property testing and tolerant testing", motivated by Waingarten, UPenn
  CIS 6770 Fall 2026).

  Contents:
    1. `tolerant_one_strike_false_reject_blowup`: for fixed baseline defect
       rate eps0 = B0/N > 0 and witness sensitivity s_w/D > 0, 1-strike witness
       acceptance decays exponentially (<= 2^(-t)) as q = t*m grows (with D*N <= m*s_w*B0).
    2. `tolerant_witness_it_lower_bound_95`: for fixed-length i.i.d. deterministic
       rules T : List Bool -> Bool with 0 < B0*s_w < D*N, every 95%/5% tolerant
       witness rule obeys q > 3*eps0*(1 - eps0*s_w/D) / (4*(eps1 - eps0)^2 * (s_w/D)).
    3. `tolerant_noisy_scalar_it_lower_bound_95`: every deterministic 95%/5%
       fixed-length i.i.d. noisy scalar tolerant rule obeys
       q > 3*p0*(1 - p0) / (4*(eps1 - eps0)^2 * (s/D - alpha)^2) for 0 < p0 < 1.
    4. `tolerant_witness_block_quarter_error` and
       `majority_23_blocks_lt_5pct`: variance-aware two-sided witness auditing
       achieves <= 1/4 block error on both H0 and H1, and 23-block majority voting
       at block error 1/4 satisfies <= 5% error (monotone domination for block
       errors <= 1/4 is analytical).
    5. `tolerant_witness_unconditional_separation_95`: under the explicit crossover
       hypothesis `h_cross` and variance budgets `hvar0`/`hvar1` (with positive
       denominators and c_w > 0 for economic interpretation), the 23-block tolerant
       witness construction strictly beats every deterministic 95%/5% fixed-length
       i.i.d. noisy scalar tolerant rule.
    6. `witness_distance_lower_cert_chernoff` and
       `witness_distance_upper_cert_chernoff`: sensitivity-free lower and FPR-free
       upper integer Chernoff tail inequalities (probability interpretation holds
       for D > 0, N > 0).
    7. Concrete verified instances (2 unconditional, 2 conditional/parameterized).

  Uses only standard Lean axioms {propext, Classical.choice, Quot.sound}.
-/

namespace SublinearOversight.TolerantAudit

open SublinearOversight
open SublinearOversight.ChernoffAndWitness
open SublinearOversight.InformationLowerBound

/--
  1-strike witness rejection collapses on acceptable fleets whenever B0 > 0:
  Even with alpha_cert = 0 and witness sensitivity s_w / D > 0, running q = t * m
  draws with D * N <= m * (s_w * B0) drives acceptance of the B0-defect fleet
  below 2^(-t) (false-reject probability >= 1 - 2^(-t)).
-/
theorem tolerant_one_strike_false_reject_blowup
    (N B0 D s_w m t : Nat)
    (hB0N : B0 ≤ N) (hsD : s_w ≤ D) (hm : 1 ≤ m) (hcov : D * N ≤ m * (s_w * B0)) :
    (D * N - s_w * B0) ^ (t * m) * 2 ^ t ≤ (D * N) ^ (t * m) :=
  sublinear_noisy_audit_bound N B0 D s_w m t hB0N hsD hm hcov

/--
  Information-theoretic lower bound for tolerant witness auditing (B0 > 0):
  Even with exact alpha_cert = 0 (flag rate p_i = (B_i * s_w) / (D * N)),
  every deterministic 95%/5% fixed-length i.i.d. rule T : List Bool -> Bool
  distinguishing B0 from B1 must satisfy
    3 * (B0 * s_w) * (D * N - B0 * s_w) < 4 * q * (B1 - B0)^2 * s_w^2,
  i.e., q > 3 * eps0 * (1 - eps0 * s_w) / (4 * (eps1 - eps0)^2 * s_w).
-/
theorem tolerant_witness_it_lower_bound_95
    (N B0 B1 s_w D : Int) (q : Nat) (T : List Bool → Bool)
    (hB0s_pos : 0 < B0 * s_w) (hB0s_lt : B0 * s_w < D * N)
    (hFP : 20 * falsePosMass (B0 * s_w) (D * N) q T ≤ (D * N) ^ q)
    (hFN : 20 * falseNegMass (B1 * s_w) (D * N) q T ≤ (D * N) ^ q) :
    3 * (B0 * s_w) * (D * N - B0 * s_w) <
      4 * (q : Int) * ((B1 - B0) * (B1 - B0)) * (s_w * s_w) := by
  have hlb := noisy_two_sided_it_lower_bound_95 (B0 * s_w) (B1 * s_w) (D * N) q T
    hB0s_pos hB0s_lt hFP hFN
  have hdiff : B1 * s_w - B0 * s_w = (B1 - B0) * s_w := (Int.sub_mul B1 B0 s_w).symm
  have hsq : (B1 * s_w - B0 * s_w) * (B1 * s_w - B0 * s_w) =
      ((B1 - B0) * (B1 - B0)) * (s_w * s_w) := by
    rw [hdiff]; ac_rfl
  rw [hsq] at hlb
  have hr : 4 * (q : Int) * (((B1 - B0) * (B1 - B0)) * (s_w * s_w)) =
      4 * (q : Int) * ((B1 - B0) * (B1 - B0)) * (s_w * s_w) := by ac_rfl
  rw [← hr]
  exact hlb

/--
  Information-theoretic lower bound for tolerant noisy scalar auditing:
  For a noisy judge with clean FPR alpha = a0 / D and sensitivity s / D,
  the flag rate at defect count B_i is p_i = (N * a0 + B_i * (s - a0)) / (D * N).
  Every deterministic 95%/5% fixed-length i.i.d. rule T must satisfy
    3 * p0 * (D * N - p0) < 4 * q * (B1 - B0)^2 * (s - a0)^2.
-/
theorem tolerant_noisy_scalar_it_lower_bound_95
    (N B0 B1 a0 s D : Int) (q : Nat) (T : List Bool → Bool)
    (hp0_pos : 0 < N * a0 + B0 * (s - a0))
    (hp0_lt : N * a0 + B0 * (s - a0) < D * N)
    (hFP : 20 * falsePosMass (N * a0 + B0 * (s - a0)) (D * N) q T ≤ (D * N) ^ q)
    (hFN : 20 * falseNegMass (N * a0 + B1 * (s - a0)) (D * N) q T ≤ (D * N) ^ q) :
    3 * (N * a0 + B0 * (s - a0)) * (D * N - (N * a0 + B0 * (s - a0))) <
      4 * (q : Int) * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) := by
  have hlb := noisy_two_sided_it_lower_bound_95
    (N * a0 + B0 * (s - a0)) (N * a0 + B1 * (s - a0)) (D * N) q T
    hp0_pos hp0_lt hFP hFN
  have hdiff : (N * a0 + B1 * (s - a0)) - (N * a0 + B0 * (s - a0)) = (B1 - B0) * (s - a0) := by
    rw [Int.sub_mul]; omega
  have hsq : ((N * a0 + B1 * (s - a0)) - (N * a0 + B0 * (s - a0))) *
      ((N * a0 + B1 * (s - a0)) - (N * a0 + B0 * (s - a0))) =
      ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) := by
    rw [hdiff]; ac_rfl
  rw [hsq] at hlb
  have hr : 4 * (q : Int) * (((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0))) =
      4 * (q : Int) * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) := by ac_rfl
  rw [← hr]
  exact hlb

/--
  Variance-aware single-block 1/4-error guarantee for tolerant witness auditing:
  Using the midpoint threshold 2*(D*N)*k > q0*(B0*s_w + B1*s_w), a single block of
  q0 i.i.d. witness queries achieves BOTH false-reject <= 1/4 under B0 and
  false-accept <= 1/4 under B1 whenever q0 clears the exact variance-aware budget
  16 * B_i * s_w * (D * N - B_i * s_w) <= q0 * (B1 - B0)^2 * s_w^2 (scaling as
  O(eps1 / ((eps1 - eps0)^2 * s_w)), NOT worst-case O(1 / ((eps1 - eps0)^2 * s_w^2))).
-/
theorem tolerant_witness_block_quarter_error
    (N B0 B1 s_w D : Int) (q0 : Nat)
    (hB0_nonneg : 0 ≤ B0) (hB01 : B0 < B1) (hB1N : B1 ≤ N)
    (hs_pos : 0 < s_w) (hsD : s_w ≤ D) (hq0 : 0 < q0)
    (hvar0 : 16 * (B0 * s_w) * (D * N - B0 * s_w) ≤
      (q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w))
    (hvar1 : 16 * (B1 * s_w) * (D * N - B1 * s_w) ≤
      (q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w)) :
    4 * binomSumInt (B0 * s_w) (D * N) q0
      (fun k => if 2 * (D * N) * k > (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0) ≤
      (D * N) ^ q0 ∧
    4 * binomSumInt (B1 * s_w) (D * N) q0
      (fun k => if 2 * (D * N) * k ≤ (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0) ≤
      (D * N) ^ q0 := by
  have ha0 : 0 ≤ B0 * s_w := Int.mul_nonneg hB0_nonneg (by omega)
  have hgap : B0 * s_w < B1 * s_w := Int.mul_lt_mul_of_pos_right hB01 hs_pos
  have ha1D : B1 * s_w ≤ D * N := by
    have h1 : B1 * s_w ≤ N * s_w := Int.mul_le_mul_of_nonneg_right hB1N (by omega)
    have h2 : N * s_w ≤ N * D := Int.mul_le_mul_of_nonneg_left hsD (by omega)
    have hc : N * D = D * N := Int.mul_comm N D
    omega
  have hDN_nn : 0 ≤ (D * N) ^ q0 := Int.pow_nonneg (by omega)
  have hdiff : B1 * s_w - B0 * s_w = (B1 - B0) * s_w := (Int.sub_mul B1 B0 s_w).symm
  have hdenom_pos : 0 < (q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w) :=
    Int.mul_pos (Int.mul_pos (by omega) (Int.mul_pos (by omega) hs_pos)) (Int.mul_pos (by omega) hs_pos)
  constructor
  · have hfr := two_sided_threshold_false_reject_bound (B0 * s_w) (B1 * s_w) (D * N) q0 ha0 hgap ha1D hq0
    rw [hdiff] at hfr
    have h4 := Int.mul_le_mul_of_nonneg_left hfr (by decide : (0 : Int) ≤ 4)
    have h16 : 4 * (4 * (B0 * s_w) * (D * N - B0 * s_w) * (D * N) ^ q0) =
        (16 * (B0 * s_w) * (D * N - B0 * s_w)) * (D * N) ^ q0 := by
      have : (4 : Int) * 4 = 16 := by decide
      calc
        4 * (4 * (B0 * s_w) * (D * N - B0 * s_w) * (D * N) ^ q0)
            = (4 * 4) * (B0 * s_w) * (D * N - B0 * s_w) * (D * N) ^ q0 := by ac_rfl
        _ = 16 * (B0 * s_w) * (D * N - B0 * s_w) * (D * N) ^ q0 := by rw [this]
    have hL : 4 * ((q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w) *
        binomSumInt (B0 * s_w) (D * N) q0
          (fun k => if 2 * (D * N) * k > (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0)) =
        ((q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w)) *
          (4 * binomSumInt (B0 * s_w) (D * N) q0
            (fun k => if 2 * (D * N) * k > (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0)) := by
      ac_rfl
    rw [hL, h16] at h4
    have hR := Int.mul_le_mul_of_nonneg_right hvar0 hDN_nn
    exact Int.le_of_mul_le_mul_left (Int.le_trans h4 hR) hdenom_pos
  · have hfa := two_sided_threshold_false_accept_bound (B0 * s_w) (B1 * s_w) (D * N) q0 ha0 hgap ha1D hq0
    rw [hdiff] at hfa
    have h4 := Int.mul_le_mul_of_nonneg_left hfa (by decide : (0 : Int) ≤ 4)
    have h16 : 4 * (4 * (B1 * s_w) * (D * N - B1 * s_w) * (D * N) ^ q0) =
        (16 * (B1 * s_w) * (D * N - B1 * s_w)) * (D * N) ^ q0 := by
      have : (4 : Int) * 4 = 16 := by decide
      calc
        4 * (4 * (B1 * s_w) * (D * N - B1 * s_w) * (D * N) ^ q0)
            = (4 * 4) * (B1 * s_w) * (D * N - B1 * s_w) * (D * N) ^ q0 := by ac_rfl
        _ = 16 * (B1 * s_w) * (D * N - B1 * s_w) * (D * N) ^ q0 := by rw [this]
    have hL : 4 * ((q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w) *
        binomSumInt (B1 * s_w) (D * N) q0
          (fun k => if 2 * (D * N) * k ≤ (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0)) =
        ((q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w)) *
          (4 * binomSumInt (B1 * s_w) (D * N) q0
            (fun k => if 2 * (D * N) * k ≤ (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0)) := by
      ac_rfl
    rw [hL, h16] at h4
    have hR := Int.mul_le_mul_of_nonneg_right hvar1 hDN_nn
    exact Int.le_of_mul_le_mul_left (Int.le_trans h4 hR) hdenom_pos

/-- Majority of R = 23 independent blocks at error rate 1/4 clears the <= 5% gate: (7/8)^23 <= 1/20 (exact ~0.4647% binomial tail; stochastic domination for block error <= 1/4 is analytical). -/
theorem majority_23_blocks_lt_5pct :
    20 * binomSumInt 1 4 23 (fun k => if (23 : Int) ≤ 2 * k then 1 else 0) ≤ 4 ^ 23 := by
  have hamp := majority_block_amplification 23
  have hnum : (20 : Int) * 7 ^ 23 ≤ 2 ^ 23 * 4 ^ 23 := by decide
  have hmul := Int.mul_le_mul_of_nonneg_left hamp (by decide : (0 : Int) ≤ 20)
  have hre : 20 * (2 ^ 23 * binomSumInt 1 4 23 (fun k => if ((23 : Nat) : Int) ≤ 2 * k then 1 else 0)) =
      2 ^ 23 * (20 * binomSumInt 1 4 23 (fun k => if ((23 : Nat) : Int) ≤ 2 * k then 1 else 0)) := by
    ac_rfl
  rw [hre] at hmul
  exact Int.le_of_mul_le_mul_left (Int.le_trans hmul hnum) (by decide : (0 : Int) < 2 ^ 23)

/--
  Conditional Unconditional-Comparator Tolerant Separation at 95%/5%:
  Under positive denominators (D > 0, N > 0), unit witness cost c_w > 0, variance
  budgets `hvar0`/`hvar1`, and the explicit crossover premise `h_cross`
  (92 * c_w * q0 * (B1 - B0)^2 * (s - a0)^2 <= 3 * p0 * (D*N - p0)), the 23-block
  variance-aware tolerant witness construction certifies <= 1/4 per-block error on
  both H0 and H1, <= 5% majority-block tail at block error 1/4 (monotone domination
  for <= 1/4 is analytical), and strictly lower cost c_w * (23 * q0) < q_noisy
  against every deterministic 95%/5% fixed-length i.i.d. noisy scalar tolerant rule T.
-/
theorem tolerant_witness_unconditional_separation_95
    (N B0 B1 a0 s s_w D c_w : Int) (q0 q_noisy : Nat) (T : List Bool → Bool)
    (hB0_nonneg : 0 ≤ B0) (hB01 : B0 < B1) (hB1N : B1 ≤ N)
    (hgap : a0 ≠ s) (hsw_pos : 0 < s_w) (hswD : s_w ≤ D) (hq0 : 0 < q0)
    (hp0_pos : 0 < N * a0 + B0 * (s - a0))
    (hp0_lt : N * a0 + B0 * (s - a0) < D * N)
    (hvar0 : 16 * (B0 * s_w) * (D * N - B0 * s_w) ≤
      (q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w))
    (hvar1 : 16 * (B1 * s_w) * (D * N - B1 * s_w) ≤
      (q0 : Int) * ((B1 - B0) * s_w) * ((B1 - B0) * s_w))
    (hFP : 20 * falsePosMass (N * a0 + B0 * (s - a0)) (D * N) q_noisy T ≤ (D * N) ^ q_noisy)
    (hFN : 20 * falseNegMass (N * a0 + B1 * (s - a0)) (D * N) q_noisy T ≤ (D * N) ^ q_noisy)
    (h_cross : 92 * c_w * (q0 : Int) * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) ≤
      3 * (N * a0 + B0 * (s - a0)) * (D * N - (N * a0 + B0 * (s - a0)))) :
    4 * binomSumInt (B0 * s_w) (D * N) q0
      (fun k => if 2 * (D * N) * k > (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0) ≤
      (D * N) ^ q0 ∧
    4 * binomSumInt (B1 * s_w) (D * N) q0
      (fun k => if 2 * (D * N) * k ≤ (q0 : Int) * (B0 * s_w + B1 * s_w) then 1 else 0) ≤
      (D * N) ^ q0 ∧
    20 * binomSumInt 1 4 23 (fun k => if (23 : Int) ≤ 2 * k then 1 else 0) ≤ 4 ^ 23 ∧
    c_w * ((23 * q0 : Nat) : Int) < (q_noisy : Int) := by
  have hblk := tolerant_witness_block_quarter_error N B0 B1 s_w D q0
    hB0_nonneg hB01 hB1N hsw_pos hswD hq0 hvar0 hvar1
  have hmaj := majority_23_blocks_lt_5pct
  have hlb := tolerant_noisy_scalar_it_lower_bound_95 N B0 B1 a0 s D q_noisy T
    hp0_pos hp0_lt hFP hFN
  have hdiff_sq_pos : 0 < (s - a0) * (s - a0) := by
    by_cases hlt : a0 < s
    · exact Int.mul_pos (by omega) (by omega)
    · have hneg : 0 < -(s - a0) := by omega
      have hmul := Int.mul_pos hneg hneg
      rw [Int.neg_mul_neg] at hmul
      exact hmul
  have hfac_pos : 0 < 4 * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) :=
    Int.mul_pos (Int.mul_pos (by decide) (Int.mul_pos (by omega) (by omega))) hdiff_sq_pos
  have hL : c_w * ((23 * q0 : Nat) : Int) * (4 * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0))) =
      92 * c_w * (q0 : Int) * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) := by
    have h23 : ((23 * q0 : Nat) : Int) = 23 * (q0 : Int) := by omega
    have h92 : (23 : Int) * 4 = 92 := by decide
    rw [h23]
    calc
      c_w * (23 * (q0 : Int)) * (4 * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)))
          = (23 * 4) * c_w * (q0 : Int) * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) := by ac_rfl
      _ = 92 * c_w * (q0 : Int) * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) := by rw [h92]
  have hR : 4 * (q_noisy : Int) * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)) =
      (q_noisy : Int) * (4 * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0))) := by ac_rfl
  have htot : c_w * ((23 * q0 : Nat) : Int) * (4 * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0))) <
      (q_noisy : Int) * (4 * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0))) := by
    rw [hL, ← hR]
    exact Int.lt_of_le_of_lt h_cross hlb
  have hsep : c_w * ((23 * q0 : Nat) : Int) < (q_noisy : Int) := by
    by_cases hlt : c_w * ((23 * q0 : Nat) : Int) < (q_noisy : Int)
    · exact hlt
    · have hge : (q_noisy : Int) ≤ c_w * ((23 * q0 : Nat) : Int) := by omega
      have hmul := Int.mul_le_mul_of_nonneg_right hge (by omega : 0 ≤ 4 * ((B1 - B0) * (B1 - B0)) * ((s - a0) * (s - a0)))
      omega
  exact ⟨hblk.1, hblk.2, hmaj, hsep⟩

private theorem int_pow_mono_base {x y : Int} (hx : 0 ≤ x) (hxy : x ≤ y) (q : Nat) :
    x ^ q ≤ y ^ q := by
  induction q with
  | zero => simp
  | succ n ih =>
    rw [Int.pow_succ, Int.pow_succ]
    have hxpow : 0 ≤ x ^ n := Int.pow_nonneg hx
    have hy : 0 ≤ y := Int.le_trans hx hxy
    exact Int.le_trans (Int.mul_le_mul_of_nonneg_right ih hx) (Int.mul_le_mul_of_nonneg_left hxy (Int.le_trans hxpow ih))

/--
  Sensitivity-free Certified Distance Lower Bound ("between vanilla and tolerant testing"):
  Because a sound witness verifier has alpha_cert = 0, its flag rate B*s_w/(D*N) never
  exceeds the true defect fraction B/N (for any unknown s_w <= D). Thus observing >= t
  verified witnesses in q draws certifies an upper bound on the tail probability under
  any hypothesized defect count B that is completely independent of s_w:
    u^t * Pr[K >= t] <= ((u*B + (N - B)) / N)^q   for every u >= 1.
-/
theorem witness_distance_lower_cert_chernoff
    (N B s_w D u : Int) (q t : Nat)
    (hB_nonneg : 0 ≤ B) (hBN : B ≤ N)
    (hs_nonneg : 0 ≤ s_w) (hsD : s_w ≤ D) (hu : 1 ≤ u) :
    u ^ t * binomSumInt (B * s_w) (D * N) q (fun k => if (t : Int) ≤ k then 1 else 0) ≤
      (D * (u * B + (N - B))) ^ q := by
  have ha : 0 ≤ B * s_w := Int.mul_nonneg hB_nonneg hs_nonneg
  have haD : B * s_w ≤ D * N := by
    have h1 : B * s_w ≤ N * s_w := Int.mul_le_mul_of_nonneg_right hBN hs_nonneg
    have h2 : N * s_w ≤ N * D := Int.mul_le_mul_of_nonneg_left hsD (by omega)
    have hc : N * D = D * N := Int.mul_comm N D
    omega
  have hch := binomSumInt_chernoff_upper (B * s_w) (D * N) u q t ha haD hu
  have hbase_nn : 0 ≤ u * (B * s_w) + (D * N - B * s_w) :=
    Int.add_nonneg (Int.mul_nonneg (by omega) ha) (by omega)
  have hbase_le : u * (B * s_w) + (D * N - B * s_w) ≤ D * (u * B + (N - B)) := by
    have h1 : u * (B * s_w) + (D * N - B * s_w) = D * N + (u - 1) * (B * s_w) := by
      rw [Int.sub_mul, Int.one_mul]; omega
    have h2 : D * (u * B + (N - B)) = D * N + (u - 1) * (B * D) := by
      rw [Int.mul_add, Int.mul_sub, Int.sub_mul, Int.one_mul]
      have hc1 : D * (u * B) = u * (B * D) := by ac_rfl
      have hc2 : D * B = B * D := Int.mul_comm D B
      omega
    have hmono : (u - 1) * (B * s_w) ≤ (u - 1) * (B * D) :=
      Int.mul_le_mul_of_nonneg_left (Int.mul_le_mul_of_nonneg_left hsD hB_nonneg) (by omega)
    rw [h1, h2]
    omega
  exact Int.le_trans hch (int_pow_mono_base hbase_nn hbase_le q)

/--
  FPR-free Certified Distance Upper Bound ("between vanilla and tolerant testing"):
  Given any conservative sensitivity lower bound s_lo <= s_w <= D (with alpha_cert = 0),
  observing <= t verified witnesses in q draws certifies an upper bound on the miss
  probability under any hypothesized defect count B that depends only on s_lo (no alpha):
    u^(q - t) * Pr[K <= t] <= ((B*s_lo + u*(D*N - B*s_lo)) / (D*N))^q   for every u >= 1.
-/
theorem witness_distance_upper_cert_chernoff
    (N B s_lo s_w D u : Int) (q t : Nat)
    (hB_nonneg : 0 ≤ B) (hBN : B ≤ N)
    (hs_lo : 0 ≤ s_lo) (hs_le : s_lo ≤ s_w) (hsD : s_w ≤ D) (hu : 1 ≤ u) (htq : t ≤ q) :
    u ^ (q - t) * binomSumInt (B * s_w) (D * N) q (fun k => if k ≤ (t : Int) then 1 else 0) ≤
      (B * s_lo + u * (D * N - B * s_lo)) ^ q := by
  have ha : 0 ≤ B * s_w := Int.mul_nonneg hB_nonneg (by omega)
  have haD : B * s_w ≤ D * N := by
    have h1 : B * s_w ≤ N * s_w := Int.mul_le_mul_of_nonneg_right hBN (by omega)
    have h2 : N * s_w ≤ N * D := Int.mul_le_mul_of_nonneg_left hsD (by omega)
    have hc : N * D = D * N := Int.mul_comm N D
    omega
  have hch := binomSumInt_chernoff_lower (B * s_w) (D * N) u q t ha haD hu htq
  have hbase_nn : 0 ≤ B * s_w + u * (D * N - B * s_w) :=
    Int.add_nonneg ha (Int.mul_nonneg (by omega) (by omega))
  have hbase_le : B * s_w + u * (D * N - B * s_w) ≤ B * s_lo + u * (D * N - B * s_lo) := by
    have h1 : B * s_w + u * (D * N - B * s_w) = u * (D * N) - (u - 1) * (B * s_w) := by
      rw [Int.mul_sub, Int.sub_mul, Int.one_mul]; omega
    have h2 : B * s_lo + u * (D * N - B * s_lo) = u * (D * N) - (u - 1) * (B * s_lo) := by
      rw [Int.mul_sub, Int.sub_mul, Int.one_mul]; omega
    have hmono : (u - 1) * (B * s_lo) ≤ (u - 1) * (B * s_w) :=
      Int.mul_le_mul_of_nonneg_left (Int.mul_le_mul_of_nonneg_left hs_le hB_nonneg) (by omega)
    rw [h1, h2]
    omega
  exact Int.le_trans hch (int_pow_mono_base hbase_nn hbase_le q)

/-! Concrete verified instances. -/

/-- Witness: At eps0 = 0.2% (B0=2, N=1000), s_w = 95%, m = 527, t = 4 (q = 2108), 1-strike acceptance <= 1/16. -/
theorem witness_tolerant_1strike_collapse :
    (100 * 1000 - 95 * 2) ^ (4 * 527) * 2 ^ 4 ≤ (100 * 1000) ^ (4 * 527) :=
  tolerant_one_strike_false_reject_blowup 1000 2 100 95 527 4
    (by decide) (by decide) (by decide) (by decide)

/-- Witness: Tolerant separation at eps0 = 0.01%, eps1 = 0.05% (N=10000, B0=1, B1=5),
    noisy scalar alpha = 46% (P7 Opus), s = 100%, witness s_w = 95%, c_w = 2, q0 = 52607. -/
theorem witness_tolerant_separation_95 (q_noisy : Nat) (T : List Bool → Bool)
    (hFP : 20 * falsePosMass (10000 * 46 + 1 * (100 - 46)) (100 * 10000) q_noisy T ≤
      (100 * 10000) ^ q_noisy)
    (hFN : 20 * falseNegMass (10000 * 46 + 5 * (100 - 46)) (100 * 10000) q_noisy T ≤
      (100 * 10000) ^ q_noisy) :
    4 * binomSumInt (1 * 95) (100 * 10000) 52607
      (fun k => if 2 * (100 * 10000) * k > (52607 : Int) * (1 * 95 + 5 * 95) then 1 else 0) ≤
      (100 * 10000) ^ 52607 ∧
    4 * binomSumInt (5 * 95) (100 * 10000) 52607
      (fun k => if 2 * (100 * 10000) * k ≤ (52607 : Int) * (1 * 95 + 5 * 95) then 1 else 0) ≤
      (100 * 10000) ^ 52607 ∧
    20 * binomSumInt 1 4 23 (fun k => if (23 : Int) ≤ 2 * k then 1 else 0) ≤ 4 ^ 23 ∧
    (2 : Int) * ((23 * 52607 : Nat) : Int) < (q_noisy : Int) :=
  tolerant_witness_unconditional_separation_95 10000 1 5 46 100 95 100 2 52607 q_noisy T
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
    (by decide) (by decide) (by decide) (by decide) hFP hFN (by decide)

/-- Witness: Sensitivity-free distance lower certificate for B/N = 1/100, q = 100, t = 5, u = 4. -/
theorem witness_distance_lower_example (s_w : Int) (hs0 : 0 ≤ s_w) (hsD : s_w ≤ 100) :
    (4 : Int) ^ 5 * binomSumInt (1 * s_w) (100 * 100) 100 (fun k => if (5 : Int) ≤ k then 1 else 0) ≤
      (100 * (4 * 1 + (100 - 1))) ^ 100 :=
  witness_distance_lower_cert_chernoff 100 1 s_w 100 4 100 5
    (by decide) (by decide) hs0 hsD (by decide)

/-- Witness: FPR-free distance upper certificate for B/N = 5/100, s_lo = 80/100 <= s_w, q = 100, t = 1, u = 2. -/
theorem witness_distance_upper_example (s_w : Int) (hs_le : 80 ≤ s_w) (hsD : s_w ≤ 100) :
    (2 : Int) ^ (100 - 1) * binomSumInt (5 * s_w) (100 * 100) 100 (fun k => if k ≤ (1 : Int) then 1 else 0) ≤
      (5 * 80 + 2 * (100 * 100 - 5 * 80)) ^ 100 :=
  witness_distance_upper_cert_chernoff 100 5 80 s_w 100 2 100 1
    (by decide) (by decide) (by decide) hs_le hsD (by decide) (by decide)

end SublinearOversight.TolerantAudit
