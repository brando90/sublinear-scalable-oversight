import SublinearOversight.ChernoffAndWitness

/-!
  SublinearOversight.InformationLowerBound

  Machine-checked information-theoretic lower bound for noisy two-sided auditing
  over ALL deterministic decision rules T : List Bool -> Bool (no threshold
  assumption), proved from first principles in pure Lean 4 integer arithmetic:
    1. Le Cam's two-point lemma (`le_cam_two_point`)
    2. Cleared-denominator Cauchy-Schwarz / Titu's lemma (`weighted_titu_sumBits`)
    3. Exact multiplicative chi-squared tensorization (`chi2_tensorization_exact`)
    4. Exact L1 / TV chi-squared bound (`tv_chi2_bound`)
    5. Exact integer Bernoulli upper bound (`bernoulli_upper_int`)
    6. Information-theoretic Omega(alpha*(1-alpha)/(eps^2 * gamma^2)) lower bound
       at 95%/5% (`noisy_two_sided_it_lower_bound_95`, `noisy_fleet_it_lower_bound_95`)
    7. Unconditional O(1/eps) vs Omega(1/(eps^2 * gamma^2)) witness separation
       (`unconditional_witness_separation_95`) eliminating the lower-bound premise
       of `ChernoffAndWitness.witness_cost_crossover`.
  Uses only standard Lean axioms {propext, Classical.choice, Quot.sound}.
-/

namespace SublinearOversight.InformationLowerBound

open SublinearOversight

/-- Sum of `f` over all `2^q` binary query transcripts of length `q`. -/
def sumBits : Nat → (List Bool → Int) → Int
  | 0, f => f []
  | q + 1, f => sumBits q (fun xs => f (true :: xs)) + sumBits q (fun xs => f (false :: xs))

/-- Unnormalized probability mass `a^(#true) * (D - a)^(#false)` of a transcript. -/
def pmf (a D : Int) : List Bool → Int
  | [] => 1
  | true :: xs => a * pmf a D xs
  | false :: xs => (D - a) * pmf a D xs

/-- Complementary factor `(D - a)^(#true) * a^(#false)` so `pmf * compPmf = (a*(D-a))^len`. -/
def compPmf (a D : Int) : List Bool → Int
  | [] => 1
  | true :: xs => (D - a) * compPmf a D xs
  | false :: xs => a * compPmf a D xs

/-- Integer absolute value. -/
def absInt (x : Int) : Int := if 0 ≤ x then x else -x

/-- Unnormalized L1 distance (= 2 * D^q * TV) between Bern(a0/D)^q and Bern(a1/D)^q. -/
def l1Dist (a0 a1 D : Int) (q : Nat) : Int :=
  sumBits q (fun xs => absInt (pmf a1 D xs - pmf a0 D xs))

/-- Unnormalized false-positive mass under Bern(a0/D)^q for an arbitrary rule `T`. -/
def falsePosMass (a0 D : Int) (q : Nat) (T : List Bool → Bool) : Int :=
  sumBits q (fun xs => if T xs then pmf a0 D xs else 0)

/-- Unnormalized false-negative mass under Bern(a1/D)^q for an arbitrary rule `T`. -/
def falseNegMass (a1 D : Int) (q : Nat) (T : List Bool → Bool) : Int :=
  sumBits q (fun xs => if T xs then 0 else pmf a1 D xs)

/-! Basic algebraic helpers for `sumBits`, `pmf`, `compPmf`, and `absInt`. -/

private theorem sumBits_add (q : Nat) (f g : List Bool → Int) :
    sumBits q (fun xs => f xs + g xs) = sumBits q f + sumBits q g := by
  induction q generalizing f g with
  | zero => simp [sumBits]
  | succ n ih =>
    simp only [sumBits]
    rw [ih (fun xs => f (true :: xs)) (fun xs => g (true :: xs)),
        ih (fun xs => f (false :: xs)) (fun xs => g (false :: xs))]
    omega

private theorem sumBits_sub (q : Nat) (f g : List Bool → Int) :
    sumBits q (fun xs => f xs - g xs) = sumBits q f - sumBits q g := by
  induction q generalizing f g with
  | zero => simp [sumBits]
  | succ n ih =>
    simp only [sumBits]
    rw [ih (fun xs => f (true :: xs)) (fun xs => g (true :: xs)),
        ih (fun xs => f (false :: xs)) (fun xs => g (false :: xs))]
    omega

private theorem sumBits_mul_const (q : Nat) (c : Int) (f : List Bool → Int) :
    sumBits q (fun xs => c * f xs) = c * sumBits q f := by
  induction q generalizing f with
  | zero => simp [sumBits]
  | succ n ih =>
    simp only [sumBits]
    rw [ih (fun xs => f (true :: xs)), ih (fun xs => f (false :: xs)), Int.mul_add]

private theorem sumBits_congr_len (q : Nat) {f g : List Bool → Int}
    (h : ∀ xs, xs.length = q → f xs = g xs) :
    sumBits q f = sumBits q g := by
  induction q generalizing f g with
  | zero =>
    simp only [sumBits]
    exact h [] rfl
  | succ n ih =>
    simp only [sumBits]
    have h1 := ih (fun xs hlen => h (true :: xs) (by simp [hlen]))
    have h2 := ih (fun xs hlen => h (false :: xs) (by simp [hlen]))
    rw [h1, h2]

private theorem sumBits_mono_len (q : Nat) {f g : List Bool → Int}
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

private theorem sumBits_nonneg_len (q : Nat) {f : List Bool → Int}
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

private theorem absInt_nonneg (x : Int) : 0 ≤ absInt x := by
  unfold absInt
  split <;> omega

private theorem absInt_sq (x : Int) : absInt x * absInt x = x * x := by
  unfold absInt
  split
  · rfl
  · exact Int.neg_mul_neg x x

private theorem pmf_nonneg (a D : Int) (ha : 0 ≤ a) (haD : a ≤ D) (xs : List Bool) :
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

private theorem compPmf_nonneg (a D : Int) (ha : 0 ≤ a) (haD : a ≤ D) (xs : List Bool) :
    0 ≤ compPmf a D xs := by
  induction xs with
  | nil => simp [compPmf]
  | cons b tl ih =>
    cases b with
    | true =>
      simp only [compPmf]
      exact Int.mul_nonneg (by omega) ih
    | false =>
      simp only [compPmf]
      exact Int.mul_nonneg ha ih

/-- Total unnormalized mass of `pmf a D` over all `2^q` transcripts equals `D^q`. -/
theorem sumBits_pmf (a D : Int) (q : Nat) :
    sumBits q (pmf a D) = D ^ q := by
  induction q with
  | zero => simp [sumBits, pmf]
  | succ n ih =>
    simp only [sumBits, pmf]
    rw [sumBits_mul_const, sumBits_mul_const, ih, Int.pow_succ, ← Int.add_mul]
    have hsum : a + (D - a) = D := by omega
    rw [hsum, Int.mul_comm]

