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

set_option maxHeartbeats 4000000 in
/-- Five omissions among 42 files priced at 1 and eight priced at 10.
    The miss fraction uses falling factorials divided by k! for each binomial.
    The three plans in the upper bound cost 48, with weights 6,10,1 out of 17.
    The adversary places 2,3,4,5 omissions in the expensive group with weights
    2,1,2,1 out of 6. We check every affordable pair below 48, and rule out
    every fixed pair below 50 by an explicit bad split. -/
theorem mixed_review_example :
    let choose := fun (n k : Nat) =>
      ((List.range k).map (fun i => n - i)).prod / ((List.range k).map Nat.succ).prod
    let den := fun b => choose 42 (5-b) * choose 8 b
    let D := 238187040
    let m := fun (s r b : Nat) => choose (42-s) (5-b) * choose (8-r) b * (D / den b)
    (∀ b ∈ List.range 6, 0 < den b ∧ D % den b = 0) ∧
    (∀ b ∈ List.range 6, 20 * (6 * m 28 2 b + 10 * m 18 3 b + m 8 4 b) ≤ 17 * D) ∧
    (∀ r ∈ List.range 5, ∀ s ∈ List.range 43, s + 10*r < 48 →
      6 * D < 20 * (2 * m s r 2 + m s r 3 + 2 * m s r 4 + m s r 5)) ∧
    (∀ r ∈ List.range 5, ∀ s ∈ List.range 43, s + 10*r < 50 →
      ∃ b ∈ List.range 6, D < 20 * m s r b) ∧
    (∃ r ∈ List.range 6, ∃ s ∈ List.range 43, s + 10*r = 50 ∧
      ∀ b ∈ List.range 6, 20 * m s r b ≤ D) := by
  decide +kernel

end SublinearOversight.MixedReview
