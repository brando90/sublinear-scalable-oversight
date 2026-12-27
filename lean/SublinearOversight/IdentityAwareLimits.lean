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
    3. Persistent-FP Information-Theoretic Lower Bound & Certified Witness Separation
       (`identity_aware_persistent_le_cam_lower_bound_95`,
        `identity_aware_persistent_repeat_penalty`,
        `identity_aware_persistent_vs_witness_certified_95`): proves every 95%/5%
       fixed-`r` binary-aggregated i.i.d. fleet rule `T : {0,1}^m -> {0,1}` with
       `0 < a_eff < D` obeys `q_tot = r * m = Omega(r / eps^2)`, strictly beaten by
       `alpha_cert = 0` dual-witness auditing under coverage (`D*N <= m_w*s_w*B`) and
       crossover (`20*c_w*m_w*B^2*(s_eff - a_eff)^2 <= 3*r*a_eff*(D - a_eff)*N^2`).
    4. Four concrete numeric/certified witnesses.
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

/-- When `20 * m * a0^r <= D^r` (i.e. `r = O(log(m))`), independent `r`-unanimity over `m`
    items satisfies the exact `<= 5%` clean-fleet false-alarm gate. -/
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

end SublinearOversight.IdentityAwareLimits
