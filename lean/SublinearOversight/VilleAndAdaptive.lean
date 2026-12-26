import SublinearOversight.InformationLowerBound

/-!
  SublinearOversight.VilleAndAdaptive

  Machine-checked adaptive/sequential, multi-probe, and identity-aware oversight bounds
  in pure Lean 4 integer arithmetic (zero external libraries, standard axioms only):
    1. Ville's maximal optional-stopping inequality over all 2^q binary sample paths
       (`stoppedRejectMass_nonneg`, `stoppedRejectMass_eq_sumBits`,
        `ville_maximal_supermartingale`, `ville_anytime_crossing_bound`)
    2. Rational Kelly-betting supermartingale closure and E_t >= 40 anytime-valid
       false-alarm guarantee (`betting_wealth_supermartingale`,
        `betting_evalue_anytime_40`) plus positive drift breakdown under shift
       (`shift_breaks_supermartingale_drift`)
    3. Multi-probe certified witness amplification vs. unverified scalar OR blowup
       (`multiprobe_witness_zero_fp`, `multiprobe_miss_contraction`,
        `multiprobe_unverified_fp_blowup`)
    4. Identity-aware r-repeat per-item census vs. certified witness crossover
       (`identity_aware_repeat_vs_witness_crossover`)
    5. Four unconditional concrete numeric/certified witnesses.
-/

namespace SublinearOversight.VilleAndAdaptive

open SublinearOversight
open SublinearOversight.InformationLowerBound

/-- Recursive unnormalized rejection mass of an optional stopping rule `stopNow`
    over remaining horizon `h` starting from prefix history `hist`. -/
def stoppedRejectMass (a0 D : Int) (stopNow : List Bool → Bool) : Nat → List Bool → Int
  | 0, hist => if stopNow hist then 1 else 0
  | h + 1, hist =>
    if stopNow hist then D ^ (h + 1)
    else a0 * stoppedRejectMass a0 D stopNow h (true :: hist) +
         (D - a0) * stoppedRejectMass a0 D stopNow h (false :: hist)

/-- True iff `stopNow` fires at `hist` or at any prefix along suffix `rest`. -/
def everCrossedFrom (stopNow : List Bool → Bool) : List Bool → List Bool → Bool
  | hist, [] => stopNow hist
  | hist, b :: rest => stopNow hist || everCrossedFrom stopNow (b :: hist) rest

/-- Exact unnormalized probability mass over all `2^q` paths of length `q`
    that trigger `stopNow` at any stopping time `0 <= t <= q`. -/
def anytimePathMass (a0 D : Int) (stopNow : List Bool → Bool) (q : Nat) : Int :=
  sumBits q (fun xs => if everCrossedFrom stopNow [] xs then pmf a0 D xs else 0)

/-- Multiplicative betting wealth numerator `mT^(#true) * mF^(#false)`. -/
def wealthProd (mT mF : Int) : List Bool → Int
  | [] => 1
  | true :: xs => mT * wealthProd mT mF xs
  | false :: xs => mF * wealthProd mT mF xs

/-- Scaled integer wealth at prefix `hist` for horizon `q` with rational step denominator `S`. -/
def scaledWealth (mT mF S : Int) (q : Nat) (hist : List Bool) : Int :=
  wealthProd mT mF hist * S ^ (q - hist.length)

/-- Cleared-denominator per-item miss probability product `prod_j (D - s_j)` over probes. -/
def probeMissProd (D : Int) : List Int → Int
  | [] => 1
  | s :: ss => (D - s) * probeMissProd D ss

/-- Denominator `D^(ss.length)` matching `probeMissProd`. -/
def powList (D : Int) : List Int → Int
  | [] => 1
  | _ :: ss => D * powList D ss

/-! Private algebraic helpers. -/

private theorem int_pow_nonneg {x : Int} (hx : 0 ≤ x) (n : Nat) : 0 ≤ x ^ n := by
  induction n with
  | zero => simp
  | succ k ih =>
    rw [Int.pow_succ]
    exact Int.mul_nonneg ih hx

private theorem int_pow_pos {x : Int} (hx : 0 < x) (n : Nat) : 0 < x ^ n := by
  induction n with
  | zero => simp
  | succ k ih =>
    rw [Int.pow_succ]
    exact Int.mul_pos ih hx

