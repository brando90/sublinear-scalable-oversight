import SublinearOversight.Core
import SublinearOversight.VilleAndAdaptive

/-!
  SublinearOversight.IdentityAwareLimits

  Machine-checked fixed-`r` identity-aware repeated-query analysis
  (sampling `m` items and querying each item `r` times) in pure Lean 4
  integer arithmetic (zero external libraries, standard axioms only):
    1. Idealized Independent-Repeat Regime (`bernoulli_union_int`,
       `identity_aware_indep_clean_fp_bound`, `identity_aware_indep_95_clean_gate`,
       `identity_aware_indep_detect_bound`, `identity_aware_indep_joint_95`): proves
       clean-gate (`20 m a_0^r <= D^r`), detection (`m = t k`, `D^r N <= k s^r B`), and
       exact joint simultaneous 95%/5% feasibility under `200 N a_0^r <= B s^r`
       (i.e. `((s/D)/(a_0/D))^r >= 200/eps`) with `k = ceil(D^r N / (s^r B)) <= 2 D^r N / (s^r B)`
       and `m = 5k`; analytically choosing `r = ceil(log_{s/a_0}(200/eps))` for `0 < a_0 < s <= D`
       yields `O(eps^(-(1+gamma)) log(1/eps))` calls with `gamma = log(D/s)/log(s/a_0)`
       (`O((1/eps) log(1/eps))` when `s = D`).
    2. Persistent Item-Level False-Positive Floor (`persistent_mixture_fp_floor`,
       `persistent_mixture_fp_le_denom`, `persistent_fp_any_unanimous_aggregator_floor`,
       `identity_aware_1strike_persistent_collapse`): proves any aggregator accepting
       unanimous positive transcripts keeps clean FPR `>= a_p / D`, causing 1-strike collapse.
    3. Persistent-FP Information-Theoretic Lower Bound & Certified Witness Separation:
       (a) Fixed-`r` binary-aggregated i.i.d. fleet rules `T : {0,1}^m -> {0,1}`
           (`identity_aware_persistent_le_cam_lower_bound_95`,
            `identity_aware_persistent_repeat_penalty`,
            `identity_aware_persistent_vs_witness_certified_95`): proves
           `q_tot = r * m = Omega(r / eps^2)` for `0 < a_eff < D`.
       (b) General Adaptive Full-Transcript Repeat Strategies
           (`AdaptiveRepeatStrategy`, `le_cam_two_point_weighted`,
            `noisy_two_sided_weighted_it_lower_bound_95`,
            `adaptAcceptMass_bounds`, `adaptFalsePos_complement_identity`,
            `identity_aware_adaptive_distinct_items_lower_bound_95`,
            `identity_aware_adaptive_total_calls_lower_bound_95`,
            `identity_aware_adaptive_vs_witness_certified_95`): proves that under a
           latent persistent-FP mixture (`a_p / D` clean items sharing repeat law
           `u1 / R` with persistent defects, transient clean items using `u0 / R`),
           NO adaptive full-transcript strategy with arbitrary early stopping,
           adaptive repeat allocation, and unaggregated repeat histories can beat
           `Omega(a_p * (D - a_p) / (eps^2 * (s - a_p)^2))` distinct items or total
           calls — strictly beaten by `alpha_cert = 0` dual-witness auditing.
    4. Concrete numeric/certified satisfiability and adaptive-semantics witnesses.
-/

namespace SublinearOversight.IdentityAwareLimits

open SublinearOversight
open SublinearOversight.InformationLowerBound

/-- `r`-of-`r` unanimity per-item aggregator: returns `true` iff every repeat flags. -/
def unanimityFlag (xs : List Bool) : Bool := xs.all id

/-- Cleared-denominator per-item `r`-unanimity clean FPR numerator over `D^(r+1)` under a
    mixture with persistent clean-FP fraction `a_p / D` and transient rate `a_t / D`. -/
def cleanPersistentMixtureMass (a_p a_t D : Int) (r : Nat) : Int :=
  a_p * D ^ r + (D - a_p) * a_t ^ r

/-! Private algebraic helpers. -/

private theorem int_pow_nonneg_local {x : Int} (hx : 0 ≤ x) (n : Nat) : 0 ≤ x ^ n := by
  induction n with
  | zero => simp
  | succ k ih =>
    rw [Int.pow_succ]
    exact Int.mul_nonneg ih hx

private theorem int_pow_pos_local {x : Int} (hx : 0 < x) (n : Nat) : 0 < x ^ n := by
  induction n with
  | zero => simp
  | succ k ih =>
    rw [Int.pow_succ]
    exact Int.mul_pos ih hx

private theorem int_pow_le_pow {a b : Int} (ha : 0 ≤ a) (hab : a ≤ b) (n : Nat) :
    a ^ n ≤ b ^ n := by
  induction n with
  | zero => simp
  | succ k ih =>
    rw [Int.pow_succ, Int.pow_succ]
    calc
      a ^ k * a ≤ b ^ k * a := Int.mul_le_mul_of_nonneg_right ih ha
      _ ≤ b ^ k * b := Int.mul_le_mul_of_nonneg_left hab (int_pow_nonneg_local (by omega) k)

/-! Section 1: Idealized Independent-Repeat Regime (Joint 95%/5% Feasibility). -/

/-- Exact cleared-denominator Bernoulli union bound for all `m : Nat`:
    `M * (M^m - (M - x)^m) <= m * x * M^m` whenever `0 <= x <= M`. -/
theorem bernoulli_union_int (M x : Int) (m : Nat) (hx0 : 0 ≤ x) (hxM : x ≤ M) :
    M * (M ^ m - (M - x) ^ m) ≤ (m : Int) * x * M ^ m := by
  induction m with
  | zero =>
    simp
  | succ k ih =>
    have hM0 : 0 ≤ M := by omega
    have hMx_le : (M - x) ^ k ≤ M ^ k := int_pow_le_pow (by omega) (by omega) k
    have hpow_step : M * (M ^ (k + 1) - (M - x) ^ (k + 1)) =
        M * (M * (M ^ k - (M - x) ^ k)) + M * (x * (M - x) ^ k) := by
      rw [Int.pow_succ, Int.pow_succ]
      have h1 : M ^ k * M - (M - x) ^ k * (M - x) =
          M * (M ^ k - (M - x) ^ k) + x * (M - x) ^ k := by
        rw [Int.mul_sub, Int.mul_sub]
        have e1 : M ^ k * M = M * M ^ k := Int.mul_comm _ _
        have e2 : (M - x) ^ k * M = M * (M - x) ^ k := Int.mul_comm _ _
        have e3 : (M - x) ^ k * x = x * (M - x) ^ k := Int.mul_comm _ _
        rw [e1, e2, e3]
        omega
      rw [h1, Int.mul_add]
    rw [hpow_step]
    have h1 := Int.mul_le_mul_of_nonneg_left ih hM0
    have h2 : M * (x * (M - x) ^ k) ≤ M * (x * M ^ k) :=
      Int.mul_le_mul_of_nonneg_left (Int.mul_le_mul_of_nonneg_left hMx_le hx0) hM0
    have hR : ((k + 1 : Nat) : Int) * x * M ^ (k + 1) =
        M * ((k : Int) * x * M ^ k) + M * (x * M ^ k) := by
      have hk1 : ((k + 1 : Nat) : Int) = (k : Int) + 1 := by omega
      rw [hk1, Int.pow_succ, Int.add_mul, Int.one_mul, Int.add_mul]
      have e1 : (k : Int) * x * (M ^ k * M) = M * ((k : Int) * x * M ^ k) := by ac_rfl
      have e2 : x * (M ^ k * M) = M * (x * M ^ k) := by ac_rfl
      rw [e1, e2]
    rw [hR]
    omega

/-- Under idealized independent repeats (`a0 / D` per call), clean 1-strike false-alarm mass
    of `m` distinct items under `r`-of-`r` unanimity obeys the union bound `m * (a0/D)^r`. -/
theorem identity_aware_indep_clean_fp_bound (a0 D : Int) (m r : Nat)
    (ha0 : 0 ≤ a0) (ha0D : a0 ≤ D) :
    D ^ r * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m) ≤ (m : Int) * a0 ^ r * (D ^ r) ^ m :=
  bernoulli_union_int (D ^ r) (a0 ^ r) m (int_pow_nonneg_local ha0 r) (int_pow_le_pow ha0 ha0D r)

/-- When `20 * m * a0^r <= D^r` (equivalently `r >= log(20 * m) / log(D / a0)` for `0 < a0 < D`),
    independent `r`-unanimity over `m` items satisfies the exact `<= 5%` clean-fleet gate. -/
theorem identity_aware_indep_95_clean_gate (a0 D : Int) (m r : Nat)
    (ha0 : 0 ≤ a0) (ha0D : a0 ≤ D) (hD : 0 < D)
    (hGate : 20 * (m : Int) * a0 ^ r ≤ D ^ r) :
    20 * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m) ≤ (D ^ r) ^ m := by
  have hDr_pos : 0 < D ^ r := int_pow_pos_local hD r
  have hDrm_nn : 0 ≤ (D ^ r) ^ m := int_pow_nonneg_local (by omega) m
  have hu := identity_aware_indep_clean_fp_bound a0 D m r ha0 ha0D
  have h20u := Int.mul_le_mul_of_nonneg_left hu (by decide : (0 : Int) ≤ 20)
  have hg := Int.mul_le_mul_of_nonneg_right hGate hDrm_nn
  have hL : D ^ r * (20 * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m)) =
      20 * (D ^ r * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m)) := by ac_rfl
  have hM : 20 * ((m : Int) * a0 ^ r * (D ^ r) ^ m) =
      20 * (m : Int) * a0 ^ r * (D ^ r) ^ m := by ac_rfl
  have hcomb : D ^ r * (20 * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m)) ≤ D ^ r * (D ^ r) ^ m := by
    rw [hL]
    calc
      20 * (D ^ r * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m))
          ≤ 20 * ((m : Int) * a0 ^ r * (D ^ r) ^ m) := h20u
      _ = 20 * (m : Int) * a0 ^ r * (D ^ r) ^ m := hM
      _ ≤ D ^ r * (D ^ r) ^ m := hg
  by_cases hle : 20 * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m) ≤ (D ^ r) ^ m
  · exact hle
  · have hgt : (D ^ r) ^ m < 20 * ((D ^ r) ^ m - (D ^ r - a0 ^ r) ^ m) := by omega
    have hmul := Int.mul_lt_mul_of_pos_left hgt hDr_pos
    omega

/-- Independent `r`-unanimity detection bound on an `eps = B/N` defective fleet:
    `m = t * k` items with `D^r * N <= k * (s^r * B)` achieves miss `<= 2^(-t)`. -/
theorem identity_aware_indep_detect_bound (N B D s r k t : Nat)
    (hBN : B ≤ N) (hsD : s ≤ D) (hk : 1 ≤ k)
    (hcov : D ^ r * N ≤ k * (s ^ r * B)) :
    (D ^ r * N - s ^ r * B) ^ (t * k) * 2 ^ t ≤ (D ^ r * N) ^ (t * k) :=
  SublinearOversight.sublinear_noisy_audit_bound N B (D ^ r) (s ^ r) k t
    hBN (Nat.pow_le_pow_left hsD r) hk hcov