/-- Pointwise product `pmf * compPmf` is constant `(a * (D - a))^len` on all transcripts. -/
theorem pmf_mul_compPmf (a D : Int) (xs : List Bool) :
    pmf a D xs * compPmf a D xs = (a * (D - a)) ^ xs.length := by
  induction xs with
  | nil => simp [pmf, compPmf]
  | cons b tl ih =>
    cases b with
    | true =>
      simp only [pmf, compPmf, List.length_cons, Int.pow_succ]
      calc
        (a * pmf a D tl) * ((D - a) * compPmf a D tl)
            = (pmf a D tl * compPmf a D tl) * (a * (D - a)) := by ac_rfl
        _ = (a * (D - a)) ^ tl.length * (a * (D - a)) := by rw [ih]
    | false =>
      simp only [pmf, compPmf, List.length_cons, Int.pow_succ]
      calc
        ((D - a) * pmf a D tl) * (a * compPmf a D tl)
            = (pmf a D tl * compPmf a D tl) * (a * (D - a)) := by ac_rfl
        _ = (a * (D - a)) ^ tl.length * (a * (D - a)) := by rw [ih]

/--
  Le Cam's Two-Point Lemma for ANY deterministic decision rule `T : List Bool -> Bool`:
  In cleared-denominator integer form,
    2 * (FP(T) + FN(T)) + L1(P0^q, P1^q) >= 2 * D^q.
-/
theorem le_cam_two_point (a0 a1 D : Int) (q : Nat) (T : List Bool → Bool) :
    2 * D ^ q ≤ 2 * (falsePosMass a0 D q T + falseNegMass a1 D q T) + l1Dist a0 a1 D q := by
  have hsum : sumBits q (fun xs => pmf a0 D xs + pmf a1 D xs) = 2 * D ^ q := by
    rw [sumBits_add, sumBits_pmf, sumBits_pmf]
    omega
  have hrhs :
      2 * (falsePosMass a0 D q T + falseNegMass a1 D q T) + l1Dist a0 a1 D q =
      sumBits q (fun xs =>
        2 * ((if T xs then pmf a0 D xs else 0) + (if T xs then 0 else pmf a1 D xs)) +
        absInt (pmf a1 D xs - pmf a0 D xs)) := by
    unfold falsePosMass falseNegMass l1Dist
    rw [← sumBits_add, ← sumBits_mul_const, ← sumBits_add]
  rw [← hsum, hrhs]
  apply sumBits_mono_len
  intro xs _
  unfold absInt
  cases hT : T xs <;> split <;> omega

private theorem int_sq_nonneg (x : Int) : 0 ≤ x * x := by
  by_cases hx : 0 ≤ x
  · exact Int.mul_nonneg hx hx
  · have hneg : 0 ≤ -x := by omega
    have hmul : 0 ≤ (-x) * (-x) := Int.mul_nonneg hneg hneg
    rw [Int.neg_mul_neg] at hmul
    exact hmul

private theorem int_le_of_sq_le_sq {A B : Int} (hA : 0 ≤ A) (hB : 0 ≤ B)
    (hsq : A * A ≤ B * B) : A ≤ B := by
  by_cases h : A ≤ B
  · exact h
  · have hlt : B < A := by omega
    have h1 : B * B ≤ B * A := Int.mul_le_mul_of_nonneg_left (by omega) hB
    have h2 : B * A < A * A := Int.mul_lt_mul_of_pos_right hlt (by omega)
    omega

private theorem two_ab_le_cross {M S1 S2 P1 P2 Q1 Q2 : Int}
    (hM : 0 ≤ M) (hS1 : 0 ≤ S1) (hS2 : 0 ≤ S2)
    (hP1 : 0 ≤ P1) (hP2 : 0 ≤ P2) (hQ1 : 0 ≤ Q1) (hQ2 : 0 ≤ Q2)
    (h1 : M * (S1 * S1) ≤ P1 * Q1) (h2 : M * (S2 * S2) ≤ P2 * Q2) :
    2 * M * S1 * S2 ≤ P1 * Q2 + P2 * Q1 := by
  have hA : 0 ≤ 2 * M * S1 * S2 :=
    Int.mul_nonneg (Int.mul_nonneg (Int.mul_nonneg (by decide) hM) hS1) hS2
  have hB : 0 ≤ P1 * Q2 + P2 * Q1 :=
    Int.add_nonneg (Int.mul_nonneg hP1 hQ2) (Int.mul_nonneg hP2 hQ1)
  apply int_le_of_sq_le_sq hA hB
  have hprod : (M * (S1 * S1)) * (M * (S2 * S2)) ≤ (P1 * Q1) * (P2 * Q2) := by
    have hm1 : 0 ≤ M * (S1 * S1) := Int.mul_nonneg hM (Int.mul_nonneg hS1 hS1)
    have hm2 : 0 ≤ P2 * Q2 := Int.mul_nonneg hP2 hQ2
    have ha : (M * (S1 * S1)) * (M * (S2 * S2)) ≤ (M * (S1 * S1)) * (P2 * Q2) :=
      Int.mul_le_mul_of_nonneg_left h2 hm1
    have hb : (M * (S1 * S1)) * (P2 * Q2) ≤ (P1 * Q1) * (P2 * Q2) :=
      Int.mul_le_mul_of_nonneg_right h1 hm2
    exact Int.le_trans ha hb
  have h4 : 4 * ((M * (S1 * S1)) * (M * (S2 * S2))) ≤ 4 * ((P1 * Q1) * (P2 * Q2)) :=
    Int.mul_le_mul_of_nonneg_left hprod (by decide)
  have hL : (2 * M * S1 * S2) * (2 * M * S1 * S2) = 4 * ((M * (S1 * S1)) * (M * (S2 * S2))) := by
    have h22 : (2 : Int) * 2 = 4 := by decide
    calc
      (2 * M * S1 * S2) * (2 * M * S1 * S2)
          = (2 * 2) * ((M * (S1 * S1)) * (M * (S2 * S2))) := by ac_rfl
      _ = 4 * ((M * (S1 * S1)) * (M * (S2 * S2))) := by rw [h22]
  have hdiff : 0 ≤ (P1 * Q2 - P2 * Q1) * (P1 * Q2 - P2 * Q1) := int_sq_nonneg _
  have hR : (P1 * Q2 + P2 * Q1) * (P1 * Q2 + P2 * Q1) =
      4 * ((P1 * Q1) * (P2 * Q2)) + (P1 * Q2 - P2 * Q1) * (P1 * Q2 - P2 * Q1) := by
    let X := P1 * Q2
    let Y := P2 * Q1
    have hXY : X * Y = (P1 * Q1) * (P2 * Q2) := by
      change (P1 * Q2) * (P2 * Q1) = (P1 * Q1) * (P2 * Q2)
      ac_rfl
    have hE1 : (X + Y) * (X + Y) = X * X + X * Y + Y * X + Y * Y := by
      rw [Int.add_mul, Int.mul_add, Int.mul_add]; omega
    have hE2 : (X - Y) * (X - Y) = X * X - X * Y - Y * X + Y * Y := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    have hYX : Y * X = X * Y := Int.mul_comm Y X
    change (X + Y) * (X + Y) = 4 * ((P1 * Q1) * (P2 * Q2)) + (X - Y) * (X - Y)
    rw [hE1, hE2, hYX, ← hXY]
    omega
  rw [hL, hR]
  omega