private theorem sumBits_mul_const_local (q : Nat) (c : Int) (f : List Bool → Int) :
    sumBits q (fun xs => c * f xs) = c * sumBits q f := by
  induction q generalizing f with
  | zero => simp [sumBits]
  | succ n ih =>
    simp only [sumBits]
    rw [ih (fun xs => f (true :: xs)), ih (fun xs => f (false :: xs)), Int.mul_add]

private theorem sumBits_congr_local (q : Nat) {f g : List Bool → Int}
    (h : ∀ xs, f xs = g xs) :
    sumBits q f = sumBits q g := by
  induction q generalizing f g with
  | zero => simp [sumBits, h []]
  | succ n ih =>
    simp only [sumBits]
    rw [ih (fun xs => h (true :: xs)), ih (fun xs => h (false :: xs))]

private theorem everCrossedFrom_of_stop_true (stopNow : List Bool → Bool)
    (hist rest : List Bool) (hs : stopNow hist = true) :
    everCrossedFrom stopNow hist rest = true := by
  cases rest with
  | nil => simp [everCrossedFrom, hs]
  | cons b tl => simp [everCrossedFrom, hs]

private theorem wealthProd_nonneg {mT mF : Int} (hmT : 0 ≤ mT) (hmF : 0 ≤ mF)
    (hist : List Bool) : 0 ≤ wealthProd mT mF hist := by
  induction hist with
  | nil => simp [wealthProd]
  | cons b tl ih =>
    cases b with
    | true => exact Int.mul_nonneg hmT ih
    | false => exact Int.mul_nonneg hmF ih

/-! Section 1: Ville's Maximal Optional-Stopping Inequality on Binary Sample-Path Trees. -/

/-- Recursive stopped rejection mass is always nonnegative for `0 <= a0 <= D`. -/
theorem stoppedRejectMass_nonneg (a0 D : Int) (stopNow : List Bool → Bool)
    (h : Nat) (hist : List Bool) (ha0 : 0 ≤ a0) (ha0D : a0 ≤ D) :
    0 ≤ stoppedRejectMass a0 D stopNow h hist := by
  induction h generalizing hist with
  | zero =>
    simp only [stoppedRejectMass]
    split <;> omega
  | succ n ih =>
    simp only [stoppedRejectMass]
    split
    · exact int_pow_nonneg (by omega) (n + 1)
    · have h1 := Int.mul_nonneg ha0 (ih (true :: hist))
      have h2 := Int.mul_nonneg (by omega : 0 ≤ D - a0) (ih (false :: hist))
      omega

/-- Exact identity: `stoppedRejectMass` equals the full `sumBits` probability mass
    over all `2^h` sample paths that cross `stopNow` at any time `0 <= t <= h`. -/
theorem stoppedRejectMass_eq_sumBits (a0 D : Int) (stopNow : List Bool → Bool)
    (h : Nat) (hist : List Bool) :
    stoppedRejectMass a0 D stopNow h hist =
      sumBits h (fun xs => if everCrossedFrom stopNow hist xs then pmf a0 D xs else 0) := by
  induction h generalizing hist with
  | zero =>
    simp [stoppedRejectMass, sumBits, everCrossedFrom, pmf]
    rfl
  | succ n ih =>
    by_cases hs : stopNow hist = true
    · simp only [stoppedRejectMass, hs, ↓reduceIte]
      have hcongr : sumBits (n + 1)
          (fun xs => if everCrossedFrom stopNow hist xs then pmf a0 D xs else 0) =
          sumBits (n + 1) (pmf a0 D) := by
        apply sumBits_congr_local
        intro xs
        rw [everCrossedFrom_of_stop_true stopNow hist xs hs]
        simp
      rw [hcongr, sumBits_pmf]
    · have hsf : stopNow hist = false := by
        cases hval : stopNow hist with
        | true => exact absurd hval hs
        | false => rfl
      simp only [stoppedRejectMass, hsf, Bool.false_eq_true, ↓reduceIte, sumBits, pmf,
        everCrossedFrom, Bool.false_or]
      rw [ih (true :: hist), ih (false :: hist)]
      have hT : sumBits n (fun xs =>
          if everCrossedFrom stopNow (true :: hist) xs then a0 * pmf a0 D xs else 0) =
          a0 * sumBits n (fun xs =>
          if everCrossedFrom stopNow (true :: hist) xs then pmf a0 D xs else 0) := by
        rw [← sumBits_mul_const_local]
        apply sumBits_congr_local
        intro xs
        split <;> simp
      have hF : sumBits n (fun xs =>
          if everCrossedFrom stopNow (false :: hist) xs then (D - a0) * pmf a0 D xs else 0) =
          (D - a0) * sumBits n (fun xs =>
          if everCrossedFrom stopNow (false :: hist) xs then pmf a0 D xs else 0) := by
        rw [← sumBits_mul_const_local]
        apply sumBits_congr_local
        intro xs
        split <;> simp
      rw [hT, hF]