/-- Joint simultaneous 95%/5% feasibility of independent `r`-unanimity:
    whenever `200 * N * a0^r <= B * s^r` (cleared-denominator `((s/D)/(a0/D))^r >= 200/eps`)
    with `0 < B <= N`, `0 < s <= D`, `a0 <= D`, choosing `k = ceil((D^r * N) / (s^r * B))`
    and `m = 5 * k` simultaneously satisfies:
      (1) `1 <= k` and `k * (s^r * B) <= 2 * (D^r * N)`,
      (2) exact `<= 5%` clean-fleet false-alarm mass (`20 * FP <= (D^r)^(5*k)`), and
      (3) exact `<= 2^(-5) = 1/32 < 5%` defective-fleet miss mass. -/
theorem identity_aware_indep_joint_95
    (N B D a0 s r : Nat)
    (hB_pos : 0 < B) (hBN : B ≤ N) (hs_pos : 0 < s) (hsD : s ≤ D) (ha0D : a0 ≤ D)
    (hsep : 200 * (N : Int) * (a0 : Int) ^ r ≤ (B : Int) * (s : Int) ^ r) :
    let k : Nat := (D ^ r * N + s ^ r * B - 1) / (s ^ r * B)
    1 ≤ k ∧
    k * (s ^ r * B) ≤ 2 * (D ^ r * N) ∧
    20 * (((D : Int) ^ r) ^ (5 * k) - ((D : Int) ^ r - (a0 : Int) ^ r) ^ (5 * k)) ≤
      ((D : Int) ^ r) ^ (5 * k) ∧
    (D ^ r * N - s ^ r * B) ^ (5 * k) * 2 ^ 5 ≤ (D ^ r * N) ^ (5 * k) := by
  dsimp only
  let d : Nat := s ^ r * B
  let x : Nat := D ^ r * N
  let k : Nat := (x + d - 1) / d
  have hd_pos : 0 < d := Nat.mul_pos (Nat.pow_pos hs_pos) hB_pos
  have hdx : d ≤ x := Nat.mul_le_mul (Nat.pow_le_pow_left hsD r) hBN
  have hk1 : 1 ≤ k := by
    have h1 : d ≤ x + d - 1 := by omega
    have h2 : d / d ≤ (x + d - 1) / d := Nat.div_le_div_right h1
    rw [Nat.div_self hd_pos] at h2
    exact h2
  have hcov : x ≤ k * d := by
    have hdm : k * d + (x + d - 1) % d = x + d - 1 := by
      rw [Nat.mul_comm]
      exact Nat.div_add_mod (x + d - 1) d
    have hmod := Nat.mod_lt (x + d - 1) hd_pos
    omega
  have hk_ub : k * d ≤ 2 * x := by
    have h1 : k * d ≤ x + d - 1 := Nat.div_mul_le_self (x + d - 1) d
    omega
  have hGate : 20 * ((5 * k : Nat) : Int) * (a0 : Int) ^ r ≤ (D : Int) ^ r := by
    have hd_int_pos : (0 : Int) < (d : Int) := by omega
    have hDr_nn : (0 : Int) ≤ (D : Int) ^ r := int_pow_nonneg_local (by omega) r
    have ha0r_nn : (0 : Int) ≤ (a0 : Int) ^ r := int_pow_nonneg_local (by omega) r
    have hkd_int : ((k * d : Nat) : Int) ≤ ((2 * x : Nat) : Int) := Int.ofNat_le.mpr hk_ub
    have hmul_ub : 100 * ((k * d : Nat) : Int) * (a0 : Int) ^ r ≤
        100 * ((2 * x : Nat) : Int) * (a0 : Int) ^ r := by
      have h1 := Int.mul_le_mul_of_nonneg_left hkd_int (by decide : (0 : Int) ≤ 100)
      exact Int.mul_le_mul_of_nonneg_right h1 ha0r_nn
    have hL : 20 * ((5 * k : Nat) : Int) * (a0 : Int) ^ r * (d : Int) =
        100 * ((k * d : Nat) : Int) * (a0 : Int) ^ r := by
      rw [Int.natCast_mul, Int.natCast_mul]
      calc
        (20 : Int) * ((5 : Int) * (k : Int)) * (a0 : Int) ^ r * (d : Int)
            = (20 * 5) * ((k : Int) * (d : Int)) * (a0 : Int) ^ r := by ac_rfl
        _ = 100 * ((k : Int) * (d : Int)) * (a0 : Int) ^ r := by rfl
    have hM : 100 * ((2 * x : Nat) : Int) * (a0 : Int) ^ r =
        (D : Int) ^ r * (200 * (N : Int) * (a0 : Int) ^ r) := by
      have hx_cast : ((2 * x : Nat) : Int) = 2 * ((D : Int) ^ r * (N : Int)) := by
        show ((2 * (D ^ r * N) : Nat) : Int) = 2 * ((D : Int) ^ r * (N : Int))
        rw [Int.natCast_mul, Int.natCast_mul, Int.natCast_pow]
        rfl
      rw [hx_cast]
      calc
        (100 : Int) * (2 * ((D : Int) ^ r * (N : Int))) * (a0 : Int) ^ r
            = (D : Int) ^ r * ((100 * 2) * (N : Int) * (a0 : Int) ^ r) := by ac_rfl
        _ = (D : Int) ^ r * (200 * (N : Int) * (a0 : Int) ^ r) := by rfl
    have hR : (D : Int) ^ r * ((B : Int) * (s : Int) ^ r) = (D : Int) ^ r * (d : Int) := by
      have hd_cast : (d : Int) = (s : Int) ^ r * (B : Int) := by
        show ((s ^ r * B : Nat) : Int) = (s : Int) ^ r * (B : Int)
        rw [Int.natCast_mul, Int.natCast_pow]
      rw [hd_cast]
      ac_rfl
    have hsep_mul : (D : Int) ^ r * (200 * (N : Int) * (a0 : Int) ^ r) ≤
        (D : Int) ^ r * ((B : Int) * (s : Int) ^ r) :=
      Int.mul_le_mul_of_nonneg_left hsep hDr_nn
    have hcomb : 20 * ((5 * k : Nat) : Int) * (a0 : Int) ^ r * (d : Int) ≤
        (D : Int) ^ r * (d : Int) := by
      rw [hL]
      calc
        100 * ((k * d : Nat) : Int) * (a0 : Int) ^ r
            ≤ 100 * ((2 * x : Nat) : Int) * (a0 : Int) ^ r := hmul_ub
        _ = (D : Int) ^ r * (200 * (N : Int) * (a0 : Int) ^ r) := hM
        _ ≤ (D : Int) ^ r * ((B : Int) * (s : Int) ^ r) := hsep_mul
        _ = (D : Int) ^ r * (d : Int) := hR
    by_cases hle : 20 * ((5 * k : Nat) : Int) * (a0 : Int) ^ r ≤ (D : Int) ^ r
    · exact hle
    · have hgt : (D : Int) ^ r < 20 * ((5 * k : Nat) : Int) * (a0 : Int) ^ r := by omega
      have hmul := Int.mul_lt_mul_of_pos_right hgt hd_int_pos
      omega
  have hFP := identity_aware_indep_95_clean_gate (a0 : Int) (D : Int) (5 * k) r
    (by omega) (Int.ofNat_le.mpr ha0D) (by omega) hGate
  have hDet := identity_aware_indep_detect_bound N B D s r k 5 hBN hsD hk1 hcov
  exact ⟨hk1, hk_ub, hFP, hDet⟩

/-! Section 2: Persistent Item-Level False-Positive Floor (Assumption A6 Breakdown). -/

/-- No repeat count `r` can drive per-item `r`-unanimity clean FPR below persistent mass `a_p / D`. -/
theorem persistent_mixture_fp_floor (a_p a_t D : Int) (r : Nat)
    (hapD : a_p ≤ D) (hat : 0 ≤ a_t) :
    a_p * D ^ r ≤ cleanPersistentMixtureMass a_p a_t D r := by
  unfold cleanPersistentMixtureMass
  have htr : 0 ≤ (D - a_p) * a_t ^ r :=
    Int.mul_nonneg (by omega) (int_pow_nonneg_local hat r)
  omega

/-- Valid upper bound: persistent mixture clean FPR stays `<= 1` (`<= D * D^r`). -/
theorem persistent_mixture_fp_le_denom (a_p a_t D : Int) (r : Nat)
    (hapD : a_p ≤ D) (hat : 0 ≤ a_t) (hatD : a_t ≤ D) :
    cleanPersistentMixtureMass a_p a_t D r ≤ D * D ^ r := by
  unfold cleanPersistentMixtureMass
  have hpow : a_t ^ r ≤ D ^ r := int_pow_le_pow hat hatD r
  have hmul : (D - a_p) * a_t ^ r ≤ (D - a_p) * D ^ r :=
    Int.mul_le_mul_of_nonneg_left hpow (by omega)
  have hsum : a_p * D ^ r + (D - a_p) * D ^ r = D * D ^ r := by
    rw [← Int.add_mul]
    have h1 : a_p + (D - a_p) = D := by omega
    rw [h1]
  omega

/-- On persistent clean items (all `r` repeats flag `true`, mass `D^r`), ANY per-item
    aggregator `g` that accepts unanimous flags (majority, `k`-of-`r`, or `r`-of-`r`)
    triggers with probability `1` (`pmf D D (List.replicate r true) = D^r`). -/
theorem persistent_fp_any_unanimous_aggregator_floor (D : Int) (r : Nat)
    (g : List Bool → Bool) (hg : g (List.replicate r true) = true) :
    (if g (List.replicate r true) then pmf D D (List.replicate r true) else 0) = D ^ r := by
  simp only [hg, ↓reduceIte]
  clear hg g
  induction r with
  | zero => simp [List.replicate, pmf]
  | succ n ih =>
    simp only [List.replicate_succ, pmf, ih, Int.pow_succ, Int.mul_comm]

/-- Under persistent clean-item FP fraction `a_p / D > 0`, 1-strike identity-aware auditing
    over `m = 5 * k` items (`D <= k * a_p`) collapses on clean fleets (`> 95%` false alarm)
    for EVERY repeat count `r >= 1`. -/
theorem identity_aware_1strike_persistent_collapse (D a_p k : Nat)
    (hD_pos : 0 < D) (haD : a_p ≤ D) (hk : 1 ≤ k) (hcov : D ≤ k * a_p) :
    20 * (D - a_p) ^ (5 * k) < D ^ (5 * k) := by
  have hb := SublinearOversight.sublinear_noisy_audit_bound 1 1 D a_p k 5
    (by decide) haD hk (by simpa using hcov)
  simp only [Nat.mul_one] at hb
  have hDpow : 0 < D ^ (5 * k) := Nat.pow_pos hD_pos
  have h32 : 2 ^ 5 = 32 := by decide
  rw [h32] at hb
  omega

/-! Section 3: Persistent-FP Information-Theoretic Lower Bound & Certified Witness Separation. -/