/--
  Cleared-denominator Cauchy-Schwarz / Titu's Lemma over all `2^q` transcripts:
  If `p xs * c xs = M` with `p, c >= 0` on all transcripts of length `q`, then
    M * (sum |d|)^2 <= (sum p) * (sum c * d^2).
-/
theorem weighted_titu_sumBits (q : Nat) (M : Int) (hM : 0 ≤ M)
    (p c d : List Bool → Int)
    (hp : ∀ xs, xs.length = q → 0 ≤ p xs)
    (hc : ∀ xs, xs.length = q → 0 ≤ c xs)
    (hprod : ∀ xs, xs.length = q → p xs * c xs = M) :
    M * (sumBits q (fun xs => absInt (d xs)) * sumBits q (fun xs => absInt (d xs))) ≤
      sumBits q p * sumBits q (fun xs => c xs * (d xs * d xs)) := by
  induction q generalizing p c d with
  | zero =>
    simp only [sumBits]
    have h0 := hprod [] rfl
    rw [← h0, absInt_sq]
    have heq : p [] * c [] * (d [] * d []) = p [] * (c [] * (d [] * d [])) := by ac_rfl
    rw [heq]
    exact Int.le_refl _
  | succ n ih =>
    simp only [sumBits]
    let S1 := sumBits n (fun xs => absInt (d (true :: xs)))
    let S2 := sumBits n (fun xs => absInt (d (false :: xs)))
    let P1 := sumBits n (fun xs => p (true :: xs))
    let P2 := sumBits n (fun xs => p (false :: xs))
    let Q1 := sumBits n (fun xs => c (true :: xs) * (d (true :: xs) * d (true :: xs)))
    let Q2 := sumBits n (fun xs => c (false :: xs) * (d (false :: xs) * d (false :: xs)))
    have h1 : M * (S1 * S1) ≤ P1 * Q1 :=
      ih (fun xs => p (true :: xs)) (fun xs => c (true :: xs)) (fun xs => d (true :: xs))
         (fun xs h => hp (true :: xs) (by simp [h]))
         (fun xs h => hc (true :: xs) (by simp [h]))
         (fun xs h => hprod (true :: xs) (by simp [h]))
    have h2 : M * (S2 * S2) ≤ P2 * Q2 :=
      ih (fun xs => p (false :: xs)) (fun xs => c (false :: xs)) (fun xs => d (false :: xs))
         (fun xs h => hp (false :: xs) (by simp [h]))
         (fun xs h => hc (false :: xs) (by simp [h]))
         (fun xs h => hprod (false :: xs) (by simp [h]))
    have hS1 : 0 ≤ S1 := sumBits_nonneg_len n (fun xs _ => absInt_nonneg _)
    have hS2 : 0 ≤ S2 := sumBits_nonneg_len n (fun xs _ => absInt_nonneg _)
    have hP1 : 0 ≤ P1 := sumBits_nonneg_len n (fun xs h => hp (true :: xs) (by simp [h]))
    have hP2 : 0 ≤ P2 := sumBits_nonneg_len n (fun xs h => hp (false :: xs) (by simp [h]))
    have hQ1 : 0 ≤ Q1 := sumBits_nonneg_len n (fun xs h =>
      Int.mul_nonneg (hc (true :: xs) (by simp [h])) (int_sq_nonneg _))
    have hQ2 : 0 ≤ Q2 := sumBits_nonneg_len n (fun xs h =>
      Int.mul_nonneg (hc (false :: xs) (by simp [h])) (int_sq_nonneg _))
    have hcross := two_ab_le_cross hM hS1 hS2 hP1 hP2 hQ1 hQ2 h1 h2
    change M * ((S1 + S2) * (S1 + S2)) ≤ (P1 + P2) * (Q1 + Q2)
    have hL : M * ((S1 + S2) * (S1 + S2)) =
        M * (S1 * S1) + 2 * M * S1 * S2 + M * (S2 * S2) := by
      have hsq : (S1 + S2) * (S1 + S2) = S1 * S1 + S1 * S2 + S2 * S1 + S2 * S2 := by
        rw [Int.add_mul, Int.mul_add, Int.mul_add]; omega
      have hc1 : S2 * S1 = S1 * S2 := Int.mul_comm S2 S1
      rw [hsq, hc1, Int.mul_add, Int.mul_add, Int.mul_add]
      have h2m : M * (S1 * S2) + M * (S1 * S2) = 2 * M * S1 * S2 := by
        have ht : 2 * M * S1 * S2 = (1 + 1) * (M * (S1 * S2)) := by
          have : (2 : Int) = 1 + 1 := by decide
          calc
            2 * M * S1 * S2 = 2 * (M * (S1 * S2)) := by ac_rfl
            _ = (1 + 1) * (M * (S1 * S2)) := by rw [this]
        rw [ht, Int.add_mul, Int.one_mul]
      omega
    have hR : (P1 + P2) * (Q1 + Q2) = P1 * Q1 + (P1 * Q2 + P2 * Q1) + P2 * Q2 := by
      rw [Int.add_mul, Int.mul_add, Int.mul_add]; omega
    rw [hL, hR]
    omega

/-- Cleared-denominator L1-to-chi-squared inequality for product Bernoulli distributions. -/
theorem weighted_titu_l1_chi2 (a0 a1 D : Int) (q : Nat)
    (ha0 : 0 ≤ a0) (ha0D : a0 ≤ D) :
    (a0 * (D - a0)) ^ q * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) ≤
      D ^ q * sumBits q (fun xs => compPmf a0 D xs * ((pmf a1 D xs - pmf a0 D xs) * (pmf a1 D xs - pmf a0 D xs))) := by
  have hM : 0 ≤ (a0 * (D - a0)) ^ q := Int.pow_nonneg (Int.mul_nonneg ha0 (by omega))
  have h := weighted_titu_sumBits q ((a0 * (D - a0)) ^ q) hM
    (pmf a0 D) (compPmf a0 D) (fun xs => pmf a1 D xs - pmf a0 D xs)
    (fun xs _ => pmf_nonneg a0 D ha0 ha0D xs)
    (fun xs _ => compPmf_nonneg a0 D ha0 ha0D xs)
    (fun xs hlen => by rw [pmf_mul_compPmf, hlen])
  rw [sumBits_pmf] at h
  exact h

