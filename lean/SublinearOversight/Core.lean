/-
  SublinearOversight.Core

  Exact finite-sample natural-number guarantees and impossibility bounds for
  sublinear scalable oversight under idealized and noisy human/LLM judges.

  Model:
    - An agent output consists of N atomic checkable units (N > 0).
    - B units are defective (0 <= B <= N).
    - A judge detects a queried defective unit with sensitivity ratio s / D
      (0 <= s <= D, D > 0; false-negative rate beta = 1 - s / D).
    - Each uniform random query misses with exact rational probability
      (D * N - s * B) / (D * N).
    - For q independent non-adaptive (1-parallel-round) queries, the exact
      miss probability is (D * N - s * B) ^ q / (D * N) ^ q.
-/

namespace SublinearOversight

private theorem nat_pow_le_pow_left {x y : Nat} (h : x ≤ y) : ∀ q : Nat, x ^ q ≤ y ^ q
  | 0 => Nat.le_refl 1
  | q + 1 => by
    rw [Nat.pow_succ, Nat.pow_succ]
    exact Nat.mul_le_mul (nat_pow_le_pow_left h q) h

private theorem nat_pow_lt_pow_left {x y : Nat} (h : x < y) :
    ∀ {q : Nat}, 0 < q → x ^ q < y ^ q
  | 0, hq => absurd hq (Nat.lt_irrefl 0)
  | 1, _ => by simpa using h
  | q + 2, _ => by
    have ih : x ^ (q + 1) < y ^ (q + 1) := nat_pow_lt_pow_left h (Nat.succ_pos q)
    have hy : 0 < y := Nat.lt_of_le_of_lt (Nat.zero_le x) h
    have hyq : 0 < y ^ (q + 1) := Nat.pow_pos hy
    rw [Nat.pow_succ, Nat.pow_succ]
    calc
      x ^ (q + 1) * x ≤ x ^ (q + 1) * y := Nat.mul_le_mul_left _ (Nat.le_of_lt h)
      _ < y ^ (q + 1) * y := Nat.mul_lt_mul_of_pos_right ih hy

/-- Bernoulli lower bound for (a + 1)^k in exact natural-number arithmetic. -/
theorem bernoulli_succ_pow (a k : Nat) (hk : 1 ≤ k) :
    a ^ k + k * a ^ (k - 1) ≤ (a + 1) ^ k := by
  induction k with
  | zero => omega
  | succ n ih =>
    cases n with
    | zero =>
      simp
    | succ m =>
      have ihm : a ^ (m + 1) + (m + 1) * a ^ m ≤ (a + 1) ^ (m + 1) := ih (by omega)
      have hmul : (a ^ (m + 1) + (m + 1) * a ^ m) * (a + 1) ≤ (a + 1) ^ (m + 1) * (a + 1) :=
        Nat.mul_le_mul_right (a + 1) ihm
      rw [← Nat.pow_succ] at hmul
      have hexp :
          a ^ (m + 2) + (m + 2) * a ^ (m + 1) + (m + 1) * a ^ m
            = (a ^ (m + 1) + (m + 1) * a ^ m) * (a + 1) := by
        calc
          a ^ (m + 2) + (m + 2) * a ^ (m + 1) + (m + 1) * a ^ m
              = a ^ (m + 1) * a + (a ^ (m + 1) + (m + 1) * a ^ (m + 1)) + (m + 1) * a ^ m := by
                rw [Nat.pow_succ a (m + 1), show m + 2 = 1 + (m + 1) by omega, Nat.add_mul, Nat.one_mul]
          _ = a ^ (m + 1) * a + a ^ (m + 1) + (m + 1) * a ^ m * a + (m + 1) * a ^ m := by
                rw [Nat.pow_succ a m, ← Nat.mul_assoc]
                omega
          _ = (a ^ (m + 1) + (m + 1) * a ^ m) * a + (a ^ (m + 1) + (m + 1) * a ^ m) * 1 := by
                have hadd : (a ^ (m + 1) + (m + 1) * a ^ m) * a = a ^ (m + 1) * a + (m + 1) * a ^ m * a :=
                  Nat.add_mul (a ^ (m + 1)) ((m + 1) * a ^ m) a
                rw [hadd, Nat.mul_one]
                omega
          _ = (a ^ (m + 1) + (m + 1) * a ^ m) * (a + 1) := by
                rw [← Nat.mul_add]
      have hsub : m + 1 + 1 - 1 = m + 1 := by omega
      have hsucc : (a + 1) ^ (m + 1 + 1) = (a + 1) ^ (m + 1).succ := rfl
      rw [hsub, hsucc]
      have hle : a ^ (m + 2) + (m + 2) * a ^ (m + 1) ≤ (a + 1) ^ (m + 1).succ := by omega
      simpa using hle

