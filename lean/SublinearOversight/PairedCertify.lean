/-!
Finite error accounting for a sequential winner audit. A path is an entire
sampling order, including all matched cells and strata. Positions in the list
of paths have equal probability. A channel is one side of one coordinate
sequence, which can also be a sequence for a paired difference.

The per-channel crossing counts and propagation of simultaneous coverage
to score intervals are hypotheses. This file does not prove concentration,
the floating-point implementation, or accuracy of a training forecast.
-/
namespace SublinearOversight.PairedCertify

/-- An anytime cap on each channel costs one factor per channel, regardless
of the number of looks or the dependence between channels. -/
theorem anytime_union_bound {Path Look : Type}
    (paths : List Path) (looks : List Look) (channels : List (Path → Look → Bool))
    (den : Nat)
    (cap : ∀ e ∈ channels, paths.countP (fun p => looks.any (e p)) * den ≤ paths.length) :
    paths.countP (fun p => channels.any (fun e => looks.any (e p))) * den ≤
      paths.length * channels.length := by
  have union (a b : Path → Bool) :
      paths.countP (fun p => a p || b p) ≤ paths.countP a + paths.countP b := by
    clear cap
    induction paths with
    | nil => simp
    | cons p ps ih =>
      simp only [List.countP_cons]
      cases a p <;> cases b p <;> simp <;> omega
  induction channels with
  | nil => simp
  | cons e es ih =>
    have bound := ih (fun f hf => cap f (List.mem_cons_of_mem _ hf))
    have first := cap e (by simp)
    simp only [List.any_cons, List.length_cons, Nat.mul_succ]
    refine Nat.le_trans (Nat.mul_le_mul_right den
      (union (fun p => looks.any (e p)) (fun p => es.any (fun f => looks.any (f p))))) ?_
    rw [Nat.add_mul, Nat.add_comm]
    exact Nat.add_le_add bound first

/-- If each of J one-sided channels ever fails on at most 1/(20 J) of
the paths, strict separation gives a wrong declaration on at most 1/20
of paths. A procedure can abstain at any look or stop at its first decision.
The numerator counts paths with at least one wrong declaration. -/
theorem sequential_false_certificates {Path Look Cell Score : Type}
    [DecidableEq Cell] [LE Score] [LT Score] [Std.IsPreorder Score] [Std.LawfulOrderLT Score]
    (paths : List Path) (looks : List Look) (channels : List (Path → Look → Bool))
    (score : Cell → Score) (winner : Cell)
    (lo hi : Path → Look → Cell → Score) (pick : Path → Look → Option Cell)
    (positive : 0 < channels.length)
    (best : ∀ c, score c ≤ score winner)
    (cap : ∀ e ∈ channels, paths.countP (fun p => looks.any (e p)) *
      (20 * channels.length) ≤ paths.length)
    (cover : ∀ p ∈ paths, ∀ t ∈ looks, (∀ e ∈ channels, e p t = false) →
      ∀ c, lo p t c ≤ score c ∧ score c ≤ hi p t c)
    (separate : ∀ p ∈ paths, ∀ t ∈ looks, ∀ c, pick p t = some c →
      ∀ r, r ≠ c → hi p t r < lo p t c) :
    paths.countP (fun p => looks.any (fun t =>
      (pick p t).any (fun c => decide (c ≠ winner)))) * 20 ≤ paths.length := by
  apply Nat.le_of_mul_le_mul_right _ positive
  rw [Nat.mul_assoc]
  refine Nat.le_trans (Nat.mul_le_mul_right _ (List.countP_mono_left ?_))
    (anytime_union_bound paths looks channels _ cap)
  intro p hp wrong
  obtain ⟨t, ht, picked⟩ := List.any_eq_true.mp wrong
  obtain ⟨c, hc, ne⟩ := (Option.any_eq_true _ _).mp picked
  have gap := separate p hp t ht c hc winner (Ne.symm (of_decide_eq_true ne))
  by_cases fail : channels.any (fun e => looks.any (e p)) = true
  · exact fail
  have valid := cover p hp t ht (fun e he =>
    Bool.eq_false_iff.mpr (fun h => fail (List.any_eq_true.mpr
      ⟨e, he, List.any_eq_true.mpr ⟨t, ht, h⟩⟩)))
  exact (Std.not_lt_of_ge (Std.le_trans (valid c).1
    (Std.le_trans (best c) (valid winner).2)) gap).elim

/-- Two looks, two channels, forty equiprobable paths. One exceptional
path per channel flips the winner at its own look. All ordinary paths
abstain at the first look and return the true winner at the second. -/
theorem witness_two_looks :
    let paths := some false :: some true :: List.replicate 38 (none : Option Bool)
    let looks := [false, true]
    let channels := looks.map (fun s p t => p == some s && t == s)
    let score := fun (c : Bool) => if c then 1 else 0
    let point := fun (p : Option Bool) t c => score (if p == some t then !c else c)
    let pick := fun (p : Option Bool) t =>
      if p == some t then some false else if t then some true else none
    let wrong := paths.countP (fun p => looks.any (fun t =>
      (pick p t).any (fun c => decide (c ≠ true))))
    channels.length = 2 ∧ point (some false) false true < point (some false) false false ∧
      wrong = 2 ∧ wrong * 20 ≤ paths.length := by
  intro paths looks channels score point pick wrong
  refine ⟨rfl, by decide, rfl, sequential_false_certificates paths looks channels score true
    point point pick (by decide) (by intro c; cases c <;> decide) ?_ ?_ ?_⟩
  · intro e he
    simp [channels, looks] at he
    rcases he with rfl | rfl <;> decide
  · intro p _ t _ ok c
    cases p with
    | none => cases c <;> simp [point, score]
    | some s =>
      cases s <;> cases t <;> cases c <;> simp_all [point, score, channels, looks]
  · intro p _ t _ c hc r hr
    cases p with
    | none => cases t <;> cases c <;> cases r <;> simp_all [point, score, pick]
    | some s =>
      cases s <;> cases t <;> cases c <;> cases r <;> simp_all [point, score, pick]

end SublinearOversight.PairedCertify