/--
  Information-Theoretic Lower Bound for Identity-Aware `r`-Repeat Auditors with Persistent FP:
  For ANY deterministic fleet rule `T : List Bool -> Bool` on `m` aggregated per-item verdicts
  of an `r`-repeat auditor (`r >= 1`, total judge calls `q_tot = r * m`) with effective clean
  FPR `0 < a_eff / D < 1` (bounded below by persistent floor `a_p <= a_eff`) and effective
  defective sensitivity `s_eff / D` (`s_eff != a_eff`), achieving 95%/5% forces
    `3 * r * a_eff * (D - a_eff) * N^2 < 4 * q_tot * B^2 * (s_eff - a_eff)^2`,
  i.e., `q_tot = Omega(r * alpha_eff * (1 - alpha_eff) / (eps^2 * (s_eff/D - alpha_eff)^2))`.
-/
theorem identity_aware_persistent_le_cam_lower_bound_95
    (N B a_eff s_eff D : Int) (m r : Nat) (T : List Bool → Bool)
    (hN : 0 < N) (ha0 : 0 < a_eff) (haD : a_eff < D) (hr : 1 ≤ r)
    (hFP : 20 * falsePosMass (N * a_eff) (N * D) m T ≤ (N * D) ^ m)
    (hFN : 20 * falseNegMass (N * a_eff + B * (s_eff - a_eff)) (N * D) m T ≤ (N * D) ^ m) :
    3 * (r : Int) * a_eff * (D - a_eff) * (N * N) <
      4 * ((r * m : Nat) : Int) * (B * B) * ((s_eff - a_eff) * (s_eff - a_eff)) := by
  have hlb := noisy_fleet_it_lower_bound_95 N B a_eff s_eff D m T hN ha0 haD hFP hFN
  have hr_pos : (0 : Int) < (r : Int) := by omega
  have hmul := Int.mul_lt_mul_of_pos_left hlb hr_pos
  have hL : (r : Int) * (3 * a_eff * (D - a_eff) * (N * N)) =
      3 * (r : Int) * a_eff * (D - a_eff) * (N * N) := by ac_rfl
  have hrm : ((r * m : Nat) : Int) = (r : Int) * (m : Int) := Int.natCast_mul r m
  have hR : (r : Int) * (4 * (m : Int) * (B * B) * ((s_eff - a_eff) * (s_eff - a_eff))) =
      4 * ((r * m : Nat) : Int) * (B * B) * ((s_eff - a_eff) * (s_eff - a_eff)) := by
    rw [hrm]
    ac_rfl
  rw [hL, hR] at hmul
  exact hmul

/-- When persistent clean FP prevents `a_eff` from dropping, repeating `r >= 2` times per
    item strictly increases the information-theoretic total-call lower bound relative to `r = 1`. -/
theorem identity_aware_persistent_repeat_penalty
    (N a_p D : Int) (r : Nat) (hN : 0 < N) (hap : 0 < a_p) (hapD : a_p < D) (hr : 2 ≤ r) :
    3 * (1 : Int) * a_p * (D - a_p) * (N * N) <
      3 * (r : Int) * a_p * (D - a_p) * (N * N) := by
  have hpos : 0 < 3 * a_p * (D - a_p) * (N * N) :=
    Int.mul_pos (Int.mul_pos (Int.mul_pos (by decide) hap) (by omega)) (Int.mul_pos hN hN)
  have hlt : (1 : Int) * (3 * a_p * (D - a_p) * (N * N)) <
      (r : Int) * (3 * a_p * (D - a_p) * (N * N)) :=
    Int.mul_lt_mul_of_pos_right (by omega) hpos
  have e1 : (1 : Int) * (3 * a_p * (D - a_p) * (N * N)) =
      3 * (1 : Int) * a_p * (D - a_p) * (N * N) := by ac_rfl
  have e2 : (r : Int) * (3 * a_p * (D - a_p) * (N * N)) =
      3 * (r : Int) * a_p * (D - a_p) * (N * N) := by ac_rfl
  rw [e1, e2] at hlt
  exact hlt

/--
  Certified End-to-End Separation Against Persistent-FP Fixed-`r` Binary-Aggregated Auditors:
  Under coverage (`D*N <= m_w*s_w*B`) and crossover (`20*c_w*m_w*B^2*(s_eff - a_eff)^2 <=
  3*r*a_eff*(D - a_eff)*N^2`), constructive dual-witness auditing (`q_w = 5 * m_w`)
  simultaneously proves exact `0` FP, `>= 95%` detection (`<= 2^-5 < 5%` miss), AND strictly
  beats every 95%/5% fixed-`r` binary-aggregated i.i.d. fleet rule (`c_w * (5 * m_w) < r * m`)
  with interior effective clean FPR `0 < a_eff < D`.
-/
theorem identity_aware_persistent_vs_witness_certified_95
    (N B a_eff s_eff D c_w s_w m_w m r : Nat) (T : List Bool → Bool)
    (hB_pos : 0 < B) (hBN : B ≤ N) (ha_pos : 0 < a_eff) (haD : a_eff < D)
    (hsD : s_w ≤ D) (hgap : a_eff ≠ s_eff) (hmw : 1 ≤ m_w) (hr : 1 ≤ r)
    (hcov : D * N ≤ m_w * (s_w * B))
    (hFP : 20 * falsePosMass ((N : Int) * (a_eff : Int)) ((N : Int) * (D : Int)) m T ≤
      ((N : Int) * (D : Int)) ^ m)
    (hFN : 20 * falseNegMass ((N : Int) * (a_eff : Int) + (B : Int) * ((s_eff : Int) - (a_eff : Int)))
      ((N : Int) * (D : Int)) m T ≤ ((N : Int) * (D : Int)) ^ m)
    (h_cross : 20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
      (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))) ≤
      3 * (r : Int) * (a_eff : Int) * ((D : Int) - (a_eff : Int)) * ((N : Int) * (N : Int))) :
    JudgeAwareAudit.upper 0 (D : Int) (5 * m_w) 1 = 0 ∧
    (D * N - s_w * B) ^ (5 * m_w) * 2 ^ 5 ≤ (D * N) ^ (5 * m_w) ∧
    (c_w : Int) * ((5 * m_w : Nat) : Int) < ((r * m : Nat) : Int) := by
  have hw := ChernoffAndWitness.witness_zero_fp_sublinear N B D s_w m_w 5 hBN hsD hmw hcov
  have hlb := identity_aware_persistent_le_cam_lower_bound_95
    (N : Int) (B : Int) (a_eff : Int) (s_eff : Int) (D : Int) m r T
    (by omega) (by omega) (by omega) hr hFP hFN
  have hdiff_sq_pos : 0 < ((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int)) := by
    by_cases hlt : (a_eff : Int) < (s_eff : Int)
    · exact Int.mul_pos (by omega) (by omega)
    · have hneg : 0 < -((s_eff : Int) - (a_eff : Int)) := by omega
      have hmul := Int.mul_pos hneg hneg
      rw [Int.neg_mul_neg] at hmul
      exact hmul
  have hfac_pos : 0 < 4 * ((B : Int) * (B : Int)) * (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))) :=
    Int.mul_pos (Int.mul_pos (by decide) (Int.mul_pos (by omega) (by omega))) hdiff_sq_pos
  have hL : (c_w : Int) * ((5 * m_w : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int)))) =
      20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
      (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))) := by
    have h5m : ((5 * m_w : Nat) : Int) = 5 * (m_w : Int) := by omega
    have h20 : (5 : Int) * 4 = 20 := by decide
    rw [h5m]
    calc
      (c_w : Int) * (5 * (m_w : Int)) *
          (4 * ((B : Int) * (B : Int)) * (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))))
          = (5 * 4) * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
              (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))) := by ac_rfl
      _ = 20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
            (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))) := by rw [h20]
  have hR : 4 * ((r * m : Nat) : Int) * ((B : Int) * (B : Int)) *
      (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))) =
      ((r * m : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int)))) := by
    ac_rfl
  have htot : (c_w : Int) * ((5 * m_w : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int)))) <
      ((r * m : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int)))) := by
    rw [hL, ← hR]
    exact Int.lt_of_le_of_lt h_cross hlb
  have hsep : (c_w : Int) * ((5 * m_w : Nat) : Int) < ((r * m : Nat) : Int) := by
    by_cases hlt : (c_w : Int) * ((5 * m_w : Nat) : Int) < ((r * m : Nat) : Int)
    · exact hlt
    · have hge : ((r * m : Nat) : Int) ≤ (c_w : Int) * ((5 * m_w : Nat) : Int) := by omega
      have hmul := Int.mul_le_mul_of_nonneg_right hge (by omega : 0 ≤ 4 * ((B : Int) * (B : Int)) * (((s_eff : Int) - (a_eff : Int)) * ((s_eff : Int) - (a_eff : Int))))
      omega
  exact ⟨hw.1, hw.2, hsep⟩

/-! Section 4: Four Concrete Satisfiability & Separation Witnesses. -/

/-- Witness 1: Under idealized independent repeats (`D=100, a0=5, r=4, m=400`),
    1-strike `4`-unanimity clears the `<= 5%` clean gate in `1,600` total calls. -/
theorem witness_indep_repeat_sublinear_95 :
    20 * (((100 : Int) ^ 4) ^ 400 - ((100 : Int) ^ 4 - 5 ^ 4) ^ 400) ≤ ((100 : Int) ^ 4) ^ 400 :=
  identity_aware_indep_95_clean_gate 5 100 400 4 (by decide) (by decide) (by decide) (by decide)

/-- Witness 2: At `25%` persistent clean FP (`a_p=25, a_t=10, D=100`), even `r=5` unanimity
    repeats keep clean FPR `>= 25%`. -/
theorem witness_persistent_floor_invariant :
    (25 : Int) * 100 ^ 5 ≤ cleanPersistentMixtureMass 25 10 100 5 :=
  persistent_mixture_fp_floor 25 10 100 5 (by decide) (by decide)

/-- Witness 3: At `25%` persistent clean FP, 1-strike identity-aware auditing over just
    `20` items (`k=4, m=20`) suffers `> 95%` clean false alarm regardless of repeat count `r`. -/
theorem witness_persistent_1strike_collapse :
    20 * (100 - 25) ^ (5 * 4) < 100 ^ (5 * 4) :=
  identity_aware_1strike_persistent_collapse 100 25 4 (by decide) (by decide) (by decide) (by decide)

/-- Witness 4: At `eps=1%` (`N=10000, B=100`), `a_eff=25%`, `s_eff=100%`, `r=5` repeats,
    certified witness auditing (`s_w=100%, c_w=2, m_w=100 -> 1,000` cost units) achieves
    exact `0` FP, `>= 95%` detection, and strictly beats EVERY `5`-repeat persistent-FP auditor. -/
theorem witness_persistent_vs_certified_95 (m : Nat) (T : List Bool → Bool)
    (hFP : 20 * falsePosMass ((10000 : Int) * 25) ((10000 : Int) * 100) m T ≤
      ((10000 : Int) * 100) ^ m)
    (hFN : 20 * falseNegMass ((10000 : Int) * 25 + (100 : Int) * (100 - 25))
      ((10000 : Int) * 100) m T ≤ ((10000 : Int) * 100) ^ m) :
    JudgeAwareAudit.upper 0 100 (5 * 100) 1 = 0 ∧
    (100 * 10000 - 100 * 100) ^ (5 * 100) * 2 ^ 5 ≤ (100 * 10000) ^ (5 * 100) ∧
    (2 : Int) * ((5 * 100 : Nat) : Int) < ((5 * m : Nat) : Int) :=
  identity_aware_persistent_vs_witness_certified_95 10000 100 25 100 100 2 100 100 m 5 T
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
    (by decide) (by decide) hFP hFN (by decide)