/-- Exact finite-sample inequality ((m - 1) / m)^m <= 1 / 2 for every m >= 1. -/
theorem one_sub_inv_pow_le_half (m : Nat) (hm : 1 ≤ m) :
    (m - 1) ^ m * 2 ≤ m ^ m := by
  cases m with
  | zero => omega
  | succ a =>
    have hb := bernoulli_succ_pow a (a + 1) (by omega)
    have hsub : a + 1 - 1 = a := by omega
    rw [hsub] at hb ⊢
    have hpow : a ^ (a + 1) = a * a ^ a := by
      rw [Nat.pow_succ, Nat.mul_comm]
    have hstep : a ^ (a + 1) * 2 ≤ a ^ (a + 1) + (a + 1) * a ^ a := by
      have hle : a * a ^ a ≤ (a + 1) * a ^ a := Nat.mul_le_mul_right (a ^ a) (by omega)
      omega
    exact Nat.le_trans hstep hb

/-- Iterated exponential decay: ((m - 1) / m)^(t * m) <= 2^(-t) for m >= 1. -/
theorem one_sub_inv_pow_le_inv_pow2 (m t : Nat) (hm : 1 ≤ m) :
    (m - 1) ^ (t * m) * 2 ^ t ≤ m ^ (t * m) := by
  induction t with
  | zero => simp
  | succ k ih =>
    have hhalf := one_sub_inv_pow_le_half m hm
    have hmul :
        ((m - 1) ^ (k * m) * 2 ^ k) * ((m - 1) ^ m * 2) ≤ m ^ (k * m) * m ^ m :=
      Nat.mul_le_mul ih hhalf
    have hkm : (k + 1) * m = k * m + m := by
      rw [Nat.add_mul, Nat.one_mul]
    rw [hkm, Nat.pow_add, Nat.pow_add, Nat.pow_succ]
    calc
      (m - 1) ^ (k * m) * (m - 1) ^ m * (2 ^ k * 2)
          = ((m - 1) ^ (k * m) * 2 ^ k) * ((m - 1) ^ m * 2) := by
            ac_rfl
      _ ≤ m ^ (k * m) * m ^ m := hmul
      _ = m ^ (k * m + m) := (Nat.pow_add m (k * m) m).symm

/--
  Regime A (Sublinear Scalable Oversight Guarantee under a Noisy Judge):
  If an output of size N > 0 has B <= N defects, the judge has sensitivity s / D
  (s <= D), and m >= 1 satisfies D * N <= m * (s * B) (for example, B >= N / E
  and m = ceil(D * E / s)), then q = t * m non-adaptive uniform queries achieve
  miss probability at most 2^(-t), independent of N.
