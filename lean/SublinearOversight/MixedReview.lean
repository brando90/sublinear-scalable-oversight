/-!
# Incompatible certificates for mixed review

At one budget the rows are affordable quotas and the columns are possible
splits of the omissions. Entry (i,j) is the miss probability times a common
positive denominator D. The two distributions have natural weights p and q,
each normalized by its own total. The proof uses only the scaled inequalities.
The interpretation of the entries by uniform sampling and the reduction from
adaptive clean paths are separate analytical arguments.
-/

namespace SublinearOversight.MixedReview

def weighted : List Nat → (Nat → Nat) → (Nat → Nat) → Nat
  | [], _, _ => 0
  | x :: xs, w, f => w x * f x + weighted xs w f

private theorem weighted_const (xs : List Nat) (w : Nat → Nat) (a : Nat) :
    weighted xs w (fun _ => a) = (xs.map w).sum * a := by
  induction xs with
  | nil => simp [weighted]
  | cons x xs ih =>
    rw [weighted, ih, List.map_cons, List.sum_cons, Nat.add_mul]

private theorem weighted_mono (xs : List Nat) (w f g : Nat → Nat)
    (h : ∀ i ∈ xs, f i ≤ g i) : weighted xs w f ≤ weighted xs w g := by
  induction xs with
  | nil => exact Nat.le_refl 0
  | cons x xs ih =>
    exact Nat.add_le_add (Nat.mul_le_mul_left (w x) (h x (by simp)))
      (ih (fun i hi => h i (List.mem_cons_of_mem x hi)))

private theorem weighted_linear (xs : List Nat) (w : Nat → Nat) (a : Nat)
    (f g : Nat → Nat) :
    weighted xs w (fun i => a * f i + g i) =
      a * weighted xs w f + weighted xs w g := by
  induction xs with
  | nil => simp [weighted]
  | cons x xs ih =>
    simp only [weighted, ih, Nat.mul_add]
    rw [Nat.mul_left_comm (w x) a (f x)]
    omega

private theorem transpose (rows cols : List Nat) (p q : Nat → Nat) (a : Nat → Nat → Nat) :
    weighted rows p (fun i => weighted cols q (fun j => a i j)) =
      weighted cols q (fun j => weighted rows p (fun i => a i j)) := by
  induction rows with
  | nil =>
    change 0 = weighted cols q (fun _ => 0)
    rw [weighted_const, Nat.mul_zero]
  | cons i rows ih =>
    rw [weighted, ih]
    exact (weighted_linear cols q (p i) (fun j => a i j)
      (fun j => weighted rows p (fun k => a k j))).symm

/-- A lottery over quotas guaranteeing at most 1/20 miss for every split
    cannot coexist with a lottery over splits forcing strictly more than
    1/20 miss for every quota. Clearing denominators gives an integer
    gap of at least one on each row. Zero individual weights are allowed. -/
theorem mixed_review_incompatible (rows cols : List Nat) (p q : Nat → Nat)
    (miss : Nat → Nat → Nat) (D : Nat) (hp : 0 < (rows.map p).sum)
    (upper : ∀ j ∈ cols,
      weighted rows p (fun i => 20 * miss i j) ≤ (rows.map p).sum * D)
    (lower : ∀ i ∈ rows,
      (cols.map q).sum * D < weighted cols q (fun j => 20 * miss i j)) :
    False := by
  have lo := weighted_mono rows p (fun _ => (cols.map q).sum * D + 1)
    (fun i => weighted cols q (fun j => 20 * miss i j))
    (fun i hi => Nat.succ_le_of_lt (lower i hi))
  have hi := weighted_mono cols q
    (fun j => weighted rows p (fun i => 20 * miss i j))
    (fun _ => (rows.map p).sum * D) upper
  rw [weighted_const, transpose rows cols p q (fun i j => 20 * miss i j),
    Nat.mul_add, Nat.mul_one] at lo
  rw [weighted_const, Nat.mul_left_comm (cols.map q).sum (rows.map p).sum D] at hi
  omega

/-- Two groups of ten, unit cost, one omission. Row i leaves i unchecked
    in the first group and 20 − B − i in the second. Equal weights on the
    two rows at B = 19 give exactly 1/20 miss for each split. Equal weights
    on the two splits at B = 18 force more than 1/20 for all three rows. -/
theorem mixed_review_example :
    ∃ (p q : Nat → Nat),
      0 < ([0, 1].map p).sum ∧ 0 < ([0, 1].map q).sum ∧
      (∀ j ∈ [0, 1], weighted [0, 1] p
        (fun i => 20 * (if j = 0 then i else 1 - i)) = ([0, 1].map p).sum * 10) ∧
      (∀ i ∈ [0, 1, 2], ([0, 1].map q).sum * 10 <
        weighted [0, 1] q (fun j => 20 * (if j = 0 then i else 2 - i))) := by
  refine ⟨fun _ => 1, fun _ => 1, ?_⟩
  simp [List.forall_mem_cons, weighted]

end SublinearOversight.MixedReview