/--
  Ville's Maximal Inequality for Nonnegative Supermartingales on Binary Stopping Trees:
  For any nonnegative wealth process `W : List Bool -> Int` satisfying the cleared-denominator
  supermartingale step inequality `a0 * W(true::hist) + (D - a0) * W(false::hist) <= D * W(hist)`
  and any stopping rule `stopNow` that only stops when `Lambda <= W(hist)`,
    `Lambda * stoppedRejectMass(a0, D, stopNow, h, hist) <= W(hist) * D^h`.
-/
theorem ville_maximal_supermartingale (a0 D Lambda : Int)
    (W : List Bool → Int) (stopNow : List Bool → Bool)
    (h : Nat) (hist : List Bool)
    (ha0 : 0 ≤ a0) (ha0D : a0 ≤ D) (_hLam : 0 ≤ Lambda)
    (hW_nonneg : ∀ xs, 0 ≤ W xs)
    (hStop : ∀ xs, stopNow xs = true → Lambda ≤ W xs)
    (hSuper : ∀ xs, xs.length < h + hist.length →
      a0 * W (true :: xs) + (D - a0) * W (false :: xs) ≤ D * W xs) :
    Lambda * stoppedRejectMass a0 D stopNow h hist ≤ W hist * D ^ h := by
  induction h generalizing hist with
  | zero =>
    simp only [stoppedRejectMass, Int.pow_zero, Int.mul_one]
    by_cases hs : stopNow hist = true
    · simp only [hs, ↓reduceIte, Int.mul_one]
      exact hStop hist hs
    · have hsf : stopNow hist = false := by
        cases hval : stopNow hist with
        | true => exact absurd hval hs
        | false => rfl
      simp only [hsf, Bool.false_eq_true, ↓reduceIte, Int.mul_zero]
      exact hW_nonneg hist
  | succ n ih =>
    by_cases hs : stopNow hist = true
    · simp only [stoppedRejectMass, hs, ↓reduceIte]
      exact Int.mul_le_mul_of_nonneg_right (hStop hist hs) (int_pow_nonneg (by omega) (n + 1))
    · have hsf : stopNow hist = false := by
        cases hval : stopNow hist with
        | true => exact absurd hval hs
        | false => rfl
      simp only [stoppedRejectMass, hsf, Bool.false_eq_true, ↓reduceIte]
      have ihT := ih (true :: hist) (fun xs hlen => hSuper xs (by simp only [List.length_cons] at hlen; omega))
      have ihF := ih (false :: hist) (fun xs hlen => hSuper xs (by simp only [List.length_cons] at hlen; omega))
      have hMulT := Int.mul_le_mul_of_nonneg_left ihT ha0
      have hMulF := Int.mul_le_mul_of_nonneg_left ihF (by omega : 0 ≤ D - a0)
      have hStep := hSuper hist (by omega)
      have hStepD := Int.mul_le_mul_of_nonneg_right hStep (int_pow_nonneg (by omega : 0 ≤ D) n)
      have hL : Lambda * (a0 * stoppedRejectMass a0 D stopNow n (true :: hist) +
          (D - a0) * stoppedRejectMass a0 D stopNow n (false :: hist)) =
          a0 * (Lambda * stoppedRejectMass a0 D stopNow n (true :: hist)) +
          (D - a0) * (Lambda * stoppedRejectMass a0 D stopNow n (false :: hist)) := by
        rw [Int.mul_add]
        have e1 : Lambda * (a0 * stoppedRejectMass a0 D stopNow n (true :: hist)) =
            a0 * (Lambda * stoppedRejectMass a0 D stopNow n (true :: hist)) := by ac_rfl
        have e2 : Lambda * ((D - a0) * stoppedRejectMass a0 D stopNow n (false :: hist)) =
            (D - a0) * (Lambda * stoppedRejectMass a0 D stopNow n (false :: hist)) := by ac_rfl
        rw [e1, e2]
      have hM : a0 * (W (true :: hist) * D ^ n) + (D - a0) * (W (false :: hist) * D ^ n) =
          (a0 * W (true :: hist) + (D - a0) * W (false :: hist)) * D ^ n := by
        rw [Int.add_mul, Int.mul_assoc, Int.mul_assoc]
      have hR : D * W hist * D ^ n = W hist * D ^ (n + 1) := by
        rw [Int.pow_succ]
        ac_rfl
      rw [hL]
      calc
        a0 * (Lambda * stoppedRejectMass a0 D stopNow n (true :: hist)) +
            (D - a0) * (Lambda * stoppedRejectMass a0 D stopNow n (false :: hist))
            ≤ a0 * (W (true :: hist) * D ^ n) + (D - a0) * (W (false :: hist) * D ^ n) := by omega
        _ = (a0 * W (true :: hist) + (D - a0) * W (false :: hist)) * D ^ n := hM
        _ ≤ D * W hist * D ^ n := hStepD
        _ = W hist * D ^ (n + 1) := hR