-/
theorem sublinear_noisy_audit_bound
    (N B D s m t : Nat)
    (hB : B ≤ N) (hsD : s ≤ D) (hm : 1 ≤ m)
    (hcov : D * N ≤ m * (s * B)) :
    (D * N - s * B) ^ (t * m) * 2 ^ t ≤ (D * N) ^ (t * m) := by
  have hsBN : s * B ≤ D * N := Nat.mul_le_mul hsD hB
  have h1 : (D * N - s * B) * m ≤ (m - 1) * (D * N) := by
    rw [Nat.sub_mul]
    have hcomm : s * B * m = m * (s * B) := Nat.mul_comm _ _
    have hm1 : (m - 1) * (D * N) = D * N * m - D * N := by
      rw [Nat.sub_mul, Nat.one_mul, Nat.mul_comm]
    rw [hcomm, hm1]
    exact Nat.sub_le_sub_left hcov (D * N * m)
  have hpow : ((D * N - s * B) * m) ^ (t * m) ≤ ((m - 1) * (D * N)) ^ (t * m) :=
    nat_pow_le_pow_left h1 (t * m)
  rw [Nat.mul_pow, Nat.mul_pow] at hpow
  have h2 := one_sub_inv_pow_le_inv_pow2 m t hm
  have hcombined :
      ((D * N - s * B) ^ (t * m) * 2 ^ t) * m ^ (t * m)
        ≤ (D * N) ^ (t * m) * m ^ (t * m) := by
    calc
      ((D * N - s * B) ^ (t * m) * 2 ^ t) * m ^ (t * m)
          = ((D * N - s * B) ^ (t * m) * m ^ (t * m)) * 2 ^ t := by ac_rfl
      _ ≤ ((m - 1) ^ (t * m) * (D * N) ^ (t * m)) * 2 ^ t :=
            Nat.mul_le_mul_right (2 ^ t) hpow
      _ = ((m - 1) ^ (t * m) * 2 ^ t) * (D * N) ^ (t * m) := by ac_rfl
      _ ≤ m ^ (t * m) * (D * N) ^ (t * m) := Nat.mul_le_mul_right _ h2
      _ = (D * N) ^ (t * m) * m ^ (t * m) := Nat.mul_comm _ _
  have hmpos : 0 < m ^ (t * m) := Nat.pow_pos (Nat.lt_of_lt_of_le (Nat.zero_lt_one) hm)
  exact Nat.le_of_mul_le_mul_right hcombined hmpos

/-- Bernoulli lower bound: (1 - 1/N)^q >= 1 - q/N in exact Nat form. -/
theorem bernoulli_sub_one_lb (N q : Nat) (hq : q ≤ N) :
    (N - q) * N ^ q ≤ (N - 1) ^ q * N := by
  induction q with
  | zero => simp
  | succ k ih =>
    have ihk : (N - k) * N ^ k ≤ (N - 1) ^ k * N := ih (by omega)
    have hstep : (N - (k + 1)) * N ≤ (N - 1) * (N - k) := by
      let r := N - (k + 1)
      have hdecomp : N = r + k + 1 := by omega
      have hN1 : N - 1 = r + k := by omega
      have hNk : N - k = r + 1 := by omega
      rw [hN1, hNk]
      calc
        r * N = r * (r + k + 1) := by rw [← hdecomp]
        _ = r * r + r * k + r := by rw [Nat.mul_add, Nat.mul_add, Nat.mul_one]
        _ ≤ r * r + r * k + r + k := Nat.le_add_right _ k
        _ = (r + k) * (r + 1) := by
          rw [Nat.add_mul, Nat.mul_add, Nat.mul_add, Nat.mul_one, Nat.mul_one]
          have hc : k * r = r * k := Nat.mul_comm k r
          omega
    calc
      (N - (k + 1)) * N ^ (k + 1)
          = ((N - (k + 1)) * N) * N ^ k := by rw [Nat.pow_succ]; ac_rfl
      _ ≤ ((N - 1) * (N - k)) * N ^ k := Nat.mul_le_mul_right (N ^ k) hstep
      _ = (N - 1) * ((N - k) * N ^ k) := by ac_rfl
      _ ≤ (N - 1) * ((N - 1) ^ k * N) := Nat.mul_le_mul_left (N - 1) ihk
      _ = (N - 1) ^ (k + 1) * N := by rw [Nat.pow_succ]; ac_rfl

/--
  Regime B (Omega(N) Impossibility for a Single Hidden Bug):
  When B = 1, even a perfect noiseless judge (s = D) making q <= N / 2 uniform
  random queries misses the defect with probability at least 1 / 2.