private theorem one_bit_chi2_identity (a0 a1 D : Int) :
    (D - a0) * (a1 * a1) + a0 * ((D - a1) * (D - a1)) =
      D * (a0 * (D - a0) + (a1 - a0) * (a1 - a0)) := by
  have h1 : (D - a0) * (a1 * a1) = D * (a1 * a1) - a0 * (a1 * a1) := Int.sub_mul D a0 (a1 * a1)
  have h2 : (D - a1) * (D - a1) = D * D - D * a1 - a1 * D + a1 * a1 := by
    rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
  have h3 : (a1 - a0) * (a1 - a0) = a1 * a1 - a1 * a0 - a0 * a1 + a0 * a0 := by
    rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
  rw [h1, h2, h3]
  have hc1 : a1 * D = D * a1 := Int.mul_comm a1 D
  have hc2 : a1 * a0 = a0 * a1 := Int.mul_comm a1 a0
  rw [hc1, hc2]
  have hL : a0 * (D * D - D * a1 - D * a1 + a1 * a1) =
      a0 * (D * D) - a0 * (D * a1) - a0 * (D * a1) + a0 * (a1 * a1) := by
    rw [Int.mul_add, Int.mul_sub, Int.mul_sub]
  have hR1 : a0 * (D - a0) = a0 * D - a0 * a0 := Int.mul_sub a0 D a0
  rw [hL, hR1]
  have hR2 : D * (a0 * D - a0 * a0 + (a1 * a1 - a0 * a1 - a0 * a1 + a0 * a0)) =
      D * (a0 * D) + D * (a1 * a1) - D * (a0 * a1) - D * (a0 * a1) := by
    have hsimp : a0 * D - a0 * a0 + (a1 * a1 - a0 * a1 - a0 * a1 + a0 * a0) =
        a0 * D + a1 * a1 - a0 * a1 - a0 * a1 := by omega
    rw [hsimp, Int.mul_sub, Int.mul_sub, Int.mul_add]
  rw [hR2]
  have ha1 : a0 * (D * D) = D * (a0 * D) := by ac_rfl
  have ha2 : a0 * (D * a1) = D * (a0 * a1) := by ac_rfl
  rw [ha1, ha2]
  omega

private theorem sumBits_comp_pmf1_sq (a0 a1 D : Int) (q : Nat) :
    sumBits q (fun xs => compPmf a0 D xs * (pmf a1 D xs * pmf a1 D xs)) =
      D ^ q * (a0 * (D - a0) + (a1 - a0) * (a1 - a0)) ^ q := by
  induction q with
  | zero => simp [sumBits, compPmf, pmf]
  | succ n ih =>
    simp only [sumBits, compPmf, pmf]
    have ht :
        sumBits n (fun xs => (D - a0) * compPmf a0 D xs * (a1 * pmf a1 D xs * (a1 * pmf a1 D xs))) =
        ((D - a0) * (a1 * a1)) * sumBits n (fun xs => compPmf a0 D xs * (pmf a1 D xs * pmf a1 D xs)) := by
      rw [← sumBits_mul_const]
      apply sumBits_congr_len
      intro xs _; ac_rfl
    have hf :
        sumBits n (fun xs => a0 * compPmf a0 D xs * ((D - a1) * pmf a1 D xs * ((D - a1) * pmf a1 D xs))) =
        (a0 * ((D - a1) * (D - a1))) * sumBits n (fun xs => compPmf a0 D xs * (pmf a1 D xs * pmf a1 D xs)) := by
      rw [← sumBits_mul_const]
      apply sumBits_congr_len
      intro xs _; ac_rfl
    rw [ht, hf, ← Int.add_mul, one_bit_chi2_identity, ih, Int.pow_succ, Int.pow_succ]
    ac_rfl

/-- Exact multiplicative tensorization of chi-squared divergence for product Bernoulli laws. -/
theorem chi2_tensorization_exact (a0 a1 D : Int) (q : Nat) :
    sumBits q (fun xs => compPmf a0 D xs * ((pmf a1 D xs - pmf a0 D xs) * (pmf a1 D xs - pmf a0 D xs))) =
      D ^ q * ((a0 * (D - a0) + (a1 - a0) * (a1 - a0)) ^ q - (a0 * (D - a0)) ^ q) := by
  have hexp :
      sumBits q (fun xs => compPmf a0 D xs * ((pmf a1 D xs - pmf a0 D xs) * (pmf a1 D xs - pmf a0 D xs))) =
      sumBits q (fun xs =>
        compPmf a0 D xs * (pmf a1 D xs * pmf a1 D xs) -
        2 * (compPmf a0 D xs * (pmf a1 D xs * pmf a0 D xs)) +
        compPmf a0 D xs * (pmf a0 D xs * pmf a0 D xs)) := by
    apply sumBits_congr_len
    intro xs _
    let w1 := pmf a1 D xs
    let w0 := pmf a0 D xs
    let c := compPmf a0 D xs
    have hsq : (w1 - w0) * (w1 - w0) = w1 * w1 - w1 * w0 - w0 * w1 + w0 * w0 := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]; omega
    have hcomm : w0 * w1 = w1 * w0 := Int.mul_comm w0 w1
    change c * ((w1 - w0) * (w1 - w0)) = c * (w1 * w1) - 2 * (c * (w1 * w0)) + c * (w0 * w0)
    rw [hsq, hcomm, Int.mul_add, Int.mul_sub, Int.mul_sub]
    have h2 : 2 * (c * (w1 * w0)) = c * (w1 * w0) + c * (w1 * w0) := by
      have : (2 : Int) = 1 + 1 := by decide
      rw [this, Int.add_mul, Int.one_mul]
    omega
  rw [hexp, sumBits_add, sumBits_sub, sumBits_mul_const]
  have h1 := sumBits_comp_pmf1_sq a0 a1 D q
  have h2 : sumBits q (fun xs => compPmf a0 D xs * (pmf a1 D xs * pmf a0 D xs)) =
      (a0 * (D - a0)) ^ q * D ^ q := by
    have hcongr :
        sumBits q (fun xs => compPmf a0 D xs * (pmf a1 D xs * pmf a0 D xs)) =
        sumBits q (fun xs => (a0 * (D - a0)) ^ q * pmf a1 D xs) := by
      apply sumBits_congr_len
      intro xs hlen
      calc
        compPmf a0 D xs * (pmf a1 D xs * pmf a0 D xs)
            = (pmf a0 D xs * compPmf a0 D xs) * pmf a1 D xs := by ac_rfl
        _ = (a0 * (D - a0)) ^ q * pmf a1 D xs := by rw [pmf_mul_compPmf, hlen]
    rw [hcongr, sumBits_mul_const, sumBits_pmf]
  have h3 : sumBits q (fun xs => compPmf a0 D xs * (pmf a0 D xs * pmf a0 D xs)) =
      (a0 * (D - a0)) ^ q * D ^ q := by
    have hcongr :
        sumBits q (fun xs => compPmf a0 D xs * (pmf a0 D xs * pmf a0 D xs)) =
        sumBits q (fun xs => (a0 * (D - a0)) ^ q * pmf a0 D xs) := by
      apply sumBits_congr_len
      intro xs hlen
      calc
        compPmf a0 D xs * (pmf a0 D xs * pmf a0 D xs)
            = (pmf a0 D xs * compPmf a0 D xs) * pmf a0 D xs := by ac_rfl
        _ = (a0 * (D - a0)) ^ q * pmf a0 D xs := by rw [pmf_mul_compPmf, hlen]
    rw [hcongr, sumBits_mul_const, sumBits_pmf]
  rw [h1, h2, h3]
  have hc : (a0 * (D - a0)) ^ q * D ^ q = D ^ q * (a0 * (D - a0)) ^ q := Int.mul_comm _ _
  rw [hc, Int.mul_sub (D ^ q)]
  omega