/-- Anytime-valid crossing probability bound over all `2^q` full transcripts starting from `[]`. -/
theorem ville_anytime_crossing_bound (a0 D Lambda : Int)
    (W : List Bool → Int) (q : Nat)
    (ha0 : 0 ≤ a0) (ha0D : a0 ≤ D) (hLam : 0 ≤ Lambda)
    (hW_nonneg : ∀ xs, 0 ≤ W xs)
    (hSuper : ∀ xs, xs.length < q →
      a0 * W (true :: xs) + (D - a0) * W (false :: xs) ≤ D * W xs) :
    Lambda * anytimePathMass a0 D (fun xs => decide (Lambda ≤ W xs)) q ≤ W [] * D ^ q := by
  unfold anytimePathMass
  rw [← stoppedRejectMass_eq_sumBits a0 D (fun xs => decide (Lambda ≤ W xs)) q []]
  exact ville_maximal_supermartingale a0 D Lambda W (fun xs => decide (Lambda ≤ W xs)) q []
    ha0 ha0D hLam hW_nonneg
    (fun xs hs => of_decide_eq_true hs)
    (fun xs hlen => hSuper xs (by simpa using hlen))

/-! Section 2: Rational Kelly-Betting Supermartingales & Shift Breakdown. -/

/-- Scaled rational Kelly betting process is nonnegative and satisfies the supermartingale
    step condition for every true clean rate `a0 <= a_hi`. -/