-/
theorem single_bug_linear_lower_bound (N q : Nat) (hN : 0 < N) (hq : 2 * q ≤ N) :
    N ^ q ≤ 2 * (N - 1) ^ q := by
  have hlb := bernoulli_sub_one_lb N q (by omega)
  have h2lb : 2 * ((N - q) * N ^ q) ≤ 2 * ((N - 1) ^ q * N) :=
    Nat.mul_le_mul_left 2 hlb
  have hNle : N ≤ 2 * (N - q) := by omega
  have hcombined : N ^ q * N ≤ (2 * (N - 1) ^ q) * N := by
    calc
      N ^ q * N = N * N ^ q := Nat.mul_comm _ _
      _ ≤ (2 * (N - q)) * N ^ q := Nat.mul_le_mul_right (N ^ q) hNle
      _ = 2 * ((N - q) * N ^ q) := by ac_rfl
      _ ≤ 2 * ((N - 1) ^ q * N) := h2lb
      _ = (2 * (N - 1) ^ q) * N := by ac_rfl
  exact Nat.le_of_mul_le_mul_right hcombined hN

/--
  Regime B -> Regime A Bridge (Error Amplification via Locally Checkable Encoding):
  If an encoding guarantees that any faulty output induces at least B' >= N' / E
  local check violations, then q = t * m non-adaptive queries with D * E <= m * s
  restore miss probability <= 2^(-t), independent of N'.
-/
theorem error_amplification_restores_sublinear
    (N' B' E D s m t : Nat)
    (hB' : B' ≤ N') (hsD : s ≤ D) (hm : 1 ≤ m)
    (hamp : N' ≤ E * B') (hscale : D * E ≤ m * s) :
    (D * N' - s * B') ^ (t * m) * 2 ^ t ≤ (D * N') ^ (t * m) := by
  have hcov : D * N' ≤ m * (s * B') := by
    calc
      D * N' ≤ D * (E * B') := Nat.mul_le_mul_left D hamp
      _ = (D * E) * B' := by ac_rfl
      _ ≤ (m * s) * B' := Nat.mul_le_mul_right B' hscale
      _ = m * (s * B') := by ac_rfl
  exact sublinear_noisy_audit_bound N' B' D s m t hB' hsD hm hcov

/-- Judge blind spot: when sensitivity s = 0, miss probability equals 1 for every q. -/
theorem blind_spot_zero_detection (N B D q : Nat) :
    (D * N - 0 * B) ^ q = (D * N) ^ q := by
  simp

/-- Noise degradation: strictly lower judge sensitivity strictly increases miss probability. -/
theorem noisy_judge_strictly_higher_miss
    (N B D s₁ s₂ q : Nat)
    (hB : 0 < B) (hBN : B ≤ N) (hs : s₂ < s₁) (hs₁D : s₁ ≤ D) (hq : 0 < q) :
    (D * N - s₁ * B) ^ q < (D * N - s₂ * B) ^ q := by
  have h1 : s₂ * B < s₁ * B := Nat.mul_lt_mul_of_pos_right hs hB
  have h2 : s₁ * B ≤ D * N := Nat.mul_le_mul hs₁D hBN
  have hbase : D * N - s₁ * B < D * N - s₂ * B := by omega
  exact nat_pow_lt_pow_left hbase hq

/-- Concrete satisfiability witness for sublinear_noisy_audit_bound (N=10000, B=1000, s/D=8/10, q=91, miss <= 1/128). -/
theorem witness_sublinear_noisy_audit :
    (10 * 10000 - 8 * 1000) ^ (7 * 13) * 2 ^ 7 ≤ (10 * 10000) ^ (7 * 13) :=
  sublinear_noisy_audit_bound 10000 1000 10 8 13 7 (by omega) (by omega) (by omega) (by omega)

/-- Concrete satisfiability witness for single_bug_linear_lower_bound (N=10000, q=5000, miss >= 1/2). -/
theorem witness_single_bug_lb :
    10000 ^ 5000 ≤ 2 * (10000 - 1) ^ 5000 :=
  single_bug_linear_lower_bound 10000 5000 (by omega) (by omega)

/-- Concrete satisfiability witness for error_amplification_restores_sublinear (E=10, s/D=8/10, m=13, t=7). -/
theorem witness_error_amplification :
    (10 * 10000 - 8 * 1000) ^ (7 * 13) * 2 ^ 7 ≤ (10 * 10000) ^ (7 * 13) :=
  error_amplification_restores_sublinear 10000 1000 10 10 8 13 7
    (by omega) (by omega) (by omega) (by omega) (by omega)

end SublinearOversight
