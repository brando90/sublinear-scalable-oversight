import Extract21
namespace Foo
def base (x : Nat) := x + 1
abbrev prog (n : Nat) := base n
def ok (n : Nat) : Prop := prog n = n + 1
theorem obligation (x : Nat) : ok x := by rfl
theorem unrelated : 1 = 1 := rfl
theorem direct : base 0 = 1 := rfl
end Foo
#extract21 "prog" ["obligation","unrelated","direct"]
#print axioms roundTrip21
#print AutoSpec21
def right (n : Nat) := n + 1
def wrong (n : Nat) := n + 2
def ill (n : Int) := n + 1
#accept21 right
#accept21 wrong
#accept21 ill
theorem rejects : ¬ AutoSpec21 wrong := by
  intro h
  have bad : 0 + 2 = (0 + 1 : Nat) := h.1 0
  contradiction
#print axioms rejects
theorem accepts : AutoSpec21 right :=
  ⟨fun _ => rfl, rfl, rfl, trivial⟩
#print axioms accepts