theorem betting_wealth_supermartingale (a0 a_hi D mT mF S : Int) (q : Nat) (hist : List Bool)
    (_ha0 : 0 ≤ a0) (ha0_hi : a0 ≤ a_hi) (_ha_hiD : a_hi ≤ D)
    (hmF : 0 ≤ mF) (hmFT : mF ≤ mT) (hS : 0 < S)
    (hCal : a_hi * mT + (D - a_hi) * mF ≤ D * S)
    (hlen : hist.length < q) :
    0 ≤ scaledWealth mT mF S q hist ∧
    a0 * scaledWealth mT mF S q (true :: hist) +
      (D - a0) * scaledWealth mT mF S q (false :: hist) ≤
      D * scaledWealth mT mF S q hist := by
  have hw_nn : 0 ≤ wealthProd mT mF hist := wealthProd_nonneg (by omega) hmF hist
  have hS_nn : 0 ≤ S := by omega
  constructor
  · exact Int.mul_nonneg hw_nn (int_pow_nonneg hS_nn _)
  · unfold scaledWealth
    simp only [wealthProd, List.length_cons]
    have hexp : q - hist.length = (q - (hist.length + 1)) + 1 := by omega
    rw [hexp, Int.pow_succ]
    have hdiff : (a0 * mT + (D - a0) * mF) ≤ a_hi * mT + (D - a_hi) * mF := by
      have h1 : (a_hi - a0) * (mT - mF) ≥ 0 := Int.mul_nonneg (by omega) (by omega)
      have hexp1 : (a_hi - a0) * (mT - mF) =
          (a_hi * mT + (D - a_hi) * mF) - (a0 * mT + (D - a0) * mF) := by
        rw [Int.sub_mul, Int.mul_sub, Int.mul_sub, Int.sub_mul, Int.sub_mul]
        omega
      omega
    have hstep : a0 * mT + (D - a0) * mF ≤ D * S := Int.le_trans hdiff hCal
    have hfac_nn : 0 ≤ wealthProd mT mF hist * S ^ (q - (hist.length + 1)) :=
      Int.mul_nonneg hw_nn (int_pow_nonneg hS_nn _)
    have hmul := Int.mul_le_mul_of_nonneg_right hstep hfac_nn
    have hL : a0 * (mT * wealthProd mT mF hist * S ^ (q - (hist.length + 1))) +
        (D - a0) * (mF * wealthProd mT mF hist * S ^ (q - (hist.length + 1))) =
        (a0 * mT + (D - a0) * mF) * (wealthProd mT mF hist * S ^ (q - (hist.length + 1))) := by
      rw [Int.add_mul]
      have e1 : a0 * (mT * wealthProd mT mF hist * S ^ (q - (hist.length + 1))) =
          a0 * mT * (wealthProd mT mF hist * S ^ (q - (hist.length + 1))) := by ac_rfl
      have e2 : (D - a0) * (mF * wealthProd mT mF hist * S ^ (q - (hist.length + 1))) =
          (D - a0) * mF * (wealthProd mT mF hist * S ^ (q - (hist.length + 1))) := by ac_rfl
      rw [e1, e2]
    have hR : D * S * (wealthProd mT mF hist * S ^ (q - (hist.length + 1))) =
        D * (wealthProd mT mF hist * (S ^ (q - (hist.length + 1)) * S)) := by
      ac_rfl
    rw [hL, ← hR]
    exact hmul

/-- Machine-checked E_t >= 40 anytime-valid false-alarm guarantee (<= 2.5% = 1/40)
    for Experiment 13's sequential betting e-value auditor at ANY horizon `q`. -/
theorem betting_evalue_anytime_40 (a0 a_hi D mT mF S : Int) (q : Nat)
    (ha0 : 0 ≤ a0) (ha0_hi : a0 ≤ a_hi) (ha_hiD : a_hi ≤ D)
    (hmF : 0 ≤ mF) (hmFT : mF ≤ mT) (hS : 0 < S)
    (hCal : a_hi * mT + (D - a_hi) * mF ≤ D * S) :
    40 * anytimePathMass a0 D
      (fun xs => decide (40 * S ^ q ≤ scaledWealth mT mF S q xs)) q ≤ D ^ q := by
  have hSq_pos : 0 < S ^ q := int_pow_pos hS q
  have hW_nn : ∀ xs, 0 ≤ scaledWealth mT mF S q xs := fun xs =>
    Int.mul_nonneg (wealthProd_nonneg (by omega) hmF xs) (int_pow_nonneg (by omega) _)
  have hSup : ∀ xs, xs.length < q →
      a0 * scaledWealth mT mF S q (true :: xs) +
        (D - a0) * scaledWealth mT mF S q (false :: xs) ≤
        D * scaledWealth mT mF S q xs :=
    fun xs hlen => (betting_wealth_supermartingale a0 a_hi D mT mF S q xs
      ha0 ha0_hi ha_hiD hmF hmFT hS hCal hlen).2
  have hv := ville_anytime_crossing_bound a0 D (40 * S ^ q) (scaledWealth mT mF S q) q
    ha0 (by omega) (by omega) hW_nn hSup
  have hW0 : scaledWealth mT mF S q [] = S ^ q := by
    simp [scaledWealth, wealthProd]
  rw [hW0] at hv
  have hL : 40 * S ^ q * anytimePathMass a0 D
      (fun xs => decide (40 * S ^ q ≤ scaledWealth mT mF S q xs)) q =
      S ^ q * (40 * anytimePathMass a0 D
      (fun xs => decide (40 * S ^ q ≤ scaledWealth mT mF S q xs)) q) := by
    ac_rfl
  rw [hL] at hv
  by_cases hle : 40 * anytimePathMass a0 D
      (fun xs => decide (40 * S ^ q ≤ scaledWealth mT mF S q xs)) q ≤ D ^ q
  · exact hle
  · have hgt : D ^ q < 40 * anytimePathMass a0 D
        (fun xs => decide (40 * S ^ q ≤ scaledWealth mT mF S q xs)) q := by omega
    have hmul := Int.mul_lt_mul_of_pos_left hgt hSq_pos
    omega