/-!
  Section 5: General Adaptive Full-Transcript Identity-Aware Repeat Strategies.

  Models ANY adaptive auditor with total query budget `Q` and distinct-item budget `M`:
  at every decision node (implicitly conditioning on the full unaggregated repeat transcript
  of all items queried so far), the strategy may stop early with a Boolean verdict, draw a
  fresh i.i.d. item (`queryNew`), or re-query any previously drawn item `idx : Fin k`
  (`repeatItem idx`) as many times and in any interleaved order as desired.

  Under the latent persistent-FP mixture model:
    - Each freshly drawn item has latent type `z_i : Bool` drawn i.i.d.:
      `Pr_{H0}[z_i = true] = a_p / D` (persistent clean-FP item),
      `Pr_{H1}[z_i = true] = (N * a_p + B * (s - a_p)) / (N * D)`.
    - Conditioned on `z_i = true`, each repeat query returns `true` with probability `u1 / R`
      (e.g., `u1 = R` deterministic flagging, or any shared persistent repeat law).
    - Conditioned on `z_i = false`, each repeat query returns `true` with probability `u0 / R`
      (arbitrary transient noise `0 <= u0 <= R`).
-/

/-- General adaptive full-transcript identity-aware repeat strategy with remaining total
    query budget `q`, remaining distinct-item draw budget `m`, and `k` items drawn so far. -/
inductive AdaptiveRepeatStrategy : Nat → Nat → Nat → Type
  | stop (verdict : Bool) : AdaptiveRepeatStrategy q m k
  | queryNew (onTrue onFalse : AdaptiveRepeatStrategy q m (k + 1)) :
      AdaptiveRepeatStrategy (q + 1) (m + 1) k
  | repeatItem (idx : Fin k) (onTrue onFalse : AdaptiveRepeatStrategy q m k) :
      AdaptiveRepeatStrategy (q + 1) m k

/-- Exact conditional rejection (alarm) mass of an adaptive full-transcript strategy given
    latent item types `zs`, scaled by `R^q` (integer numerator over `R^q`). -/
def adaptAcceptMass (u0 u1 R : Int) (zs : List Bool) :
    {q m k : Nat} → AdaptiveRepeatStrategy q m k → Int
  | q, _, _, .stop true => R ^ q
  | _, _, _, .stop false => 0
  | _, _, k, .queryNew onT onF =>
      let u := if zs.getD k false then u1 else u0
      u * adaptAcceptMass u0 u1 R zs onT + (R - u) * adaptAcceptMass u0 u1 R zs onF
  | _, _, _, .repeatItem idx onT onF =>
      let u := if zs.getD idx.val false then u1 else u0
      u * adaptAcceptMass u0 u1 R zs onT + (R - u) * adaptAcceptMass u0 u1 R zs onF

/-- Exact unnormalized clean-fleet false-positive mass over denominator `D^M * R^Q`. -/
def adaptFalsePosMass (a0 D u0 u1 R : Int) {Q M : Nat}
    (strat : AdaptiveRepeatStrategy Q M 0) : Int :=
  sumBits M (fun zs => pmf a0 D zs * adaptAcceptMass u0 u1 R zs strat)

/-- Exact unnormalized defective-fleet false-negative mass over denominator `D^M * R^Q`. -/
def adaptFalseNegMass (a1 D u0 u1 R : Int) {Q M : Nat}
    (strat : AdaptiveRepeatStrategy Q M 0) : Int :=
  sumBits M (fun zs => pmf a1 D zs * (R ^ Q - adaptAcceptMass u0 u1 R zs strat))

private theorem sumBits_add_local (q : Nat) (f g : List Bool → Int) :
    sumBits q (fun xs => f xs + g xs) = sumBits q f + sumBits q g := by
  induction q generalizing f g with
  | zero => simp [sumBits]
  | succ n ih =>
    simp only [sumBits]
    rw [ih (fun xs => f (true :: xs)) (fun xs => g (true :: xs)),
        ih (fun xs => f (false :: xs)) (fun xs => g (false :: xs))]
    omega

private theorem sumBits_mul_const_local (q : Nat) (c : Int) (f : List Bool → Int) :
    sumBits q (fun xs => c * f xs) = c * sumBits q f := by
  induction q generalizing f with
  | zero => simp [sumBits]
  | succ n ih =>
    simp only [sumBits]
    rw [ih (fun xs => f (true :: xs)), ih (fun xs => f (false :: xs)), Int.mul_add]

private theorem sumBits_mono_len_local (q : Nat) {f g : List Bool → Int}
    (h : ∀ xs, xs.length = q → f xs ≤ g xs) :
    sumBits q f ≤ sumBits q g := by
  induction q generalizing f g with
  | zero =>
    simp only [sumBits]
    exact h [] rfl
  | succ n ih =>
    simp only [sumBits]
    have h1 := ih (fun xs hlen => h (true :: xs) (by simp [hlen]))
    have h2 := ih (fun xs hlen => h (false :: xs) (by simp [hlen]))
    omega

private theorem sumBits_nonneg_len_local (q : Nat) {f : List Bool → Int}
    (h : ∀ xs, xs.length = q → 0 ≤ f xs) :
    0 ≤ sumBits q f := by
  induction q generalizing f with
  | zero =>
    simp only [sumBits]
    exact h [] rfl
  | succ n ih =>
    simp only [sumBits]
    have h1 := ih (fun xs hlen => h (true :: xs) (by simp [hlen]))
    have h2 := ih (fun xs hlen => h (false :: xs) (by simp [hlen]))
    omega

private theorem pmf_nonneg_local (a D : Int) (ha : 0 ≤ a) (haD : a ≤ D) (xs : List Bool) :
    0 ≤ pmf a D xs := by
  induction xs with
  | nil => simp [pmf]
  | cons b tl ih =>
    cases b with
    | true =>
      simp only [pmf]
      exact Int.mul_nonneg ha ih
    | false =>
      simp only [pmf]
      exact Int.mul_nonneg (by omega) ih

private theorem absInt_nonneg_local (x : Int) : 0 ≤ absInt x := by
  unfold absInt
  split <;> omega

private theorem int_sq_nonneg_local (x : Int) : 0 ≤ x * x := by
  by_cases hx : 0 ≤ x
  · exact Int.mul_nonneg hx hx
  · have hneg : 0 ≤ -x := by omega
    have hmul : 0 ≤ (-x) * (-x) := Int.mul_nonneg hneg hneg
    rw [Int.neg_mul_neg] at hmul
    exact hmul

/-- Conditional mass conservation and bounds: for every adaptive full-transcript strategy,
    `0 <= adaptAcceptMass u0 u1 R zs strat <= R^q`. -/
theorem adaptAcceptMass_bounds (u0 u1 R : Int) (zs : List Bool)
    (hu0 : 0 ≤ u0) (hu0R : u0 ≤ R) (hu1 : 0 ≤ u1) (hu1R : u1 ≤ R) :
    ∀ {q m k : Nat} (strat : AdaptiveRepeatStrategy q m k),
      0 ≤ adaptAcceptMass u0 u1 R zs strat ∧ adaptAcceptMass u0 u1 R zs strat ≤ R ^ q
  | q, _, _, .stop true => by
    simp only [adaptAcceptMass]
    exact ⟨int_pow_nonneg_local (by omega) q, Int.le_refl _⟩
  | q, _, _, .stop false => by
    simp only [adaptAcceptMass]
    exact ⟨Int.le_refl _, int_pow_nonneg_local (by omega) q⟩
  | q + 1, _, k, .queryNew onT onF => by
    simp only [adaptAcceptMass]
    have hT := adaptAcceptMass_bounds u0 u1 R zs hu0 hu0R hu1 hu1R onT
    have hF := adaptAcceptMass_bounds u0 u1 R zs hu0 hu0R hu1 hu1R onF
    have hu : 0 ≤ (if zs.getD k false then u1 else u0) ∧
        (if zs.getD k false then u1 else u0) ≤ R := by
      split <;> exact ⟨by omega, by omega⟩
    let u := if zs.getD k false then u1 else u0
    change 0 ≤ u * adaptAcceptMass u0 u1 R zs onT + (R - u) * adaptAcceptMass u0 u1 R zs onF ∧
      u * adaptAcceptMass u0 u1 R zs onT + (R - u) * adaptAcceptMass u0 u1 R zs onF ≤ R ^ (q + 1)
    have hnn1 : 0 ≤ u * adaptAcceptMass u0 u1 R zs onT := Int.mul_nonneg hu.1 hT.1
    have hnn2 : 0 ≤ (R - u) * adaptAcceptMass u0 u1 R zs onF := Int.mul_nonneg (by omega) hF.1
    have hub1 : u * adaptAcceptMass u0 u1 R zs onT ≤ u * R ^ q :=
      Int.mul_le_mul_of_nonneg_left hT.2 hu.1
    have hub2 : (R - u) * adaptAcceptMass u0 u1 R zs onF ≤ (R - u) * R ^ q :=
      Int.mul_le_mul_of_nonneg_left hF.2 (by omega)
    have hsum : u * R ^ q + (R - u) * R ^ q = R ^ (q + 1) := by
      rw [← Int.add_mul, Int.pow_succ]
      have hR : u + (R - u) = R := by omega
      rw [hR, Int.mul_comm]
    exact ⟨by omega, by omega⟩
  | q + 1, _, _, .repeatItem idx onT onF => by
    simp only [adaptAcceptMass]
    have hT := adaptAcceptMass_bounds u0 u1 R zs hu0 hu0R hu1 hu1R onT
    have hF := adaptAcceptMass_bounds u0 u1 R zs hu0 hu0R hu1 hu1R onF
    have hu : 0 ≤ (if zs.getD idx.val false then u1 else u0) ∧
        (if zs.getD idx.val false then u1 else u0) ≤ R := by
      split <;> exact ⟨by omega, by omega⟩
    let u := if zs.getD idx.val false then u1 else u0
    change 0 ≤ u * adaptAcceptMass u0 u1 R zs onT + (R - u) * adaptAcceptMass u0 u1 R zs onF ∧
      u * adaptAcceptMass u0 u1 R zs onT + (R - u) * adaptAcceptMass u0 u1 R zs onF ≤ R ^ (q + 1)
    have hnn1 : 0 ≤ u * adaptAcceptMass u0 u1 R zs onT := Int.mul_nonneg hu.1 hT.1
    have hnn2 : 0 ≤ (R - u) * adaptAcceptMass u0 u1 R zs onF := Int.mul_nonneg (by omega) hF.1
    have hub1 : u * adaptAcceptMass u0 u1 R zs onT ≤ u * R ^ q :=
      Int.mul_le_mul_of_nonneg_left hT.2 hu.1
    have hub2 : (R - u) * adaptAcceptMass u0 u1 R zs onF ≤ (R - u) * R ^ q :=
      Int.mul_le_mul_of_nonneg_left hF.2 (by omega)
    have hsum : u * R ^ q + (R - u) * R ^ q = R ^ (q + 1) := by
      rw [← Int.add_mul, Int.pow_succ]
      have hR : u + (R - u) = R := by omega
      rw [hR, Int.mul_comm]
    exact ⟨by omega, by omega⟩

