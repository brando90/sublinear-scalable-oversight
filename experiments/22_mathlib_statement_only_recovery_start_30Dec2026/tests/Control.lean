import Headers22
#headers22 "Fixture.lean"
#extract22 "prog" ["hidden", "generic"]
#print axioms roundTrip22
def bad22 (n : Nat) := n + 2
def good22 (n : Nat) := n + 1
#accept22 bad22
theorem expected22 (f : Nat → Nat) :
    AutoSpec22.{u} f = ((∀ n, f n = n + 1) ∧ (∀ {α : Type u} (x : α), x = x) ∧ True) := rfl
theorem rejects22 : ¬ AutoSpec22.{u} bad22 := by
  intro h
  have bad : 0 + 2 = (0 + 1 : Nat) := h.1 0
  contradiction
theorem accepts22 : AutoSpec22.{u} good22 := ⟨fun _ => rfl, fun _ => rfl, trivial⟩
#print axioms expected22
#print axioms rejects22
#print axioms accepts22
