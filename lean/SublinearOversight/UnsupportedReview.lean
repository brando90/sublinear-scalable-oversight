/-!
# Review of unsupported specifications

A row is one equally likely seed, a column one possible placement of omissions.
`clean s` means the auditor accepts a clean input. `miss s p` means it accepts
despite placement `p`. We impose a lower bound on misses for each accepting
clean path and an upper bound for each placement, without independence.

The application to H unsupported files and B omissions takes M = choose(H,B)
and L = choose(H-r,B). The reduction from indistinguishable adaptive paths to
this row bound, including the subset count, is external to the finite proof.
-/

namespace SublinearOversight.UnsupportedReview

private theorem insert_row (s : Nat) (ss ps : List Nat) (miss : Nat → Nat → Bool) :
    (ps.map fun p => (s :: ss).countP (fun i => miss i p)).sum =
      ps.countP (miss s) + (ps.map fun p => ss.countP (fun i => miss i p)).sum := by
  induction ps with
  | nil => simp
  | cons p ps ih =>
    simp only [List.map_cons, List.sum_cons, ih]
    simp only [List.countP_cons]
    omega

private theorem count_by_columns (ss ps : List Nat) (miss : Nat → Nat → Bool) :
    (ss.map fun s => ps.countP (miss s)).sum =
      (ps.map fun p => ss.countP (fun i => miss i p)).sum := by
  induction ss with
  | nil => simp [List.map_const']
  | cons s ss ih =>
    rw [List.map_cons, List.sum_cons, ih, insert_row]

private theorem row_lower (ss ps : List Nat) (clean : Nat → Bool) (miss : Nat → Nat → Bool)
    (L : Nat) (h : ∀ s ∈ ss, clean s = true → L ≤ ps.countP (miss s)) :
    ss.countP clean * L ≤ (ss.map fun s => ps.countP (miss s)).sum := by
  induction ss with
  | nil => simp
  | cons s ss ih =>
    have tail := ih (fun i hi => h i (List.mem_cons_of_mem s hi))
    rw [List.countP_cons, Nat.add_mul, List.map_cons, List.sum_cons]
    by_cases hs : clean s = true
    · have head := h s (by simp) hs
      rw [ite_eq_left hs, Nat.one_mul]
      omega
    · rw [ite_eq_right hs, Nat.zero_mul]
      omega

private theorem column_upper (ss ps : List Nat) (miss : Nat → Nat → Bool)
    (h : ∀ p ∈ ps, 20 * ss.countP (fun s => miss s p) ≤ ss.length) :
    20 * (ps.map fun p => ss.countP (fun s => miss s p)).sum ≤ ss.length * ps.length := by
  induction ps with
  | nil => simp
  | cons p ps ih =>
    have head := h p (by simp)
    have tail := ih (fun j hj => h j (List.mem_cons_of_mem p hj))
    rw [List.map_cons, List.sum_cons, List.length_cons, Nat.mul_add, Nat.mul_succ]
    omega

/-- Count seed–placement misses twice. If at least k/20 of the seeds accept
    clean input and each placement is missed by at most 1/20, then kL ≤ M. -/
private theorem incidence_bound (n M L k : Nat) (clean : Nat → Bool) (miss : Nat → Nat → Bool)
    (hn : 0 < n) (hc : k * n ≤ 20 * (List.range n).countP clean)
    (hr : ∀ s < n, clean s = true → L ≤ (List.range M).countP (miss s))
    (hp : ∀ p < M, 20 * (List.range n).countP (fun s => miss s p) ≤ n) :
    k * L ≤ M := by
  have rows := row_lower (List.range n) (List.range M) clean miss L
    (fun s hs => hr s (List.mem_range.mp hs))
  rw [count_by_columns] at rows
  have cols := column_upper (List.range n) (List.range M) miss
    (fun p h => by simpa using hp p (List.mem_range.mp h))
  rw [List.length_range, List.length_range] at cols
  apply Nat.le_of_mul_le_mul_left _ hn
  calc
    n * (k * L) = k * n * L := by rw [Nat.mul_comm k n, Nat.mul_assoc]
    _ ≤ 20 * (List.range n).countP clean * L := Nat.mul_le_mul_right L hc
    _ = 20 * ((List.range n).countP clean * L) := Nat.mul_assoc _ _ _
    _ ≤ n * M := Nat.le_trans (Nat.mul_le_mul_left 20 rows) cols

/-- At most 5% clean rejection and at least 95% detection per placement. -/
theorem review_bound_95 (n M L : Nat) (clean : Nat → Bool) (miss : Nat → Nat → Bool)
    (hn : 0 < n) (hc : 19 * n ≤ 20 * (List.range n).countP clean)
    (hr : ∀ s < n, clean s = true → L ≤ (List.range M).countP (miss s))
    (hp : ∀ p < M, 20 * (List.range n).countP (fun s => miss s p) ≤ n) :
    19 * L ≤ M :=
  incidence_bound n M L 19 clean miss hn hc hr hp

/-- With zero clean rejection every row must meet the miss lower bound. -/
theorem review_bound_zero_alarm (n M L : Nat) (miss : Nat → Nat → Bool)
    (hn : 0 < n)
    (hr : ∀ s < n, L ≤ (List.range M).countP (miss s))
    (hp : ∀ p < M, 20 * (List.range n).countP (fun s => miss s p) ≤ n) :
    20 * L ≤ M :=
  incidence_bound n M L 20 (fun _ => true) miss hn (by simp) (fun s hs _ => hr s hs) hp

/-- For one hidden omission, at least H-r singleton placements evade each
    accepting clean path. The bound holds also when the budget exceeds H. -/
theorem singleton_review_95 (n H r : Nat) (clean : Nat → Bool) (miss : Nat → Nat → Bool)
    (hn : 0 < n) (hc : 19 * n ≤ 20 * (List.range n).countP clean)
    (hr : ∀ s < n, clean s = true → H - r ≤ (List.range H).countP (miss s))
    (hp : ∀ p < H, 20 * (List.range n).countP (fun s => miss s p) ≤ n) :
    18 * H ≤ 19 * r := by
  have := review_bound_95 n H (H - r) clean miss hn hc hr hp
  omega

/-- Singleton placement bound when clean rejection is forbidden. -/
theorem singleton_review_zero_alarm (n H r : Nat) (miss : Nat → Nat → Bool)
    (hn : 0 < n)
    (hr : ∀ s < n, H - r ≤ (List.range H).countP (miss s))
    (hp : ∀ p < H, 20 * (List.range n).countP (fun s => miss s p) ≤ n) :
    19 * H ≤ 20 * r := by
  have := review_bound_zero_alarm n H (H - r) miss hn hr hp
  omega

/-- Both bounds are attained at positive miss counts. Of 20 seeds, the first
    19 accept clean input for H=19, r=18. All accept for H=20, r=19. Each
    accepting seed leaves its own singleton unchecked. -/
theorem singleton_review_examples :
    ∃ (clean : Nat → Bool) (miss : Nat → Nat → Bool),
      0 < (20 : Nat) ∧
      19 * 20 ≤ 20 * (List.range 20).countP clean ∧
      (∀ s < 20, clean s = true → 19 - 18 ≤ (List.range 19).countP (miss s)) ∧
      (∀ p < 19, 20 * (List.range 20).countP (fun s => miss s p) ≤ 20) ∧
      (∀ s < 20, 20 - 19 ≤ (List.range 20).countP (miss s)) ∧
      (∀ p < 20, 20 * (List.range 20).countP (fun s => miss s p) ≤ 20) ∧
      18 * 19 = 19 * 18 ∧ 19 * 20 = 20 * 19 := by
  refine ⟨fun s => decide (s < 19), fun s p => s == p, ?_⟩
  decide

end SublinearOversight.UnsupportedReview