/-- Exact total probability conservation for any adaptive strategy under `a0 / D`. -/
theorem adaptFalsePos_complement_identity (a0 D u0 u1 R : Int) {Q M : Nat}
    (strat : AdaptiveRepeatStrategy Q M 0) :
    adaptFalsePosMass a0 D u0 u1 R strat +
      sumBits M (fun zs => pmf a0 D zs * (R ^ Q - adaptAcceptMass u0 u1 R zs strat)) =
      D ^ M * R ^ Q := by
  unfold adaptFalsePosMass
  rw [← sumBits_add_local]
  have hcongr :
      sumBits M (fun zs =>
        pmf a0 D zs * adaptAcceptMass u0 u1 R zs strat +
        pmf a0 D zs * (R ^ Q - adaptAcceptMass u0 u1 R zs strat)) =
      sumBits M (fun zs => R ^ Q * pmf a0 D zs) := by
    have step : ∀ q, ∀ f g : List Bool → Int, (∀ xs, f xs = g xs) → sumBits q f = sumBits q g := by
      intro q
      induction q with
      | zero => intro f g h; simp [sumBits, h]
      | succ n ih =>
        intro f g h
        simp only [sumBits]
        rw [ih _ _ (fun xs => h (true :: xs)), ih _ _ (fun xs => h (false :: xs))]
    apply step
    intro zs
    rw [← Int.mul_add]
    have h1 : adaptAcceptMass u0 u1 R zs strat + (R ^ Q - adaptAcceptMass u0 u1 R zs strat) = R ^ Q := by
      omega
    rw [h1, Int.mul_comm]
  rw [hcongr, sumBits_mul_const_local, sumBits_pmf, Int.mul_comm]

/--
  Generalized Randomized / Weighted Le Cam Two-Point Lemma:
  For ANY bounded soft test `f : List Bool -> Int` satisfying `0 <= f xs <= W` on transcripts
  of length `M` (covering arbitrary randomized rules and conditional adaptive repeat trees),
    `2 * W * D^M <= 2 * (FP_f + FN_f) + W * L1(P0^M, P1^M)`.
-/
theorem le_cam_two_point_weighted (a0 a1 D W : Int) (M : Nat) (f : List Bool → Int)
    (hf : ∀ xs, xs.length = M → 0 ≤ f xs ∧ f xs ≤ W) :
    2 * W * D ^ M ≤
      2 * (sumBits M (fun xs => pmf a0 D xs * f xs) +
           sumBits M (fun xs => pmf a1 D xs * (W - f xs))) +
      W * l1Dist a0 a1 D M := by
  have hsum : sumBits M (fun xs => W * (pmf a0 D xs + pmf a1 D xs)) = 2 * W * D ^ M := by
    rw [sumBits_mul_const_local, sumBits_add_local, sumBits_pmf, sumBits_pmf]
    have h2 : W * (D ^ M + D ^ M) = 2 * W * D ^ M := by
      have : (2 : Int) = 1 + 1 := by decide
      calc
        W * (D ^ M + D ^ M) = (1 + 1) * (W * D ^ M) := by
          rw [Int.add_mul, Int.one_mul, Int.mul_add]
        _ = 2 * (W * D ^ M) := by rw [← this]
        _ = 2 * W * D ^ M := by ac_rfl
    exact h2
  have hrhs :
      2 * (sumBits M (fun xs => pmf a0 D xs * f xs) +
           sumBits M (fun xs => pmf a1 D xs * (W - f xs))) +
      W * l1Dist a0 a1 D M =
      sumBits M (fun xs =>
        2 * (pmf a0 D xs * f xs + pmf a1 D xs * (W - f xs)) +
        W * absInt (pmf a1 D xs - pmf a0 D xs)) := by
    unfold l1Dist
    rw [← sumBits_add_local, ← sumBits_mul_const_local, ← sumBits_mul_const_local, ← sumBits_add_local]
  rw [← hsum, hrhs]
  apply sumBits_mono_len_local
  intro xs hlen
  have hfb := hf xs hlen
  let p0 := pmf a0 D xs
  let p1 := pmf a1 D xs
  let v := f xs
  change W * (p0 + p1) ≤ 2 * (p0 * v + p1 * (W - v)) + W * absInt (p1 - p0)
  unfold absInt
  by_cases hle : 0 ≤ p1 - p0
  · simp only [hle, ↓reduceIte]
    have hdiff : 0 ≤ (p1 - p0) * (W - v) := Int.mul_nonneg hle (by omega)
    have hid : 2 * (p0 * v + p1 * (W - v)) + W * (p1 - p0) - W * (p0 + p1) =
        2 * ((p1 - p0) * (W - v)) := by
      have e1 : p1 * (W - v) = p1 * W - p1 * v := Int.mul_sub p1 W v
      have e2 : (p1 - p0) * (W - v) = p1 * W - p1 * v - (p0 * W - p0 * v) := by
        rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
      have e3 : W * (p1 - p0) = W * p1 - W * p0 := Int.mul_sub W p1 p0
      have e4 : W * (p0 + p1) = W * p0 + W * p1 := Int.mul_add W p0 p1
      have c1 : p0 * W = W * p0 := Int.mul_comm p0 W
      have c2 : p1 * W = W * p1 := Int.mul_comm p1 W
      rw [e1, e2, e3, e4, c1, c2]
      omega
    omega
  · simp only [hle, ↓reduceIte]
    have hdiff : 0 ≤ (p0 - p1) * v := Int.mul_nonneg (by omega) hfb.1
    have hid : 2 * (p0 * v + p1 * (W - v)) + W * -(p1 - p0) - W * (p0 + p1) =
        2 * ((p0 - p1) * v) := by
      have hneg : -(p1 - p0) = p0 - p1 := by omega
      have e1 : p1 * (W - v) = p1 * W - p1 * v := Int.mul_sub p1 W v
      have e2 : (p0 - p1) * v = p0 * v - p1 * v := Int.sub_mul p0 p1 v
      have e3 : W * (p0 - p1) = W * p0 - W * p1 := Int.mul_sub W p0 p1
      have e4 : W * (p0 + p1) = W * p0 + W * p1 := Int.mul_add W p0 p1
      have c2 : p1 * W = W * p1 := Int.mul_comm p1 W
      rw [hneg, e1, e2, e3, e4, c2]
      omega
    omega

/--
  Weighted / Randomized Information-Theoretic Lower Bound at 95%/5%:
  For ANY bounded soft test `f : List Bool -> Int` (`0 <= f xs <= W`, `0 < W`) on `M`
  i.i.d. latent draws clearing FPR <= 5% and FNR <= 5% (`0 < a0 < D`, `0 <= a1 <= D`),
    `3 * a0 * (D - a0) < 4 * M * (a1 - a0)^2`.
-/
theorem noisy_two_sided_weighted_it_lower_bound_95
    (a0 a1 D W : Int) (M : Nat) (f : List Bool → Int)
    (ha0 : 0 < a0) (ha0D : a0 < D) (hW : 0 < W)
    (hf : ∀ xs, xs.length = M → 0 ≤ f xs ∧ f xs ≤ W)
    (hFP : 20 * sumBits M (fun xs => pmf a0 D xs * f xs) ≤ W * D ^ M)
    (hFN : 20 * sumBits M (fun xs => pmf a1 D xs * (W - f xs)) ≤ W * D ^ M) :
    3 * a0 * (D - a0) < 4 * (M : Int) * ((a1 - a0) * (a1 - a0)) := by
  by_cases h : 3 * a0 * (D - a0) < 4 * (M : Int) * ((a1 - a0) * (a1 - a0))
  · exact h
  · exfalso
    let V := a0 * (D - a0)
    let Δ := (a1 - a0) * (a1 - a0)
    have hVpos : 0 < V := Int.mul_pos ha0 (by omega)
    have hΔnn : 0 ≤ Δ := int_sq_nonneg_local (a1 - a0)
    have hM_le : 4 * ((M : Int) * Δ) ≤ 3 * V := by
      change ¬ (3 * a0 * (D - a0) < 4 * (M : Int) * Δ) at h
      have hassoc : 4 * ((M : Int) * Δ) = 4 * (M : Int) * Δ := by ac_rfl
      have hVdef : 3 * V = 3 * a0 * (D - a0) := by
        change 3 * (a0 * (D - a0)) = 3 * a0 * (D - a0); ac_rfl
      omega
    have hMΔ : (M : Int) * Δ < V := by omega
    have hbern := bernoulli_upper_int V Δ M hVpos hΔnn hMΔ
    have hV4 : V ≤ 4 * (V - (M : Int) * Δ) := by omega
    have hpow_nn : 0 ≤ (V + Δ) ^ M := int_pow_nonneg_local (by omega) M
    have h1 : (V + Δ) ^ M * V ≤ (V + Δ) ^ M * (4 * (V - (M : Int) * Δ)) :=
      Int.mul_le_mul_of_nonneg_left hV4 hpow_nn
    have h2 : (V + Δ) ^ M * (4 * (V - (M : Int) * Δ)) ≤ 4 * V ^ (M + 1) := by
      have hm := Int.mul_le_mul_of_nonneg_left hbern (by decide : (0 : Int) ≤ 4)
      have ha : (V + Δ) ^ M * (4 * (V - (M : Int) * Δ)) = 4 * ((V + Δ) ^ M * (V - (M : Int) * Δ)) := by
        ac_rfl
      rw [ha]; exact hm
    have h3 : (V + Δ) ^ M * V ≤ (4 * V ^ M) * V := by
      rw [Int.pow_succ] at h2
      have ha : 4 * (V ^ M * V) = (4 * V ^ M) * V := by ac_rfl
      rw [ha] at h2
      exact Int.le_trans h1 h2
    have h4 : (V + Δ) ^ M ≤ 4 * V ^ M := Int.le_of_mul_le_mul_right h3 hVpos
    have htv := tv_chi2_bound a0 a1 D M (by omega) (by omega)
    have hDpos : 0 < D ^ M := int_pow_pos_local (by omega) M
    have hD2pos : 0 < D ^ M * D ^ M := Int.mul_pos hDpos hDpos
    have htv2 : V ^ M * (l1Dist a0 a1 D M * l1Dist a0 a1 D M) ≤
        (D ^ M * D ^ M) * (3 * V ^ M) := by
      have hdiff_le : (V + Δ) ^ M - V ^ M ≤ 3 * V ^ M := by omega
      exact Int.le_trans htv (Int.mul_le_mul_of_nonneg_left hdiff_le (by omega))
    have hVM_pos : 0 < V ^ M := int_pow_pos_local hVpos M
    have hl1_sq_ub : l1Dist a0 a1 D M * l1Dist a0 a1 D M ≤ 3 * (D ^ M * D ^ M) := by
      have hr : (D ^ M * D ^ M) * (3 * V ^ M) = (3 * (D ^ M * D ^ M)) * V ^ M := by ac_rfl
      have hl : V ^ M * (l1Dist a0 a1 D M * l1Dist a0 a1 D M) =
          (l1Dist a0 a1 D M * l1Dist a0 a1 D M) * V ^ M := Int.mul_comm _ _
      rw [hr, hl] at htv2
      exact Int.le_of_mul_le_mul_right htv2 hVM_pos
    have hlecam := le_cam_two_point_weighted a0 a1 D W M f hf
    have hl1_w : 9 * (W * D ^ M) ≤ 5 * (W * l1Dist a0 a1 D M) := by
      have h2w : 2 * W * D ^ M = 2 * (W * D ^ M) := by ac_rfl
      rw [h2w] at hlecam
      omega
    have hl1_lb : 9 * D ^ M ≤ 5 * l1Dist a0 a1 D M := by
      have hL : W * (9 * D ^ M) = 9 * (W * D ^ M) := by ac_rfl
      have hR : W * (5 * l1Dist a0 a1 D M) = 5 * (W * l1Dist a0 a1 D M) := by ac_rfl
      have hmul : W * (9 * D ^ M) ≤ W * (5 * l1Dist a0 a1 D M) := by rw [hL, hR]; exact hl1_w
      by_cases hle : 9 * D ^ M ≤ 5 * l1Dist a0 a1 D M
      · exact hle
      · have hgt : 5 * l1Dist a0 a1 D M < 9 * D ^ M := by omega
        have hlt := Int.mul_lt_mul_of_pos_left hgt hW
        omega
    have hl1_nn : 0 ≤ l1Dist a0 a1 D M := sumBits_nonneg_len_local M (fun _ _ => absInt_nonneg_local _)
    have hl1_sq_lb : (9 * D ^ M) * (9 * D ^ M) ≤ (5 * l1Dist a0 a1 D M) * (5 * l1Dist a0 a1 D M) := by
      have ha : (9 * D ^ M) * (9 * D ^ M) ≤ (9 * D ^ M) * (5 * l1Dist a0 a1 D M) :=
        Int.mul_le_mul_of_nonneg_left hl1_lb (by omega)
      have hb : (9 * D ^ M) * (5 * l1Dist a0 a1 D M) ≤ (5 * l1Dist a0 a1 D M) * (5 * l1Dist a0 a1 D M) :=
        Int.mul_le_mul_of_nonneg_right hl1_lb (by omega)
      exact Int.le_trans ha hb
    have h81 : (9 * D ^ M) * (9 * D ^ M) = 81 * (D ^ M * D ^ M) := by
      have : (9 : Int) * 9 = 81 := by decide
      calc
        (9 * D ^ M) * (9 * D ^ M) = (9 * 9) * (D ^ M * D ^ M) := by ac_rfl
        _ = 81 * (D ^ M * D ^ M) := by rw [this]
    have h25 : (5 * l1Dist a0 a1 D M) * (5 * l1Dist a0 a1 D M) = 25 * (l1Dist a0 a1 D M * l1Dist a0 a1 D M) := by
      have : (5 : Int) * 5 = 25 := by decide
      calc
        (5 * l1Dist a0 a1 D M) * (5 * l1Dist a0 a1 D M)
            = (5 * 5) * (l1Dist a0 a1 D M * l1Dist a0 a1 D M) := by ac_rfl
        _ = 25 * (l1Dist a0 a1 D M * l1Dist a0 a1 D M) := by rw [this]
    have h75 : 25 * (l1Dist a0 a1 D M * l1Dist a0 a1 D M) ≤ 75 * (D ^ M * D ^ M) := by
      have hm := Int.mul_le_mul_of_nonneg_left hl1_sq_ub (by decide : (0 : Int) ≤ 25)
      have : 25 * (3 * (D ^ M * D ^ M)) = 75 * (D ^ M * D ^ M) := by
        have h253 : (25 : Int) * 3 = 75 := by decide
        calc
          25 * (3 * (D ^ M * D ^ M)) = (25 * 3) * (D ^ M * D ^ M) := by ac_rfl
          _ = 75 * (D ^ M * D ^ M) := by rw [h253]
      rw [this] at hm
      exact hm
    rw [h81, h25] at hl1_sq_lb
    omega

