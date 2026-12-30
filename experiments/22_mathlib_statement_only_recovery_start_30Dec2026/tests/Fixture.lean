import Lean
namespace Native
def increment (n : Nat) := n + 1
abbrev prog := increment
def step (n : Nat) : Prop := prog n = n + 1
set_option pp.all true in
@[simp] theorem hidden (n : Nat) : step n := by rfl
theorem generic {α : Type u} (x : α) : x = x := rfl
example : prog 1 = 2 := rfl
#check increment
end Native