/-- Combined L1 / Total-Variation upper bound from exact chi-squared tensorization. -/
theorem tv_chi2_bound (a0 a1 D : Int) (q : Nat) (ha0 : 0 ≤ a0) (ha0D : a0 ≤ D) :
    (a0 * (D - a0)) ^ q * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) ≤
      (D ^ q * D ^ q) * ((a0 * (D - a0) + (a1 - a0) * (a1 - a0)) ^ q - (a0 * (D - a0)) ^ q) := by
  have h := weighted_titu_l1_chi2 a0 a1 D q ha0 ha0D
  rw [chi2_tensorization_exact] at h
  have hr : D ^ q * (D ^ q * ((a0 * (D - a0) + (a1 - a0) * (a1 - a0)) ^ q - (a0 * (D - a0)) ^ q)) =
      (D ^ q * D ^ q) * ((a0 * (D - a0) + (a1 - a0) * (a1 - a0)) ^ q - (a0 * (D - a0)) ^ q) := by
    ac_rfl
  rw [hr] at h
  exact h

/-- Exact integer Bernoulli upper bound: `(M + Δ)^q * (M - q*Δ) <= M^(q+1)` for `q*Δ < M`. -/
theorem bernoulli_upper_int (M Δ : Int) (q : Nat)
    (hM : 0 < M) (hΔ : 0 ≤ Δ) (hqΔ : (q : Int) * Δ < M) :
    (M + Δ) ^ q * (M - (q : Int) * Δ) ≤ M ^ (q + 1) := by
  induction q with
  | zero =>
    simp [Int.pow_succ]
  | succ n ih =>
    have hprev : (n : Int) * Δ < M := by
      have hstep : ((n + 1 : Nat) : Int) * Δ = (n : Int) * Δ + Δ := by
        have : ((n + 1 : Nat) : Int) = (n : Int) + 1 := by omega
        rw [this, Int.add_mul, Int.one_mul]
      omega
    have ihn := ih hprev
    have hpow_nn : 0 ≤ (M + Δ) ^ n := Int.pow_nonneg (by omega)
    have hquad : (M + Δ) * (M - ((n + 1 : Nat) : Int) * Δ) ≤ M * (M - (n : Int) * Δ) := by
      have hstep : ((n + 1 : Nat) : Int) * Δ = (n : Int) * Δ + Δ := by
        have : ((n + 1 : Nat) : Int) = (n : Int) + 1 := by omega
        rw [this, Int.add_mul, Int.one_mul]
      rw [hstep]
      have hL : (M + Δ) * (M - ((n : Int) * Δ + Δ)) =
          M * (M - (n : Int) * Δ) - ((n : Int) + 1) * (Δ * Δ) := by
        have ha : (M + Δ) * (M - ((n : Int) * Δ + Δ)) =
            M * M - M * ((n : Int) * Δ) - M * Δ + Δ * M - Δ * ((n : Int) * Δ) - Δ * Δ := by
          rw [Int.add_mul, Int.mul_sub, Int.mul_sub, Int.mul_add, Int.mul_add]; omega
        have hb : M * (M - (n : Int) * Δ) = M * M - M * ((n : Int) * Δ) := Int.mul_sub _ _ _
        have hc : ((n : Int) + 1) * (Δ * Δ) = Δ * ((n : Int) * Δ) + Δ * Δ := by
          rw [Int.add_mul, Int.one_mul]
          have : (n : Int) * (Δ * Δ) = Δ * ((n : Int) * Δ) := by ac_rfl
          rw [this]
        have hd : Δ * M = M * Δ := Int.mul_comm Δ M
        rw [ha, hb, hc, hd]
        omega
      rw [hL]
      have hnn : 0 ≤ ((n : Int) + 1) * (Δ * Δ) := Int.mul_nonneg (by omega) (int_sq_nonneg Δ)
      omega
    have hmul1 : (M + Δ) ^ n * ((M + Δ) * (M - ((n + 1 : Nat) : Int) * Δ)) ≤
        (M + Δ) ^ n * (M * (M - (n : Int) * Δ)) :=
      Int.mul_le_mul_of_nonneg_left hquad hpow_nn
    have hmul2 : ((M + Δ) ^ n * (M - (n : Int) * Δ)) * M ≤ M ^ (n + 1) * M :=
      Int.mul_le_mul_of_nonneg_right ihn (by omega)
    rw [Int.pow_succ (M + Δ) n, Int.pow_succ M (n + 1)]
    calc
      (M + Δ) ^ n * (M + Δ) * (M - ((n + 1 : Nat) : Int) * Δ)
          = (M + Δ) ^ n * ((M + Δ) * (M - ((n + 1 : Nat) : Int) * Δ)) := by ac_rfl
      _ ≤ (M + Δ) ^ n * (M * (M - (n : Int) * Δ)) := hmul1
      _ = ((M + Δ) ^ n * (M - (n : Int) * Δ)) * M := by ac_rfl
      _ ≤ M ^ (n + 1) * M := hmul2

/--
  Information-Theoretic Lower Bound at 95%/5% for ANY Decision Rule `T : List Bool -> Bool`:
  If `0 < a0 < D` and an arbitrary test `T` on `q` i.i.d. binary judge calls satisfies
  both FPR <= 5% (`20 * FP <= D^q`) and FNR <= 5% (`20 * FN <= D^q`), then
    3 * a0 * (D - a0) < 4 * q * (a1 - a0)^2.
  Equivalently, q > (3/4) * p0*(1 - p0) / (p1 - p0)^2 = Omega(p0*(1-p0) / Delta^2).
