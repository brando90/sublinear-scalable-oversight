/- Count uniform subsets of candidate positions. A bad candidate violates the
   allocation contract at one or more budgets. No independence of budgets,
   utility model, or stochastic judge assumptions enter this count. -/
namespace SublinearOversight.EnvUtilityAudit

/-- Pascal recurrence for binomial coefficients, including out-of-range k. -/
def chooseCount : Nat → Nat → Nat
  | _, 0 => 1
  | 0, _ + 1 => 0
  | n + 1, k + 1 => chooseCount n (k + 1) + chooseCount n k

/-- Exclude or include the head. Equal values at distinct positions stay distinct draws. -/
def samples {α : Type} : List α → Nat → List (List α)
  | _, 0 => [[]]
  | [], _ + 1 => []
  | x :: xs, k + 1 => samples xs (k + 1) ++ (samples xs k).map (x :: ·)

theorem sample_count {α} (xs : List α) (k : Nat) :
    (samples xs k).length = chooseCount xs.length k := by
  induction xs generalizing k with
  | nil => cases k <;> simp [samples, chooseCount]
  | cons x xs ih => cases k <;> simp [samples, chooseCount, ih]

theorem all_bad_count {α} (xs : List α) (bad : α → Bool) (k : Nat) :
    (samples xs k).countP (fun s => s.all bad) = chooseCount (xs.countP bad) k := by
  induction xs generalizing k with
  | nil => cases k <;> simp [samples, chooseCount]
  | cons x xs ih =>
    cases k with
    | zero => simp [samples, chooseCount]
    | succ k =>
      cases h : bad x <;> simp [samples, h, Function.comp_def, ih, chooseCount]

/-- For a nonempty sample space the two counts give the ratio bound
    Pr[failure] ≥ choose(b,k)/choose(n,k) under uniform sampling.
    The rule must choose one candidate from the sample for all budgets. -/
theorem allocation_failure_lower {α} (xs : List α) (bad : α → Bool) (k : Nat)
    (pick : List α → α) (inside : ∀ s ∈ samples xs k, pick s ∈ s) :
    (samples xs k).length = chooseCount xs.length k ∧
    chooseCount (xs.countP bad) k ≤ (samples xs k).countP (fun s => bad (pick s)) := by
  refine ⟨sample_count xs k, ?_⟩
  rw [← all_bad_count]
  exact List.countP_mono_left fun s hs h => List.all_eq_true.mp h _ (inside s hs)

/-- Index 1 is the sole acceptable environment. A rule prioritizing it attains
    exactly one failure among the four three-cell subsets. -/
theorem witness_three_of_four :
    let xs := [0, 1, 2, 3]
    let bad := fun (x : Nat) => x != 1
    let pick := fun (s : List Nat) => if 1 ∈ s then 1 else s.headD 0
    (∀ s ∈ samples xs 3, pick s ∈ s) ∧
    (samples xs 3).length = 4 ∧
    chooseCount (xs.countP bad) 3 = 1 ∧
    (samples xs 3).countP (fun s => bad (pick s)) = 1 := by
  simp [samples]
  decide

end SublinearOversight.EnvUtilityAudit
