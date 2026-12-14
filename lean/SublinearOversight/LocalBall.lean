/-
  SublinearOversight.LocalBall

  Lean 4 v3 theorems closing the Differential Testing (DT) -> Lean loop for
  Assumption A1 (Parnas-Ron specification/definition dependency-radius cost).

  Model:
    - Lean verifies proofs mechanically, so auditing one theorem statement v
      reads only v and its transitive definition read-cone B(v) of radius r
      in a specification-definition dependency graph of maximum out-degree Δ.
    - Proves exact geometric local-ball bounds, sublinearity condition for
      Parnas-Ron auditing, hub-cone linear blowup (explaining why within-file
      atomic auditing fails), and hierarchical cross-module sublinearity.
-/

namespace SublinearOversight

/-- Upper bound on the number of nodes in a radius-r tree/ball of max out-degree Δ. -/
def ballBound (Δ : Nat) : Nat → Nat
  | 0 => 1
  | r + 1 => 1 + Δ * ballBound Δ r

/-- Linear-chain case (Δ = 1): a radius-r read-cone contains r + 1 nodes. -/
theorem ballBound_deg_one (r : Nat) : ballBound 1 r = r + 1 := by
  induction r with
  | zero => rfl
  | succ k ih =>
    simp only [ballBound, ih, Nat.one_mul]
    omega

/-- Exact geometric-series identity: (Δ - 1) * ballBound Δ r + 1 = Δ^(r + 1) for Δ >= 2. -/
theorem ballBound_geom_identity (Δ r : Nat) (hΔ : 2 ≤ Δ) :
    (Δ - 1) * ballBound Δ r + 1 = Δ ^ (r + 1) := by
  induction r with
  | zero =>
    simp [ballBound]
    omega
  | succ k ih =>
    simp only [ballBound]
    have hpow : Δ ^ (k + 2) = Δ ^ (k + 1) * Δ := Nat.pow_succ Δ (k + 1)
    rw [hpow, ← ih]
    have h1 : (Δ - 1) * (1 + Δ * ballBound Δ k) + 1 =
        (Δ - 1) + (Δ - 1) * (Δ * ballBound Δ k) + 1 := by
      rw [Nat.mul_add, Nat.mul_one]
    have h2 : ((Δ - 1) * ballBound Δ k + 1) * Δ =
        (Δ - 1) * ballBound Δ k * Δ + Δ := by
      rw [Nat.add_mul, Nat.one_mul]
    have hc : (Δ - 1) * (Δ * ballBound Δ k) = (Δ - 1) * ballBound Δ k * Δ := by ac_rfl
    rw [h1, h2, hc]
    omega

/--
  Parnas-Ron Sublinear Context-Audit Bound:
  Auditing q theorem statements, each requiring its radius-r definition cone
  of size at most ballBound Δ r, stays strictly sublinear (< N) whenever
  q * Δ^(r + 1) <= (Δ - 1) * N (for Δ >= 2 and q > 0).
-/
theorem parnas_ron_total_reads_sublinear
    (q Δ r N : Nat) (hΔ : 2 ≤ Δ) (hq : 0 < q)
    (hN : q * Δ ^ (r + 1) ≤ (Δ - 1) * N) :
    q * ballBound Δ r < N := by
  have hgeom := ballBound_geom_identity Δ r hΔ
  have hlt1 : (Δ - 1) * ballBound Δ r < Δ ^ (r + 1) := by omega
  have hlt2 : q * ((Δ - 1) * ballBound Δ r) < q * Δ ^ (r + 1) :=
    Nat.mul_lt_mul_of_pos_left hlt1 hq
  have hlt3 : (Δ - 1) * (q * ballBound Δ r) < (Δ - 1) * N := by
    have hcomm : (Δ - 1) * (q * ballBound Δ r) = q * ((Δ - 1) * ballBound Δ r) := by ac_rfl
    rw [hcomm]
    exact Nat.lt_of_lt_of_le hlt2 hN
  exact Nat.lt_of_mul_lt_mul_left hlt3

/--
  Hub Blowup Barrier (Within-File Failure of A1):
  If a high-fan-in core definition forces every audited theorem statement's
  read-cone to have size B_min >= N / c, then q non-deduplicated statement
  audits cost at least (q / c) * N reads (linear in N per query).
-/
theorem hub_cone_linear_blowup
    (q B_min c N : Nat) (hhub : N ≤ c * B_min) :
    q * N ≤ c * (q * B_min) := by
  calc
    q * N ≤ q * (c * B_min) := Nat.mul_le_mul_left q hhub
    _ = c * (q * B_min) := by ac_rfl

/--
  Hierarchical Module-Level Sublinearity:
  Across M independent specification modules each containing at most L declarations
  (total corpus size N = M * L), auditing q < M randomly sampled modules reads
  strictly fewer than N declarations (fraction q / M of the corpus).
-/
theorem hierarchical_module_sublinear
    (q L M : Nat) (hM : q < M) (hL : 0 < L) :
    q * L < M * L :=
  Nat.mul_lt_mul_of_pos_right hM hL

/-- Concrete witness: Δ = 3, r = 2 => ballBound 3 2 = 13 (1 + 3 + 9). -/
theorem witness_ballBound_d3_r2 : ballBound 3 2 = 13 := rfl

/-- Concrete witness: q = 50 sampled specs, Δ = 3, r = 2, N = 10000 decls => total reads < 10000. -/
theorem witness_parnas_ron_sublinear : 50 * ballBound 3 2 < 10000 :=
  parnas_ron_total_reads_sublinear 50 3 2 10000 (by omega) (by omega) (by omega)

/-- Concrete witness: within-file hub covering >= 1/2 of N = 20 defs => 5 queries read >= 5 * 20 / 2. -/
theorem witness_hub_blowup : 5 * 20 ≤ 2 * (5 * 10) :=
  hub_cone_linear_blowup 5 10 2 20 (by omega)

/-- Concrete witness: hierarchical audit of q = 50 out of M = 896 VeriBench modules (L = 10 decls/module). -/
theorem witness_hierarchical_module : 50 * 10 < 896 * 10 :=
  hierarchical_module_sublinear 50 10 896 (by omega) (by omega)

end SublinearOversight