/-- Cross-class shift breaking the calibrated FPR upper bound (`a_hi < a0_shift`) flips
    a tight betting supermartingale into strictly positive drift on clean shifted fleets. -/
theorem shift_breaks_supermartingale_drift (a_hi a0_shift D mT mF S : Int)
    (hShift : a_hi < a0_shift) (hm : mF < mT)
    (hTight : a_hi * mT + (D - a_hi) * mF = D * S) :
    D * S < a0_shift * mT + (D - a0_shift) * mF := by
  have hpos : 0 < (a0_shift - a_hi) * (mT - mF) := Int.mul_pos (by omega) (by omega)
  have hexp : (a0_shift - a_hi) * (mT - mF) =
      (a0_shift * mT + (D - a0_shift) * mF) - (a_hi * mT + (D - a_hi) * mF) := by
    rw [Int.sub_mul, Int.mul_sub, Int.mul_sub, Int.sub_mul, Int.sub_mul]
    omega
  omega

/-! Section 3: Multi-Probe Certified Witness Amplification vs. Unverified Scalar OR Blowup. -/

/-- Running `K` certified mechanical witness probes per item across `q` items (`a_cert = 0`)
    keeps cumulative clean 1-strike false-positive mass identically zero. -/
theorem multiprobe_witness_zero_fp (D : Int) (q K : Nat) :
    JudgeAwareAudit.upper 0 D (q * K) 1 = 0 :=
  ChernoffAndWitness.witness_zero_fp_exact D (q * K)

/-- Adding an orthogonal witness probe with sensitivity `0 < s <= D` strictly contracts
    per-item miss probability while keeping `probeMissProd` in `[0, D^len]`. -/
theorem multiprobe_miss_contraction (D s : Int) (ss : List Int)
    (hD : 0 < D) (hs0 : 0 < s) (_hsD : s ≤ D)
    (hss : ∀ x ∈ ss, 0 ≤ x ∧ x ≤ D) :
    0 ≤ probeMissProd D ss ∧
    probeMissProd D ss ≤ powList D ss ∧
    (0 < probeMissProd D ss → probeMissProd D (s :: ss) < D * probeMissProd D ss) := by
  have hbounds : 0 ≤ probeMissProd D ss ∧ probeMissProd D ss ≤ powList D ss := by
    induction ss with
    | nil => simp [probeMissProd, powList]
    | cons x tl ih =>
      have hx : 0 ≤ x ∧ x ≤ D := hss x (by simp)
      have htl := ih (fun y hy => hss y (by simp [hy]))
      simp only [probeMissProd, powList]
      constructor
      · exact Int.mul_nonneg (by omega) htl.1
      · calc
          (D - x) * probeMissProd D tl ≤ D * probeMissProd D tl :=
            Int.mul_le_mul_of_nonneg_right (by omega) htl.1
          _ ≤ D * powList D tl :=
            Int.mul_le_mul_of_nonneg_left htl.2 (by omega)
  refine ⟨hbounds.1, hbounds.2, ?_⟩
  intro hpos
  simp only [probeMissProd]
  exact Int.mul_lt_mul_of_pos_right (by omega : D - s < D) hpos

/-- Contrasting unverified scalar OR-probing (`0 < a0 < D`): each extra probe strictly
    inflates cumulative clean false-positive rate `1 - (1 - a0/D)^K`. -/
