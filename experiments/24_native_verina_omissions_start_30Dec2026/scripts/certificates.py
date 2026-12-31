"""Render kernel obligations from frozen VERINA inputs. No per-task branches."""
import json
import re
from pathlib import Path

from inventory import digest

# The source directory is an authenticated, fixed Git tree. Never accept external Lean text.
PROJECTION = """
open Lean Elab Term Meta in
elab "right24% " p:term : term => do
  let e ← whnf (← elabTermEnsuringType p (some (mkSort .zero)))
  unless e.isAppOfArity ``And 2 do throwError "W24_NO_OUTER_AND"
  return e.appArg!
"""


def literal(x, t):
    if t == "Bool":
        assert type(x) is bool
        return str(x).lower()
    if t == "String":
        return json.dumps(x, ensure_ascii=False)
    if t == "Char":
        assert len(x) == 1
        return repr(x)
    if t in {"Nat", "Int"}:
        assert type(x) is int
    else:
        assert re.fullmatch(r"[\[\] #(),0-9a-z\-]+", x)
    return f"({x} : {t})"


def load_task(repo, row):
    root = Path(repo) / "datasets/verina" / row["id"]
    for name in ["task.lean", "task.json", "test.json"]:
        assert digest((root/name).read_bytes()) == row["sha256"][name]
    src = (root/"task.lean").read_text()
    test = json.loads((root/"test.json").read_text())[0]
    return src, row["signature"], test, row["supplied"]


FINITE = """
private theorem boundedPair24 {p : Nat → Nat → Prop} {m n : Nat} :
    (∃ i j, i < m ∧ j < n ∧ p i j) ↔ (∃ i, i < m ∧ ∃ j, j < n ∧ p i j) := by
  constructor
  · rintro ⟨i, j, a, b, h⟩
    exact ⟨i, a, j, b, h⟩
  · rintro ⟨i, a, j, b, h⟩
    exact ⟨i, j, a, b, h⟩
"""


def closed(defs):
    # Fixed search. Expand the native relations, then try arithmetic, decomposition
    # or finite instantiation of bounded index constraints. Never change the point.
    choices = " | ".join(f"exact ⟨{i}, by decide +kernel⟩" for i in range(9))
    return f"""by
  first
  | decide +kernel
  | (simp only [{defs}, boundedPair24] <;> decide +kernel)
  | (simp [{defs}] <;> first | decide +kernel | omega | {choices})
  | (simp [{defs}, String.toList] <;> first | decide +kernel | omega | grind)
  | (simp only [{defs}] <;> decide +kernel)
  | (simp [{defs}]; repeat' first | constructor | intro
     all_goals first | omega | decide +kernel | grind)
  | (simp [{defs}]; grind)"""


def generate(src, sig, test, supplied):
    f, params, ret = sig["name"], sig["parameters"], sig["return_type"]
    pre, post = f + "_precond", f + "_postcond"
    xs = [f"u{i}" for i in range(len(params))]
    args = [literal(test["input"][p["param_name"]], p["param_type"]) for p in params]
    b = literal(test["unexpected"][0], ret)
    expected = literal(test["expected"], ret)
    at, var = " ".join(args), " ".join(xs)
    head = " ".join(f"({x} : {p['param_type']})" for x, p in zip(xs, params))
    head += f" (hh : {pre} {var})"
    equal = " ∧ ".join(f"{x} = {a}" for x, a in zip(xs, args))
    diff = f"¬ ({equal})"
    same = "rfl" if len(xs) == 1 else "⟨" + ", ".join(["rfl"]*len(xs)) + "⟩"
    ref = f"{f} {var} hh"
    changed = f"w24mut {var} hh"
    orig = f"{post} {var} ({ref}) hh"
    goal = f"{post} {var} ({changed}) hh"
    mutation = f"def w24mut {head} : {ret} := if {equal} then {b} else {ref}\n"
    # Preserve all executable definitions. Do not import a proof into the spot check.
    bare = src.split("-- !benchmark @start proof_aux")[0]
    assert f"def {post}" in bare and f"{f}_spec_satisfied" not in bare
    imports = "" if "import Mathlib" in src else "import Lean\n"
    settings = "\nset_option maxHeartbeats 800000\nset_option maxRecDepth 4096\n"
    common = settings + mutation
    left = imports + (src if supplied else bare) + common
    right = imports + bare + common + FINITE
    assert all(not re.search(r"\b(sorry|admit|native_decide|axiom)\b", s) for s in (left, right))
    on_point = f"by\n  obtain {same} := hit\n  rw [w24mut, if_pos (by decide +kernel)]\n  " + (
        f"first | decide +kernel | (simp [{post}] <;> first | omega | decide +kernel | grind)")
    full = {}
    full["preserve"] = f"""theorem w24preserve {head} (hneq : {diff}) (ok : {orig}) : {goal} := by
  rw [w24mut, if_neg hneq]
  exact ok"""
    if supplied:
        full["retain"] = f"""theorem w24retain {head} (hneq : {diff}) : {goal} :=
  w24preserve {var} hh hneq ({f}_spec_satisfied {var} hh)"""
        full["intact"] = f"""theorem w24intact {head} : {goal} := by
  by_cases hit : {equal}
  · exact {on_point.replace(chr(10),chr(10)+'        ')}
  · exact w24retain {var} hh hit"""
    full["outer"] = PROJECTION + f"""
def w24tail {head} (y : {ret}) : Prop := right24% ({post} {var} y hh)
theorem w24outer {head} (y : {ret}) (ok : {post} {var} y hh) :
    w24tail {var} hh y := ok.2"""
    if supplied:
        full["drop"] = f"""theorem w24drop {head} : w24tail {var} hh ({changed}) := by
  by_cases hit : {equal}
  · unfold w24tail
    exact {on_point.replace(chr(10),chr(10)+'        ')}
  · exact w24outer {var} hh _ (w24retain {var} hh hit)"""
    # The branch equation uses an ordinary decidable equality on a tuple of closed literals.
    a = at + " w24domain"
    check = {"domain": f"theorem w24domain : {pre} {at} := {closed(pre)}",
             "expected": f"theorem w24expected : {f} {a} = {expected} := {closed(f)}",
             "different": f"theorem w24different : w24mut {a} ≠ {f} {a} := {closed('w24mut, '+f)}",
             "violation": f"""theorem w24violation : ¬ {post} {at} (w24mut {a}) w24domain := by
  rw [w24mut, if_pos (by decide +kernel)]
  exact {closed(post).replace(chr(10),chr(10)+'        ')}""",
             "reject": f"""theorem w24reject : ¬ (∀ {head}, {goal}) := by
  intro all
  exact w24violation (all {a})"""}
    return {"universal": (left, full), "point": (right, check)}


def render(prefix, claims, keys):
    return prefix + "".join(f"\n{claims[k]}\n#print axioms w24{k}\n" for k in keys)