-/
theorem noisy_two_sided_it_lower_bound_95
    (a0 a1 D : Int) (q : Nat) (T : List Bool → Bool)
    (ha0 : 0 < a0) (ha0D : a0 < D)
    (hFP : 20 * falsePosMass a0 D q T ≤ D ^ q)
    (hFN : 20 * falseNegMass a1 D q T ≤ D ^ q) :
    3 * a0 * (D - a0) < 4 * (q : Int) * ((a1 - a0) * (a1 - a0)) := by
  by_cases h : 3 * a0 * (D - a0) < 4 * (q : Int) * ((a1 - a0) * (a1 - a0))
  · exact h
  · exfalso
    let M := a0 * (D - a0)
    let Δ := (a1 - a0) * (a1 - a0)
    have hMpos : 0 < M := Int.mul_pos ha0 (by omega)
    have hΔnn : 0 ≤ Δ := int_sq_nonneg (a1 - a0)
    have hq_le : 4 * ((q : Int) * Δ) ≤ 3 * M := by
      change ¬ (3 * a0 * (D - a0) < 4 * (q : Int) * Δ) at h
      have hassoc : 4 * ((q : Int) * Δ) = 4 * (q : Int) * Δ := by ac_rfl
      have hMdef : 3 * M = 3 * a0 * (D - a0) := by
        change 3 * (a0 * (D - a0)) = 3 * a0 * (D - a0); ac_rfl
      omega
    have hqΔ : (q : Int) * Δ < M := by omega
    have hbern := bernoulli_upper_int M Δ q hMpos hΔnn hqΔ
    have hM4 : M ≤ 4 * (M - (q : Int) * Δ) := by omega
    have hpow_nn : 0 ≤ (M + Δ) ^ q := Int.pow_nonneg (by omega)
    have h1 : (M + Δ) ^ q * M ≤ (M + Δ) ^ q * (4 * (M - (q : Int) * Δ)) :=
      Int.mul_le_mul_of_nonneg_left hM4 hpow_nn
    have h2 : (M + Δ) ^ q * (4 * (M - (q : Int) * Δ)) ≤ 4 * M ^ (q + 1) := by
      have hm := Int.mul_le_mul_of_nonneg_left hbern (by decide : (0 : Int) ≤ 4)
      have ha : (M + Δ) ^ q * (4 * (M - (q : Int) * Δ)) = 4 * ((M + Δ) ^ q * (M - (q : Int) * Δ)) := by
        ac_rfl
      rw [ha]; exact hm
    have h3 : (M + Δ) ^ q * M ≤ (4 * M ^ q) * M := by
      rw [Int.pow_succ] at h2
      have ha : 4 * (M ^ q * M) = (4 * M ^ q) * M := by ac_rfl
      rw [ha] at h2
      exact Int.le_trans h1 h2
    have h4 : (M + Δ) ^ q ≤ 4 * M ^ q := Int.le_of_mul_le_mul_right h3 hMpos
    have htv := tv_chi2_bound a0 a1 D q (by omega) (by omega)
    have hDpos : 0 < D ^ q := Int.pow_pos (by omega)
    have hD2pos : 0 < D ^ q * D ^ q := Int.mul_pos hDpos hDpos
    have htv2 : M ^ q * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) ≤
        (D ^ q * D ^ q) * (3 * M ^ q) := by
      have hdiff_le : (M + Δ) ^ q - M ^ q ≤ 3 * M ^ q := by omega
      exact Int.le_trans htv (Int.mul_le_mul_of_nonneg_left hdiff_le (by omega))
    have hMq_pos : 0 < M ^ q := Int.pow_pos hMpos
    have hl1_sq_ub : l1Dist a0 a1 D q * l1Dist a0 a1 D q ≤ 3 * (D ^ q * D ^ q) := by
      have hr : (D ^ q * D ^ q) * (3 * M ^ q) = (3 * (D ^ q * D ^ q)) * M ^ q := by ac_rfl
      have hl : M ^ q * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) =
          (l1Dist a0 a1 D q * l1Dist a0 a1 D q) * M ^ q := Int.mul_comm _ _
      rw [hr, hl] at htv2
      exact Int.le_of_mul_le_mul_right htv2 hMq_pos
    have hlecam := le_cam_two_point a0 a1 D q T
    have hl1_lb : 9 * D ^ q ≤ 5 * l1Dist a0 a1 D q := by omega
    have hl1_nn : 0 ≤ l1Dist a0 a1 D q := sumBits_nonneg_len q (fun _ _ => absInt_nonneg _)
    have hl1_sq_lb : (9 * D ^ q) * (9 * D ^ q) ≤ (5 * l1Dist a0 a1 D q) * (5 * l1Dist a0 a1 D q) := by
      have ha : (9 * D ^ q) * (9 * D ^ q) ≤ (9 * D ^ q) * (5 * l1Dist a0 a1 D q) :=
        Int.mul_le_mul_of_nonneg_left hl1_lb (by omega)
      have hb : (9 * D ^ q) * (5 * l1Dist a0 a1 D q) ≤ (5 * l1Dist a0 a1 D q) * (5 * l1Dist a0 a1 D q) :=
        Int.mul_le_mul_of_nonneg_right hl1_lb (by omega)
      exact Int.le_trans ha hb
    have h81 : (9 * D ^ q) * (9 * D ^ q) = 81 * (D ^ q * D ^ q) := by
      have : (9 : Int) * 9 = 81 := by decide
      calc
        (9 * D ^ q) * (9 * D ^ q) = (9 * 9) * (D ^ q * D ^ q) := by ac_rfl
        _ = 81 * (D ^ q * D ^ q) := by rw [this]
    have h25 : (5 * l1Dist a0 a1 D q) * (5 * l1Dist a0 a1 D q) = 25 * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) := by
      have : (5 : Int) * 5 = 25 := by decide
      calc
        (5 * l1Dist a0 a1 D q) * (5 * l1Dist a0 a1 D q)
            = (5 * 5) * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) := by ac_rfl
        _ = 25 * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) := by rw [this]
    have h75 : 25 * (l1Dist a0 a1 D q * l1Dist a0 a1 D q) ≤ 75 * (D ^ q * D ^ q) := by
      have hm := Int.mul_le_mul_of_nonneg_left hl1_sq_ub (by decide : (0 : Int) ≤ 25)
      have : 25 * (3 * (D ^ q * D ^ q)) = 75 * (D ^ q * D ^ q) := by
        have h253 : (25 : Int) * 3 = 75 := by decide
        calc
          25 * (3 * (D ^ q * D ^ q)) = (25 * 3) * (D ^ q * D ^ q) := by ac_rfl
          _ = 75 * (D ^ q * D ^ q) := by rw [h253]
      rw [this] at hm
      exact hm
    rw [h81, h25] at hl1_sq_lb
    omega

/--
  Fleet-Specialized Information-Theoretic Lower Bound at 95%/5%:
  On a fleet of `N` specs with `B` defects (`eps = B/N`) and a noisy judge with
  clean FPR `a0/D` (`0 < a0 < D`) and defect sensitivity `s/D`, ANY decision rule
  `T : List Bool -> Bool` achieving FPR <= 5% on clean fleets and FNR <= 5% on
  defective fleets MUST satisfy:
    3 * a0 * (D - a0) * N^2 < 4 * q * B^2 * (s - a0)^2.
-/
theorem noisy_fleet_it_lower_bound_95
    (N B a0 s D : Int) (q : Nat) (T : List Bool → Bool)
    (hN : 0 < N) (ha0 : 0 < a0) (ha0D : a0 < D)
    (hFP : 20 * falsePosMass (N * a0) (N * D) q T ≤ (N * D) ^ q)
    (hFN : 20 * falseNegMass (N * a0 + B * (s - a0)) (N * D) q T ≤ (N * D) ^ q) :
    3 * a0 * (D - a0) * (N * N) < 4 * (q : Int) * (B * B) * ((s - a0) * (s - a0)) := by
  have h1 := noisy_two_sided_it_lower_bound_95 (N * a0) (N * a0 + B * (s - a0)) (N * D) q T
    (Int.mul_pos hN ha0) (Int.mul_lt_mul_of_pos_left ha0D hN) hFP hFN
  have hL : 3 * (N * a0) * (N * D - N * a0) = 3 * a0 * (D - a0) * (N * N) := by
    rw [← Int.mul_sub]
    ac_rfl
  have hR : 4 * (q : Int) * ((N * a0 + B * (s - a0) - N * a0) * (N * a0 + B * (s - a0) - N * a0)) =
      4 * (q : Int) * (B * B) * ((s - a0) * (s - a0)) := by
    have hsub : N * a0 + B * (s - a0) - N * a0 = B * (s - a0) := by omega
    rw [hsub]
    ac_rfl
  rw [hL, hR] at h1
  exact h1