theorem multiprobe_unverified_fp_blowup (a0 D : Int) (K : Nat)
    (ha0 : 0 < a0) (ha0D : a0 < D) :
    D * (D ^ K - (D - a0) ^ K) < D ^ (K + 1) - (D - a0) ^ (K + 1) ∧
    a0 * (D - a0) ^ K ≤ D ^ (K + 1) - (D - a0) ^ (K + 1) := by
  have hpos : 0 < (D - a0) ^ K := int_pow_pos (by omega) K
  have hlt : (D - a0) ^ (K + 1) < D * (D - a0) ^ K := by
    rw [Int.pow_succ, Int.mul_comm ((D - a0) ^ K) (D - a0)]
    exact Int.mul_lt_mul_of_pos_right (by omega) hpos
  have hDpow : D ^ (K + 1) = D * D ^ K := by
    rw [Int.pow_succ, Int.mul_comm]
  have h1 : D * (D ^ K - (D - a0) ^ K) < D ^ (K + 1) - (D - a0) ^ (K + 1) := by
    rw [Int.mul_sub, ← hDpow]
    omega
  have hle : (D - a0) ^ K ≤ D ^ K := by
    clear h1 hlt hpos hDpow
    induction K with
    | zero => simp
    | succ n ih =>
      rw [Int.pow_succ, Int.pow_succ]
      calc
        (D - a0) ^ n * (D - a0) ≤ D ^ n * (D - a0) :=
          Int.mul_le_mul_of_nonneg_right ih (by omega)
        _ ≤ D ^ n * D :=
          Int.mul_le_mul_of_nonneg_left (by omega) (int_pow_nonneg (by omega) n)
  have hdiff : D * (D - a0) ^ K - (D - a0) ^ (K + 1) = a0 * (D - a0) ^ K := by
    rw [Int.pow_succ, Int.mul_comm ((D - a0) ^ K) (D - a0), ← Int.sub_mul]
    have hs : D - (D - a0) = a0 := by omega
    rw [hs]
  have h2 : a0 * (D - a0) ^ K ≤ D ^ (K + 1) - (D - a0) ^ (K + 1) := by
    have hDge : D * (D - a0) ^ K ≤ D * D ^ K :=
      Int.mul_le_mul_of_nonneg_left hle (by omega)
    rw [hDpow]
    omega
  exact ⟨h1, h2⟩

/-! Section 4: Identity-Aware r-Repeat Per-Item Census vs. Certified Witness Crossover. -/

/--
  Certified Witness Auditing Simultaneously Beats Both:
  (i) EVERY 95%/5% fixed-length i.i.d. noisy scalar rule `T : List Bool -> Bool`, AND
  (ii) EVERY identity-aware per-item `r`-repeat census strategy visiting all `N` items
       `r` times (`q_id >= r * N`),
  while proving exact `0` clean FP and `>= 95%` detection (`<= 2^-5 < 5%` miss).
-/
theorem identity_aware_repeat_vs_witness_crossover
    (N B a0 s D c_w s_w m r q_id q_iid : Nat) (T : List Bool → Bool)
    (hB_pos : 0 < B) (hBN : B ≤ N) (ha0_pos : 0 < a0) (ha0D : a0 < D)
    (hsD : s_w ≤ D) (hgap : a0 ≠ s) (hm : 1 ≤ m)
    (hcov : D * N ≤ m * (s_w * B))
    (hq_id : r * N ≤ q_id)
    (h_id_cross : c_w * (5 * m) < r * N)
    (hFP : 20 * falsePosMass ((N : Int) * (a0 : Int)) ((N : Int) * (D : Int)) q_iid T ≤
      ((N : Int) * (D : Int)) ^ q_iid)
    (hFN : 20 * falseNegMass ((N : Int) * (a0 : Int) + (B : Int) * ((s : Int) - (a0 : Int)))
      ((N : Int) * (D : Int)) q_iid T ≤ ((N : Int) * (D : Int)) ^ q_iid)
    (h_iid_cross : 20 * (c_w : Int) * (m : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))) ≤
      3 * (a0 : Int) * ((D : Int) - (a0 : Int)) * ((N : Int) * (N : Int))) :
    JudgeAwareAudit.upper 0 (D : Int) (5 * m) 1 = 0 ∧
    (D * N - s_w * B) ^ (5 * m) * 2 ^ 5 ≤ (D * N) ^ (5 * m) ∧
    c_w * (5 * m) < q_id ∧
    (c_w : Int) * ((5 * m : Nat) : Int) < (q_iid : Int) := by
  have hcert := unconditional_witness_separation_certified_95
    N B a0 s D c_w s_w m q_iid T hB_pos hBN ha0_pos ha0D hsD hgap hm hcov hFP hFN h_iid_cross
  exact ⟨hcert.1, hcert.2.1, Nat.lt_of_lt_of_le h_id_cross hq_id, hcert.2.2⟩