/--
  Adaptive Full-Transcript Distinct-Items Lower Bound at 95%/5% (Unlimited Repeats Per Item):
  Under the latent persistent-FP mixture (`0 < a_p < D`, `0 <= s <= D`, `0 <= B <= N`, `0 < N`,
  shared persistent repeat rate `0 <= u1 <= R`, arbitrary transient noise `0 <= u0 <= R`, `0 < R`),
  ANY adaptive full-transcript repeat strategy `strat : AdaptiveRepeatStrategy Q M 0`
  (regardless of repeat budget `Q`, adaptive early stopping, or full unaggregated repeat
  transcripts!) achieving clean FPR <= 5% and defective FNR <= 5% MUST inspect
    `3 * a_p * (D - a_p) * N^2 < 4 * M * B^2 * (s - a_p)^2`
  distinct items.
-/
theorem identity_aware_adaptive_distinct_items_lower_bound_95
    (N B a_p s D u0 u1 R : Int) (Q M : Nat) (strat : AdaptiveRepeatStrategy Q M 0)
    (hN : 0 < N) (hap0 : 0 < a_p) (hapD : a_p < D)
    (hu0 : 0 ≤ u0) (hu0R : u0 ≤ R) (hu1 : 0 ≤ u1) (hu1R : u1 ≤ R) (hR : 0 < R)
    (hFP : 20 * adaptFalsePosMass (N * a_p) (N * D) u0 u1 R strat ≤ R ^ Q * (N * D) ^ M)
    (hFN : 20 * adaptFalseNegMass (N * a_p + B * (s - a_p)) (N * D) u0 u1 R strat ≤
      R ^ Q * (N * D) ^ M) :
    3 * a_p * (D - a_p) * (N * N) < 4 * (M : Int) * (B * B) * ((s - a_p) * (s - a_p)) := by
  have h1 := noisy_two_sided_weighted_it_lower_bound_95
    (N * a_p) (N * a_p + B * (s - a_p)) (N * D) (R ^ Q) M
    (fun zs => adaptAcceptMass u0 u1 R zs strat)
    (Int.mul_pos hN hap0) (Int.mul_lt_mul_of_pos_left hapD hN)
    (int_pow_pos_local hR Q)
    (fun zs _ => adaptAcceptMass_bounds u0 u1 R zs hu0 hu0R hu1 hu1R strat)
    hFP hFN
  have hL : 3 * (N * a_p) * (N * D - N * a_p) = 3 * a_p * (D - a_p) * (N * N) := by
    rw [← Int.mul_sub]
    ac_rfl
  have hR' : 4 * (M : Int) * ((N * a_p + B * (s - a_p) - N * a_p) * (N * a_p + B * (s - a_p) - N * a_p)) =
      4 * (M : Int) * (B * B) * ((s - a_p) * (s - a_p)) := by
    have hsub : N * a_p + B * (s - a_p) - N * a_p = B * (s - a_p) := by omega
    rw [hsub]
    ac_rfl
  rw [hL, hR'] at h1
  exact h1

/--
  Adaptive Full-Transcript Total-Calls Lower Bound at 95%/5%:
  Since any strategy with total query budget `Q` can draw at most `M = Q` distinct items,
  EVERY adaptive full-transcript repeat strategy `strat : AdaptiveRepeatStrategy Q Q 0`
  clearing 95%/5% under persistent clean FP `0 < a_p < D` MUST obey
    `3 * a_p * (D - a_p) * N^2 < 4 * Q * B^2 * (s - a_p)^2`,
  i.e., `Q = Omega(alpha_p * (1 - alpha_p) / (eps^2 * (s/D - alpha_p)^2))`.
-/
theorem identity_aware_adaptive_total_calls_lower_bound_95
    (N B a_p s D u0 u1 R : Int) (Q : Nat) (strat : AdaptiveRepeatStrategy Q Q 0)
    (hN : 0 < N) (hap0 : 0 < a_p) (hapD : a_p < D)
    (hu0 : 0 ≤ u0) (hu0R : u0 ≤ R) (hu1 : 0 ≤ u1) (hu1R : u1 ≤ R) (hR : 0 < R)
    (hFP : 20 * adaptFalsePosMass (N * a_p) (N * D) u0 u1 R strat ≤ R ^ Q * (N * D) ^ Q)
    (hFN : 20 * adaptFalseNegMass (N * a_p + B * (s - a_p)) (N * D) u0 u1 R strat ≤
      R ^ Q * (N * D) ^ Q) :
    3 * a_p * (D - a_p) * (N * N) < 4 * (Q : Int) * (B * B) * ((s - a_p) * (s - a_p)) :=
  identity_aware_adaptive_distinct_items_lower_bound_95 N B a_p s D u0 u1 R Q Q strat
    hN hap0 hapD hu0 hu0R hu1 hu1R hR hFP hFN

/--
  Certified End-to-End Separation Against ALL Adaptive Full-Transcript Repeat Strategies:
  Under coverage (`D * N <= m_w * s_w * B`) and crossover
    `20 * c_w * m_w * B^2 * (s - a_p)^2 <= 3 * a_p * (D - a_p) * N^2`,
  constructive dual-witness auditing (`q_w = 5 * m_w`) simultaneously proves exact `0` FP,
  `>= 95%` detection (`<= 2^-5 < 5%` miss), AND strictly beats EVERY adaptive full-transcript
  95%/5% repeat strategy `strat : AdaptiveRepeatStrategy Q Q 0` (`c_w * (5 * m_w) < Q`).
-/
theorem identity_aware_adaptive_vs_witness_certified_95
    (N B a_p s D c_w s_w m_w Q : Nat) (u0 u1 R : Int)
    (strat : AdaptiveRepeatStrategy Q Q 0)
    (hB_pos : 0 < B) (hBN : B ≤ N) (hap_pos : 0 < a_p) (hapD : a_p < D)
    (hswD : s_w ≤ D) (hgap : a_p ≠ s) (hmw : 1 ≤ m_w)
    (hu0 : 0 ≤ u0) (hu0R : u0 ≤ R) (hu1 : 0 ≤ u1) (hu1R : u1 ≤ R) (hR : 0 < R)
    (hcov : D * N ≤ m_w * (s_w * B))
    (hFP : 20 * adaptFalsePosMass ((N : Int) * (a_p : Int)) ((N : Int) * (D : Int)) u0 u1 R strat ≤
      R ^ Q * ((N : Int) * (D : Int)) ^ Q)
    (hFN : 20 * adaptFalseNegMass ((N : Int) * (a_p : Int) + (B : Int) * ((s : Int) - (a_p : Int)))
      ((N : Int) * (D : Int)) u0 u1 R strat ≤ R ^ Q * ((N : Int) * (D : Int)) ^ Q)
    (h_cross : 20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) ≤
      3 * (a_p : Int) * ((D : Int) - (a_p : Int)) * ((N : Int) * (N : Int))) :
    JudgeAwareAudit.upper 0 (D : Int) (5 * m_w) 1 = 0 ∧
    (D * N - s_w * B) ^ (5 * m_w) * 2 ^ 5 ≤ (D * N) ^ (5 * m_w) ∧
    (c_w : Int) * ((5 * m_w : Nat) : Int) < (Q : Int) := by
  have hw := ChernoffAndWitness.witness_zero_fp_sublinear N B D s_w m_w 5 hBN hswD hmw hcov
  have hlb := identity_aware_adaptive_total_calls_lower_bound_95
    (N : Int) (B : Int) (a_p : Int) (s : Int) (D : Int) u0 u1 R Q strat
    (by omega) (by omega) (by omega) hu0 hu0R hu1 hu1R hR hFP hFN
  have hdiff_sq_pos : 0 < ((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)) := by
    by_cases hlt : (a_p : Int) < (s : Int)
    · exact Int.mul_pos (by omega) (by omega)
    · have hneg : 0 < -((s : Int) - (a_p : Int)) := by omega
      have hmul := Int.mul_pos hneg hneg
      rw [Int.neg_mul_neg] at hmul
      exact hmul
  have hL : (c_w : Int) * ((5 * m_w : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) =
      20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) := by
    have h5m : ((5 * m_w : Nat) : Int) = 5 * (m_w : Int) := by omega
    have h20 : (5 : Int) * 4 = 20 := by decide
    rw [h5m]
    calc
      (c_w : Int) * (5 * (m_w : Int)) *
          (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))))
          = (5 * 4) * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
              (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) := by ac_rfl
      _ = 20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
            (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) := by rw [h20]
  have hR' : 4 * (Q : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) =
      (Q : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) := by
    ac_rfl
  have htot : (c_w : Int) * ((5 * m_w : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) <
      (Q : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) := by
    rw [hL, ← hR']
    exact Int.lt_of_le_of_lt h_cross hlb
  have hsep : (c_w : Int) * ((5 * m_w : Nat) : Int) < (Q : Int) := by
    by_cases hlt : (c_w : Int) * ((5 * m_w : Nat) : Int) < (Q : Int)
    · exact hlt
    · have hge : (Q : Int) ≤ (c_w : Int) * ((5 * m_w : Nat) : Int) := by omega
      have hfac_nn : 0 ≤ 4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) :=
        Int.mul_nonneg (Int.mul_nonneg (by decide) (Int.mul_nonneg (by omega) (by omega))) (by omega)
      have hmul := Int.mul_le_mul_of_nonneg_right hge hfac_nn
      omega
  exact ⟨hw.1, hw.2, hsep⟩

/-- Concrete adaptive strategy (early-stopping 2-unanimity on 1 item):
    query item 0; if `true`, immediately re-query item 0 (`repeatItem 0`) and reject iff
    the second repeat is also `true`; if the first call is `false`, stop early (`false`). -/
def earlyStop2Unan : AdaptiveRepeatStrategy 2 1 0 :=
  .queryNew
    (.repeatItem ⟨0, by decide⟩ (.stop true) (.stop false))
    (.stop false)

/-- Witness 5 (Adaptive Semantics Exactness): `earlyStop2Unan` has exact unnormalized
    clean-fleet FP mass `a_p * u1^2 + (D - a_p) * u0^2` over `D * R^2`. -/
theorem witness_adaptive_repeat_exact_mass (a_p D u0 u1 R : Int) :
    adaptFalsePosMass a_p D u0 u1 R earlyStop2Unan =
      a_p * (u1 * u1) + (D - a_p) * (u0 * u0) := by
  dsimp [adaptFalsePosMass, earlyStop2Unan, sumBits, pmf, adaptAcceptMass]
  simp only [Int.pow_zero, Int.mul_one, Int.mul_zero, Int.add_zero]

/-- Witness 6 (Adaptive Full-Transcript Certified Separation):
    At `eps=1%` (`N=10000, B=100`), persistent clean FP `a_p=25%`, `s=100%`, deterministic
    persistent repeat rate `u1=100, R=100`, arbitrary transient noise `u0=10`, certified
    witness auditing (`s_w=100%, c_w=2, m_w=100 -> 1,000` cost units) strictly beats
    EVERY adaptive full-transcript 95%/5% repeat strategy (`2 * 500 < Q`). -/
theorem witness_adaptive_vs_certified_95 (Q : Nat) (strat : AdaptiveRepeatStrategy Q Q 0)
    (hFP : 20 * adaptFalsePosMass ((10000 : Int) * 25) ((10000 : Int) * 100) 10 100 100 strat ≤
      (100 : Int) ^ Q * ((10000 : Int) * 100) ^ Q)
    (hFN : 20 * adaptFalseNegMass ((10000 : Int) * 25 + (100 : Int) * (100 - 25))
      ((10000 : Int) * 100) 10 100 100 strat ≤
      (100 : Int) ^ Q * ((10000 : Int) * 100) ^ Q) :
    JudgeAwareAudit.upper 0 100 (5 * 100) 1 = 0 ∧
    (100 * 10000 - 100 * 100) ^ (5 * 100) * 2 ^ 5 ≤ (100 * 10000) ^ (5 * 100) ∧
    (2 : Int) * ((5 * 100 : Nat) : Int) < (Q : Int) :=
  identity_aware_adaptive_vs_witness_certified_95 10000 100 25 100 100 2 100 100 Q 10 100 100 strat
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
    hFP hFN (by decide)

/-!
  Section 6: Randomized Adaptive Mixtures & Infinite-Repeat / Non-i.i.d. Latent-Type Oracle Lower Bound.

  Closes two remaining theoretical scope questions:
    1. Policy randomization: ANY finite randomized mixture over adaptive full-transcript repeat
       strategies (`List (Int × AdaptiveRepeatStrategy Q M 0)`) obeys the exact same `Omega(1/eps^2)`
       distinct-item and total-call lower bounds (`identity_aware_randomized_adaptive_*`).
    2. Arbitrary non-i.i.d. / stateful per-item repeat laws & unbounded repeats per item (`r = ∞`):
       by data processing, even an oracle revealing each queried item's exact latent type `z_i`
       for free (strictly dominating ANY stateful or infinite-repeat transcript on those `M` items)
       still requires `3 * a_p * (D - a_p) * N^2 < 4 * M * B^2 * (s - a_p)^2` distinct items
       (`identity_aware_unbounded_repeats_oracle_lower_bound_95`) and is strictly beaten by
       `alpha_cert = 0` dual-witness auditing (`identity_aware_unbounded_repeats_vs_witness_certified_95`).
-/

/-- Total non-negative mixture weight over a finite list of randomized adaptive strategies. -/
def mixWeight {Q M : Nat} : List (Int × AdaptiveRepeatStrategy Q M 0) → Int
  | [] => 0
  | (w, _) :: tl => w + mixWeight tl

/-- Exact conditional alarm mass of a finite randomized mixture over adaptive full-transcript
    repeat strategies given latent item types `zs`, scaled by `mixWeight mix * R^Q`. -/
def mixAcceptMass (u0 u1 R : Int) (zs : List Bool) {Q M : Nat} :
    List (Int × AdaptiveRepeatStrategy Q M 0) → Int
  | [] => 0
  | (w, s) :: tl => w * adaptAcceptMass u0 u1 R zs s + mixAcceptMass u0 u1 R zs tl

/-- Unnormalized clean-fleet false-positive mass of a randomized adaptive mixture. -/
def mixFalsePosMass (a0 D u0 u1 R : Int) {Q M : Nat}
    (mix : List (Int × AdaptiveRepeatStrategy Q M 0)) : Int :=
  sumBits M (fun zs => pmf a0 D zs * mixAcceptMass u0 u1 R zs mix)

/-- Unnormalized defective-fleet false-negative mass of a randomized adaptive mixture. -/
def mixFalseNegMass (a1 D u0 u1 R : Int) {Q M : Nat}
    (mix : List (Int × AdaptiveRepeatStrategy Q M 0)) : Int :=
  sumBits M (fun zs => pmf a1 D zs * (mixWeight mix * R ^ Q - mixAcceptMass u0 u1 R zs mix))

/-- Conditional alarm mass of every non-negative randomized adaptive mixture lies in
    `[0, mixWeight mix * R^Q]`. -/
theorem mixAcceptMass_bounds (u0 u1 R : Int) (zs : List Bool) {Q M : Nat}
    (hu0 : 0 ≤ u0) (hu0R : u0 ≤ R) (hu1 : 0 ≤ u1) (hu1R : u1 ≤ R)
    (mix : List (Int × AdaptiveRepeatStrategy Q M 0))
    (hw : ∀ p ∈ mix, 0 ≤ p.1) :
    0 ≤ mixAcceptMass u0 u1 R zs mix ∧ mixAcceptMass u0 u1 R zs mix ≤ mixWeight mix * R ^ Q := by
  induction mix with
  | nil =>
    simp [mixAcceptMass, mixWeight]
  | cons hd tl ih =>
    rcases hd with ⟨w, s⟩
    have hw_hd : 0 ≤ w := hw (w, s) (by simp)
    have hw_tl : ∀ p ∈ tl, 0 ≤ p.1 := fun p hp => hw p (by simp [hp])
    have htl := ih hw_tl
    have hs := adaptAcceptMass_bounds u0 u1 R zs hu0 hu0R hu1 hu1R s
    simp only [mixAcceptMass, mixWeight]
    have h1 : 0 ≤ w * adaptAcceptMass u0 u1 R zs s := Int.mul_nonneg hw_hd hs.1
    have h2 : w * adaptAcceptMass u0 u1 R zs s ≤ w * R ^ Q :=
      Int.mul_le_mul_of_nonneg_left hs.2 hw_hd
    have hdist : (w + mixWeight tl) * R ^ Q = w * R ^ Q + mixWeight tl * R ^ Q :=
      Int.add_mul w (mixWeight tl) (R ^ Q)
    rw [hdist]
    exact ⟨by omega, by omega⟩

/--
  Randomized Adaptive Full-Transcript Distinct-Items Lower Bound at 95%/5%:
  Every finite randomized mixture over adaptive full-transcript repeat strategies
  (`AdaptiveRepeatStrategy Q M 0`) clearing 95%/5% under persistent clean FP `0 < a_p < D`
  must inspect `3 * a_p * (D - a_p) * N^2 < 4 * M * B^2 * (s - a_p)^2` distinct items.
-/
theorem identity_aware_randomized_adaptive_distinct_items_lower_bound_95
    (N B a_p s D u0 u1 R : Int) (Q M : Nat)
    (mix : List (Int × AdaptiveRepeatStrategy Q M 0))
    (hN : 0 < N) (hap0 : 0 < a_p) (hapD : a_p < D)
    (hu0 : 0 ≤ u0) (hu0R : u0 ≤ R) (hu1 : 0 ≤ u1) (hu1R : u1 ≤ R) (hR : 0 < R)
    (hw_nn : ∀ p ∈ mix, 0 ≤ p.1) (hw_pos : 0 < mixWeight mix)
    (hFP : 20 * mixFalsePosMass (N * a_p) (N * D) u0 u1 R mix ≤
      (mixWeight mix * R ^ Q) * (N * D) ^ M)
    (hFN : 20 * mixFalseNegMass (N * a_p + B * (s - a_p)) (N * D) u0 u1 R mix ≤
      (mixWeight mix * R ^ Q) * (N * D) ^ M) :
    3 * a_p * (D - a_p) * (N * N) < 4 * (M : Int) * (B * B) * ((s - a_p) * (s - a_p)) := by
  have h1 := noisy_two_sided_weighted_it_lower_bound_95
    (N * a_p) (N * a_p + B * (s - a_p)) (N * D) (mixWeight mix * R ^ Q) M
    (fun zs => mixAcceptMass u0 u1 R zs mix)
    (Int.mul_pos hN hap0) (Int.mul_lt_mul_of_pos_left hapD hN)
    (Int.mul_pos hw_pos (int_pow_pos_local hR Q))
    (fun zs _ => mixAcceptMass_bounds u0 u1 R zs hu0 hu0R hu1 hu1R mix hw_nn)
    hFP hFN
  have hL : 3 * (N * a_p) * (N * D - N * a_p) = 3 * a_p * (D - a_p) * (N * N) := by
    rw [← Int.mul_sub]
    ac_rfl
  have hR' : 4 * (M : Int) * ((N * a_p + B * (s - a_p) - N * a_p) * (N * a_p + B * (s - a_p) - N * a_p)) =
      4 * (M : Int) * (B * B) * ((s - a_p) * (s - a_p)) := by
    have hsub : N * a_p + B * (s - a_p) - N * a_p = B * (s - a_p) := by omega
    rw [hsub]
    ac_rfl
  rw [hL, hR'] at h1
  exact h1

/--
  Randomized Adaptive Full-Transcript Total-Calls Lower Bound at 95%/5%:
  Specializing `M = Q` proves every randomized adaptive full-transcript repeat strategy
  clearing 95%/5% obeys `3 * a_p * (D - a_p) * N^2 < 4 * Q * B^2 * (s - a_p)^2`.
-/
theorem identity_aware_randomized_adaptive_total_calls_lower_bound_95
    (N B a_p s D u0 u1 R : Int) (Q : Nat)
    (mix : List (Int × AdaptiveRepeatStrategy Q Q 0))
    (hN : 0 < N) (hap0 : 0 < a_p) (hapD : a_p < D)
    (hu0 : 0 ≤ u0) (hu0R : u0 ≤ R) (hu1 : 0 ≤ u1) (hu1R : u1 ≤ R) (hR : 0 < R)
    (hw_nn : ∀ p ∈ mix, 0 ≤ p.1) (hw_pos : 0 < mixWeight mix)
    (hFP : 20 * mixFalsePosMass (N * a_p) (N * D) u0 u1 R mix ≤
      (mixWeight mix * R ^ Q) * (N * D) ^ Q)
    (hFN : 20 * mixFalseNegMass (N * a_p + B * (s - a_p)) (N * D) u0 u1 R mix ≤
      (mixWeight mix * R ^ Q) * (N * D) ^ Q) :
    3 * a_p * (D - a_p) * (N * N) < 4 * (Q : Int) * (B * B) * ((s - a_p) * (s - a_p)) :=
  identity_aware_randomized_adaptive_distinct_items_lower_bound_95 N B a_p s D u0 u1 R Q Q mix
    hN hap0 hapD hu0 hu0R hu1 hu1R hR hw_nn hw_pos hFP hFN

/--
  Unbounded-Repeats / Arbitrary Non-i.i.d. Latent-Type Oracle Lower Bound at 95%/5%:
  Even if per-item repeat responses follow ANY arbitrary non-i.i.d. or stateful conditional
  law `P(· | z_i)` AND an oracle reveals each drawn item's exact latent type `z_i` for free
  (equivalent to `r = ∞` repeats per item!), EVERY randomized decision rule `f : List Bool -> Int`
  (`0 <= f zs <= W`, `0 < W`) over `M` fresh i.i.d. items clearing 95%/5% obeys
    `3 * a_p * (D - a_p) * N^2 < 4 * M * B^2 * (s - a_p)^2`.
-/
theorem identity_aware_unbounded_repeats_oracle_lower_bound_95
    (N B a_p s D W : Int) (M : Nat) (f : List Bool → Int)
    (hN : 0 < N) (hap0 : 0 < a_p) (hapD : a_p < D) (hW : 0 < W)
    (hf : ∀ zs, zs.length = M → 0 ≤ f zs ∧ f zs ≤ W)
    (hFP : 20 * sumBits M (fun zs => pmf (N * a_p) (N * D) zs * f zs) ≤ W * (N * D) ^ M)
    (hFN : 20 * sumBits M (fun zs => pmf (N * a_p + B * (s - a_p)) (N * D) zs * (W - f zs)) ≤
      W * (N * D) ^ M) :
    3 * a_p * (D - a_p) * (N * N) < 4 * (M : Int) * (B * B) * ((s - a_p) * (s - a_p)) := by
  have h1 := noisy_two_sided_weighted_it_lower_bound_95
    (N * a_p) (N * a_p + B * (s - a_p)) (N * D) W M f
    (Int.mul_pos hN hap0) (Int.mul_lt_mul_of_pos_left hapD hN) hW hf hFP hFN
  have hL : 3 * (N * a_p) * (N * D - N * a_p) = 3 * a_p * (D - a_p) * (N * N) := by
    rw [← Int.mul_sub]
    ac_rfl
  have hR' : 4 * (M : Int) * ((N * a_p + B * (s - a_p) - N * a_p) * (N * a_p + B * (s - a_p) - N * a_p)) =
      4 * (M : Int) * (B * B) * ((s - a_p) * (s - a_p)) := by
    have hsub : N * a_p + B * (s - a_p) - N * a_p = B * (s - a_p) := by omega
    rw [hsub]
    ac_rfl
  rw [hL, hR'] at h1
  exact h1

/--
  Certified Separation Against Unbounded-Repeat / Infinite-Repeat Oracle Auditors:
  Under coverage (`D * N <= m_w * s_w * B`) and crossover
    `20 * c_w * m_w * B^2 * (s - a_p)^2 <= 3 * a_p * (D - a_p) * N^2`,
  constructive dual-witness auditing (`5 * m_w`) simultaneously proves exact `0` FP,
  `>= 95%` detection, AND strictly beats EVERY randomized 95%/5% auditor inspecting `M`
  distinct items even with an infinite-repeat latent-type oracle (`c_w * (5 * m_w) < M`).
-/
theorem identity_aware_unbounded_repeats_vs_witness_certified_95
    (N B a_p s D c_w s_w m_w M : Nat) (W : Int) (f : List Bool → Int)
    (hB_pos : 0 < B) (hBN : B ≤ N) (hap_pos : 0 < a_p) (hapD : a_p < D)
    (hswD : s_w ≤ D) (hgap : a_p ≠ s) (hmw : 1 ≤ m_w) (hW : 0 < W)
    (hf : ∀ zs, zs.length = M → 0 ≤ f zs ∧ f zs ≤ W)
    (hcov : D * N ≤ m_w * (s_w * B))
    (hFP : 20 * sumBits M (fun zs => pmf ((N : Int) * (a_p : Int)) ((N : Int) * (D : Int)) zs * f zs) ≤
      W * ((N : Int) * (D : Int)) ^ M)
    (hFN : 20 * sumBits M (fun zs => pmf ((N : Int) * (a_p : Int) + (B : Int) * ((s : Int) - (a_p : Int)))
      ((N : Int) * (D : Int)) zs * (W - f zs)) ≤ W * ((N : Int) * (D : Int)) ^ M)
    (h_cross : 20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) ≤
      3 * (a_p : Int) * ((D : Int) - (a_p : Int)) * ((N : Int) * (N : Int))) :
    JudgeAwareAudit.upper 0 (D : Int) (5 * m_w) 1 = 0 ∧
    (D * N - s_w * B) ^ (5 * m_w) * 2 ^ 5 ≤ (D * N) ^ (5 * m_w) ∧
    (c_w : Int) * ((5 * m_w : Nat) : Int) < (M : Int) := by
  have hw := ChernoffAndWitness.witness_zero_fp_sublinear N B D s_w m_w 5 hBN hswD hmw hcov
  have hlb := identity_aware_unbounded_repeats_oracle_lower_bound_95
    (N : Int) (B : Int) (a_p : Int) (s : Int) (D : Int) W M f
    (by omega) (by omega) (by omega) hW hf hFP hFN
  have hdiff_sq_pos : 0 < ((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)) := by
    by_cases hlt : (a_p : Int) < (s : Int)
    · exact Int.mul_pos (by omega) (by omega)
    · have hneg : 0 < -((s : Int) - (a_p : Int)) := by omega
      have hmul := Int.mul_pos hneg hneg
      rw [Int.neg_mul_neg] at hmul
      exact hmul
  have hL : (c_w : Int) * ((5 * m_w : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) =
      20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) := by
    have h5m : ((5 * m_w : Nat) : Int) = 5 * (m_w : Int) := by omega
    have h20 : (5 : Int) * 4 = 20 := by decide
    rw [h5m]
    calc
      (c_w : Int) * (5 * (m_w : Int)) *
          (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))))
          = (5 * 4) * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
              (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) := by ac_rfl
      _ = 20 * (c_w : Int) * (m_w : Int) * ((B : Int) * (B : Int)) *
            (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) := by rw [h20]
  have hR' : 4 * (M : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) =
      (M : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) := by
    ac_rfl
  have htot : (c_w : Int) * ((5 * m_w : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) <
      (M : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int)))) := by
    rw [hL, ← hR']
    exact Int.lt_of_le_of_lt h_cross hlb
  have hsep : (c_w : Int) * ((5 * m_w : Nat) : Int) < (M : Int) := by
    by_cases hlt : (c_w : Int) * ((5 * m_w : Nat) : Int) < (M : Int)
    · exact hlt
    · have hge : (M : Int) ≤ (c_w : Int) * ((5 * m_w : Nat) : Int) := by omega
      have hfac_nn : 0 ≤ 4 * ((B : Int) * (B : Int)) * (((s : Int) - (a_p : Int)) * ((s : Int) - (a_p : Int))) :=
        Int.mul_nonneg (Int.mul_nonneg (by decide) (Int.mul_nonneg (by omega) (by omega))) (by omega)
      have hmul := Int.mul_le_mul_of_nonneg_right hge hfac_nn
      omega
  exact ⟨hw.1, hw.2, hsep⟩

/-- Witness 7 (Infinite-Repeat / Randomized Oracle Certified Separation):
    At `eps=1%` (`N=10000, B=100`), persistent clean FP `a_p=25%`, `s=100%`, certified
    witness auditing (`s_w=100%, c_w=2, m_w=100 -> 1,000` cost units) strictly beats EVERY
    randomized 95%/5% auditor inspecting `M` distinct items even with an infinite-repeat
    latent-type oracle (`2 * 500 < M`). -/
theorem witness_unbounded_repeats_vs_certified_95 (M : Nat) (W : Int) (f : List Bool → Int)
    (hW : 0 < W) (hf : ∀ zs, zs.length = M → 0 ≤ f zs ∧ f zs ≤ W)
    (hFP : 20 * sumBits M (fun zs => pmf ((10000 : Int) * 25) ((10000 : Int) * 100) zs * f zs) ≤
      W * ((10000 : Int) * 100) ^ M)
    (hFN : 20 * sumBits M (fun zs => pmf ((10000 : Int) * 25 + (100 : Int) * (100 - 25))
      ((10000 : Int) * 100) zs * (W - f zs)) ≤ W * ((10000 : Int) * 100) ^ M) :
    JudgeAwareAudit.upper 0 100 (5 * 100) 1 = 0 ∧
    (100 * 10000 - 100 * 100) ^ (5 * 100) * 2 ^ 5 ≤ (100 * 10000) ^ (5 * 100) ∧
    (2 : Int) * ((5 * 100 : Nat) : Int) < (M : Int) :=
  identity_aware_unbounded_repeats_vs_witness_certified_95 10000 100 25 100 100 2 100 100 M W f
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) hW hf
    (by decide) hFP hFN (by decide)

end SublinearOversight.IdentityAwareLimits