/--
  Unconditional Information-Theoretic Separation (Witness O(1/eps) vs. ANY Noisy Rule Omega(1/eps^2)):
  Eliminates the assumed lower-bound premise of `ChernoffAndWitness.witness_cost_crossover`.
  For ANY noisy decision rule `T` clearing 95%/5% in `q_noisy` queries and ANY witness-certified
  1-strike auditor (alpha_cert = 0, sensitivity s_w/D, cost multiplier c_w, budget q_w * B * s_w <= C1 * N * D),
  whenever defect density eps = B/N satisfies
    4 * c_w * C1 * D * B * (s - a0)^2 <= 3 * N * a0 * (D - a0) * s_w,
  total witness cost strictly beats noisy scalar cost unconditionally: `c_w * q_w < q_noisy`.
-/
theorem unconditional_witness_separation_95
    (N B a0 s D c_w C1 s_w q_w : Int) (q_noisy : Nat) (T : List Bool → Bool)
    (hN : 0 < N) (hB : 0 < B) (ha0 : 0 < a0) (ha0D : a0 < D)
    (hgap : a0 ≠ s) (hs_w : 0 < s_w) (hc_w : 0 ≤ c_w)
    (hFP : 20 * falsePosMass (N * a0) (N * D) q_noisy T ≤ (N * D) ^ q_noisy)
    (hFN : 20 * falseNegMass (N * a0 + B * (s - a0)) (N * D) q_noisy T ≤ (N * D) ^ q_noisy)
    (h_wit : q_w * B * s_w ≤ C1 * N * D)
    (h_cross : 4 * c_w * C1 * D * B * ((s - a0) * (s - a0)) ≤ 3 * N * a0 * (D - a0) * s_w) :
    c_w * q_w < (q_noisy : Int) := by
  have hlb := noisy_fleet_it_lower_bound_95 N B a0 s D q_noisy T hN ha0 ha0D hFP hFN
  have hdiff_sq_pos : 0 < (s - a0) * (s - a0) := by
    by_cases hlt : a0 < s
    · exact Int.mul_pos (by omega) (by omega)
    · have hgt : s < a0 := by omega
      have hneg : 0 < -(s - a0) := by omega
      have hm := Int.mul_pos hneg hneg
      rw [Int.neg_mul_neg] at hm
      exact hm
  have hfac_pos : 0 < 4 * (B * B) * ((s - a0) * (s - a0)) * s_w :=
    Int.mul_pos (Int.mul_pos (Int.mul_pos (by decide) (Int.mul_pos hB hB)) hdiff_sq_pos) hs_w
  have h1 : (c_w * q_w) * (4 * (B * B) * ((s - a0) * (s - a0)) * s_w) ≤
      (4 * c_w * C1 * D * B * ((s - a0) * (s - a0))) * N := by
    have hm1 := Int.mul_le_mul_of_nonneg_left h_wit hc_w
    have hm2 := Int.mul_le_mul_of_nonneg_right hm1
      (Int.mul_nonneg (Int.mul_nonneg (by decide : (0 : Int) ≤ 4) (by omega)) (by omega) :
        0 ≤ 4 * B * ((s - a0) * (s - a0)))
    calc
      (c_w * q_w) * (4 * (B * B) * ((s - a0) * (s - a0)) * s_w)
          = (c_w * (q_w * B * s_w)) * (4 * B * ((s - a0) * (s - a0))) := by ac_rfl
      _ ≤ (c_w * (C1 * N * D)) * (4 * B * ((s - a0) * (s - a0))) := hm2
      _ = (4 * c_w * C1 * D * B * ((s - a0) * (s - a0))) * N := by ac_rfl
  have h2 : (4 * c_w * C1 * D * B * ((s - a0) * (s - a0))) * N ≤
      (3 * a0 * (D - a0) * (N * N)) * s_w := by
    have hm := Int.mul_le_mul_of_nonneg_right h_cross (by omega : 0 ≤ N)
    calc
      (4 * c_w * C1 * D * B * ((s - a0) * (s - a0))) * N
          ≤ (3 * N * a0 * (D - a0) * s_w) * N := hm
      _ = (3 * a0 * (D - a0) * (N * N)) * s_w := by ac_rfl
  have h3 : (3 * a0 * (D - a0) * (N * N)) * s_w <
      (q_noisy : Int) * (4 * (B * B) * ((s - a0) * (s - a0)) * s_w) := by
    have hm := Int.mul_lt_mul_of_pos_right hlb hs_w
    calc
      (3 * a0 * (D - a0) * (N * N)) * s_w
          < (4 * (q_noisy : Int) * (B * B) * ((s - a0) * (s - a0))) * s_w := hm
      _ = (q_noisy : Int) * (4 * (B * B) * ((s - a0) * (s - a0)) * s_w) := by ac_rfl
  have htot : (c_w * q_w) * (4 * (B * B) * ((s - a0) * (s - a0)) * s_w) <
      (q_noisy : Int) * (4 * (B * B) * ((s - a0) * (s - a0)) * s_w) :=
    Int.lt_of_le_of_lt (Int.le_trans h1 h2) h3
  by_cases hlt : c_w * q_w < (q_noisy : Int)
  · exact hlt
  · have hge : (q_noisy : Int) ≤ c_w * q_w := by omega
    have hmul := Int.mul_le_mul_of_nonneg_right hge (by omega : 0 ≤ 4 * (B * B) * ((s - a0) * (s - a0)) * s_w)
    omega

/-! Concrete satisfiability witnesses for the information-theoretic bounds. -/

/-- Witness: At alpha=5%, s=80%, eps=1% (N=100, B=1, D=100), ANY 95%/5% rule needs q > 633. -/
theorem witness_le_cam_lower_95 (q : Nat) (T : List Bool → Bool)
    (hFP : 20 * falsePosMass (100 * 5) (100 * 100) q T ≤ (100 * 100) ^ q)
    (hFN : 20 * falseNegMass (100 * 5 + 1 * (80 - 5)) (100 * 100) q T ≤ (100 * 100) ^ q) :
    633 < (q : Int) := by
  have h := noisy_fleet_it_lower_bound_95 100 1 5 80 100 q T (by decide) (by decide) (by decide) hFP hFN
  omega