/-! Section 5: Four Unconditional Concrete Satisfiability Witnesses. -/

/-- Witness 1: Rational Kelly betting e-value (`D=100, a0=4, a_hi=5, S=100, mT=180, mF=95`)
    satisfies exact anytime-valid false-alarm bound `<= 1/40` (`2.5%`) for all horizons `q`. -/
theorem ville_evalue_witness_40 (q : Nat) :
    40 * anytimePathMass 4 100
      (fun xs => decide (40 * (100 : Int) ^ q ≤ scaledWealth 180 95 100 q xs)) q ≤
      (100 : Int) ^ q :=
  betting_evalue_anytime_40 4 5 100 180 95 100 q
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)

/-- Witness 2: Shifting clean FPR from calibrated `a_hi = 5%` to `a0_shift = 15%`
    flips a tight Kelly bet (`mT = 200, mF = 95, S = 100`? Exact tight: `mT = 290, mF = 90`)
    into strictly positive drift (`10000 < 12000`). -/
theorem shift_drift_witness :
    (100 : Int) * 100 < 15 * 290 + (100 - 15) * 90 :=
  shift_breaks_supermartingale_drift 5 15 100 290 90 100
    (by decide) (by decide) (by decide)

/-- Witness 3: K=3 certified probes at 20% per-probe recall shrink miss probability to 51.2%
    (48.8% recall) with exact 0 FP, while K=3 unverified 5%-FPR probes inflate clean FPR to 14.2625%. -/
theorem multiprobe_amplification_witness :
    JudgeAwareAudit.upper 0 100 (300 * 3) 1 = 0 ∧
    probeMissProd 100 [20, 20, 20] = 512000 ∧
    powList 100 [20, 20, 20] = 1000000 ∧
    (100 : Int) ^ 3 - (100 - 5) ^ 3 = 142625 := by
  refine ⟨multiprobe_witness_zero_fp 100 300 3, by decide, by decide, by decide⟩

/-- Witness 4: Certified witness auditing at `eps=0.1%` (`N=10000, B=10, s_w=100%, c_w=2, m=1000`)
    beats BOTH 1-repeat identity-aware census (`q_id >= 10000`, `2*(5*1000)`? Use `N=20000, B=20` or
    `N=10000, B=100, eps=1%, c_w=2, m=100 -> 1000 < 10000` and `< q_iid` at `a0=5, s=30`)! -/
theorem identity_aware_crossover_witness (q_id q_iid : Nat) (T : List Bool → Bool)
    (hq_id : 1 * 10000 ≤ q_id)
    (hFP : 20 * falsePosMass ((10000 : Int) * 5) ((10000 : Int) * 100) q_iid T ≤
      ((10000 : Int) * 100) ^ q_iid)
    (hFN : 20 * falseNegMass ((10000 : Int) * 5 + (100 : Int) * (30 - 5))
      ((10000 : Int) * 100) q_iid T ≤ ((10000 : Int) * 100) ^ q_iid) :
    JudgeAwareAudit.upper 0 100 (5 * 100) 1 = 0 ∧
    (100 * 10000 - 100 * 100) ^ (5 * 100) * 2 ^ 5 ≤ (100 * 10000) ^ (5 * 100) ∧
    2 * (5 * 100) < q_id ∧
    (2 : Int) * ((5 * 100 : Nat) : Int) < (q_iid : Int) :=
  identity_aware_repeat_vs_witness_crossover 10000 100 5 30 100 2 100 100 1 q_id q_iid T
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
    (by decide) hq_id (by decide) hFP hFN (by decide)

end SublinearOversight.VilleAndAdaptive