/-- Witness: Exact 1-bit chi-squared tensorization at a0=5, a1=10, D=100, q=2. -/
theorem witness_chi2_tensor_example :
    sumBits 2 (fun xs => compPmf 5 100 xs * ((pmf 10 100 xs - pmf 5 100 xs) * (pmf 10 100 xs - pmf 5 100 xs))) =
      100 ^ 2 * ((5 * (100 - 5) + (10 - 5) * (10 - 5)) ^ 2 - (5 * (100 - 5)) ^ 2) :=
  chi2_tensorization_exact 5 10 100 2

/-- Witness: Unconditional separation at eps=0.1% (N=1000, B=1), alpha=5%, s=80%, s_w=95%, c_w=5, C1=3. -/
theorem witness_unconditional_separation (q_noisy : Nat) (T : List Bool → Bool)
    (hFP : 20 * falsePosMass (1000 * 5) (1000 * 100) q_noisy T ≤ (1000 * 100) ^ q_noisy)
    (hFN : 20 * falseNegMass (1000 * 5 + 1 * (80 - 5)) (1000 * 100) q_noisy T ≤ (1000 * 100) ^ q_noisy) :
    5 * 3157 < (q_noisy : Int) :=
  unconditional_witness_separation_95 1000 1 5 80 100 5 3 95 3157 q_noisy T
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
    hFP hFN (by decide) (by decide)

/--
  Certified End-to-End Unconditional Separation at 95%/5%:
  Chains `ChernoffAndWitness.witness_zero_fp_sublinear` (at t = 5, proving BOTH exact 0 FP
  and miss probability <= 2^(-5) = 1/32 < 5% in q_w = 5 * m queries, with NO free h_wit premise!)
  directly against `noisy_fleet_it_lower_bound_95` (for ANY fixed-length i.i.d. with-replacement
  binary transcript rule T : List Bool -> Bool clearing 95%/5%).
-/
theorem unconditional_witness_separation_certified_95
    (N B a0 s D c_w s_w m q_noisy : Nat) (T : List Bool → Bool)
    (hB_pos : 0 < B) (hBN : B ≤ N) (ha0_pos : 0 < a0) (ha0D : a0 < D)
    (hsD : s_w ≤ D) (hgap : a0 ≠ s) (hm : 1 ≤ m)
    (hcov : D * N ≤ m * (s_w * B))
    (hFP : 20 * falsePosMass ((N : Int) * (a0 : Int)) ((N : Int) * (D : Int)) q_noisy T ≤
      ((N : Int) * (D : Int)) ^ q_noisy)
    (hFN : 20 * falseNegMass ((N : Int) * (a0 : Int) + (B : Int) * ((s : Int) - (a0 : Int)))
      ((N : Int) * (D : Int)) q_noisy T ≤ ((N : Int) * (D : Int)) ^ q_noisy)
    (h_cross : 20 * (c_w : Int) * (m : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))) ≤
      3 * (a0 : Int) * ((D : Int) - (a0 : Int)) * ((N : Int) * (N : Int))) :
    JudgeAwareAudit.upper 0 (D : Int) (5 * m) 1 = 0 ∧
    (D * N - s_w * B) ^ (5 * m) * 2 ^ 5 ≤ (D * N) ^ (5 * m) ∧
    (c_w : Int) * ((5 * m : Nat) : Int) < (q_noisy : Int) := by
  have hw := ChernoffAndWitness.witness_zero_fp_sublinear N B D s_w m 5 hBN hsD hm hcov
  have hlb := noisy_fleet_it_lower_bound_95 (N : Int) (B : Int) (a0 : Int) (s : Int) (D : Int)
    q_noisy T (by omega) (by omega) (by omega) hFP hFN
  have hdiff_sq_pos : 0 < ((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int)) := by
    by_cases hlt : (a0 : Int) < (s : Int)
    · exact Int.mul_pos (by omega) (by omega)
    · have hneg : 0 < -((s : Int) - (a0 : Int)) := by omega
      have hmul := Int.mul_pos hneg hneg
      rw [Int.neg_mul_neg] at hmul
      exact hmul
  have hfac_pos : 0 < 4 * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))) :=
    Int.mul_pos (Int.mul_pos (by decide) (Int.mul_pos (by omega) (by omega))) hdiff_sq_pos
  have hL : (c_w : Int) * ((5 * m : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int)))) =
      20 * (c_w : Int) * (m : Int) * ((B : Int) * (B : Int)) *
      (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))) := by
    have h5m : ((5 * m : Nat) : Int) = 5 * (m : Int) := by omega
    have h20 : (5 : Int) * 4 = 20 := by decide
    rw [h5m]
    calc
      (c_w : Int) * (5 * (m : Int)) * (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))))
          = (5 * 4) * (c_w : Int) * (m : Int) * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))) := by ac_rfl
      _ = 20 * (c_w : Int) * (m : Int) * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))) := by rw [h20]
  have hR : 4 * (q_noisy : Int) * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))) =
      (q_noisy : Int) * (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int)))) := by
    ac_rfl
  have htot : (c_w : Int) * ((5 * m : Nat) : Int) *
      (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int)))) <
      (q_noisy : Int) * (4 * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int)))) := by
    rw [hL, ← hR]
    exact Int.lt_of_le_of_lt h_cross hlb
  have hsep : (c_w : Int) * ((5 * m : Nat) : Int) < (q_noisy : Int) := by
    by_cases hlt : (c_w : Int) * ((5 * m : Nat) : Int) < (q_noisy : Int)
    · exact hlt
    · have hge : (q_noisy : Int) ≤ (c_w : Int) * ((5 * m : Nat) : Int) := by omega
      have hmul := Int.mul_le_mul_of_nonneg_right hge (by omega : 0 ≤ 4 * ((B : Int) * (B : Int)) * (((s : Int) - (a0 : Int)) * ((s : Int) - (a0 : Int))))
      omega
  exact ⟨hw.1, hw.2, hsep⟩

/-- Concrete certified separation instance at eps=0.01% (N=10000, B=1, alpha=5%, s=80%, s_w=95%, c_w=5, m=10527). -/
theorem witness_certified_separation_95 (q_noisy : Nat) (T : List Bool → Bool)
    (hFP : 20 * falsePosMass ((10000 : Int) * 5) ((10000 : Int) * 100) q_noisy T ≤
      ((10000 : Int) * 100) ^ q_noisy)
    (hFN : 20 * falseNegMass ((10000 : Int) * 5 + (1 : Int) * (80 - 5))
      ((10000 : Int) * 100) q_noisy T ≤ ((10000 : Int) * 100) ^ q_noisy) :
    JudgeAwareAudit.upper 0 100 (5 * 10527) 1 = 0 ∧
    (100 * 10000 - 95 * 1) ^ (5 * 10527) * 2 ^ 5 ≤ (100 * 10000) ^ (5 * 10527) ∧
    (5 : Int) * ((5 * 10527 : Nat) : Int) < (q_noisy : Int) :=
  unconditional_witness_separation_certified_95 10000 1 5 80 100 5 95 10527 q_noisy T
    (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
    (by decide) hFP hFN (by decide)

end SublinearOversight.InformationLowerBound
