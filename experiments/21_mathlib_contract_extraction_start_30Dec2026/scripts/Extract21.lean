import Lean

/- Build a predicate of the original implementation's type, using the kernel's
   elaborated statement types. No proof term is used as a requirement. -/
namespace Extract21
open Lean Elab Command Meta

def norm (s : String) : String :=
  (s.toList.filter fun c => c != '_' && c != '-' && c != ' ').asString.toLower

def rank (src n : String) : Nat :=
  let alt := if src.startsWith "benchmark" then src.drop 9 else "benchmark" ++ src
  if src != "" && n == src then 0
  else if src != "" && n == alt then 1
  else if n == "prog" then 2
  else if src != "" && n.length >= 4 && !n.endsWith "prop" && !n.endsWith "msg" &&
      !n.endsWith "err" && [src, alt].any (fun s => s != "" && (n.endsWith s || s.endsWith n))
    then 3 else 4

def user (n : Name) := privateToUserName n

def choose (cs : List (Name × ConstantInfo)) (src : String) : MetaM Name := do
  let mut choices : List (Nat × Nat × String × Name) := []
  for (n, ci) in cs do
    if let .defnInfo d := ci then
      if let .str _ last := user n then
        let s := norm last
        let r := rank (norm src) s
        if r < 4 && !(user n).isInternal && d.type.isForall then
          choices := (r, s.length, n.toString, n) :: choices
  let sorted := choices.mergeSort (fun a b => if a.1 != b.1 then a.1 < b.1 else if a.2.1 != b.2.1 then a.2.1 < b.2.1 else a.2.2.1 < b.2.2.1)
  let some (_, _, _, n) := sorted.head? | throwError "E21:no_target"
  return n

partial def follow (env : Environment) (n : Name) : Name :=
  match env.find? n with
  | some (.defnInfo d) =>
    match d.value.consumeMData.eta.consumeMData with
    | .const m [] =>
      if env.getModuleIdxFor? m |>.isNone then
        match env.find? m with
        | some (.defnInfo _) => follow env m
        | _ => n
      else n
    | _ => n
  | _ => n

def resolve (cs : List (Name × ConstantInfo)) (s : String) : MetaM ConstantInfo := do
  let found := cs.filter fun (n,c) => (match c with | .thmInfo _ => true | _ => false) &&
    ((user n).toString false == s || ((user n).toString false).endsWith ("." ++ s))
  let exacts := found.filter fun (n,_) => (user n).toString false == s
  let [(_,c)] := (if exacts.isEmpty then found else exacts)
    | throwError "E21:inventory {s}"
  return c

/-- Mark exactly the local declarations whose type or definition reaches target.
    A marked theorem, opaque constant or recursor in a type causes abstention. -/
partial def closure (cs : List (Name × ConstantInfo)) (tainted : NameSet) : NameSet := Id.run do
  let mut next := tainted
  for (n, c) in cs do
    if next.contains n then continue
    let used := match c with
      | .defnInfo d => d.value.getUsedConstants ++ c.type.getUsedConstants
      | _ => c.type.getUsedConstants
    if used.any (next.contains ·) then
      next := next.insert n
  if next.size == tainted.size then return next
  return closure cs next

/-- Kernel definitions are acyclic. Expand only on paths to the target.
    Leaving unsupported references intact makes the residual check fail closed. -/
partial def abstractTarget (env : Environment) (bad : NameSet) (target : Name)
    (f e : Expr) : Expr :=
  e.replace fun sub =>
    match sub with
    | .const n lvls =>
      if n == target && lvls.isEmpty then some f
      else if bad.contains n then
        match env.find? n with
        | some (.defnInfo d) =>
          some (abstractTarget env bad target f (d.value.instantiateLevelParams d.levelParams lvls))
        | _ => none
      else none
    | _ => none

def conj (ts : Array Expr) : Expr := ts.foldr mkAnd (mkConst ``True)

def extract (src : String) (names : Array String) : MetaM Json := do
  let env ← getEnv
  let cs := env.constants.map₂.toList
  let entry ← choose cs src
  let target := follow env entry
  let impl ← getConstInfo target
  let thms ← names.mapM (resolve cs)
  let resolved := thms.map fun t => t.name.toString
  unless resolved.toList.eraseDups.length == names.size do throwError "E21:inventory duplicate"
  if !impl.levelParams.isEmpty || thms.any (!·.levelParams.isEmpty) then
    throwError "E21:universes"
  let bad := closure cs (({} : NameSet).insert target)
  let types := thms.map (·.type)
  let mut direct := #[]
  let mut linked := #[]
  for t in thms do
    let used := t.type.getUsedConstants
    if used.contains target then direct := direct.push t.name.toString
    if used.any (bad.contains ·) then linked := linked.push t.name.toString
  if linked.isEmpty then throwError "E21:no_link {target}"
  let predicate ← withLocalDeclD `f impl.type fun f => do
    let bodies := types.map (abstractTarget env bad target f)
    if bodies.any (fun e => e.getUsedConstants.any (bad.contains ·)) ||
       (bodies.filter (·.hasFVar)).size != linked.size then throwError "E21:residual"
    mkLambdaFVars #[f] (conj bodies)
  let predTy ← mkArrow impl.type (mkSort .zero)
  let predName := `AutoSpec21
  let certName := `roundTrip21
  addDecl (.defnDecl { name := predName, type := predTy, value := predicate, levelParams := [], hints := .regular 1, safety := .safe })
  let old := conj types
  let goal ← mkEq (mkApp (mkConst predName) (mkConst target)) old
  let pf ← mkEqRefl old
  addDecl (.thmDecl { name := certName, type := goal, value := pf, levelParams := [] })
  let axs ← collectAxioms certName
  unless axs.all (fun n => [``propext, ``Classical.choice, ``Quot.sound].contains n) do
    throwError "E21:axioms {axs}"
  return Json.mkObj [
    ("entry", toJson entry.toString), ("target", toJson target.toString),
    ("target_type", toJson (← ppExpr impl.type).pretty),
    ("inventory", toJson resolved), ("direct", toJson direct), ("linked", toJson linked),
    ("axioms", toJson (axs.map (·.toString)))]

elab "#extract21 " src:str " [" ns:str,* "]" : command => do
  let j ← liftTermElabM <| extract src.getString (ns.getElems.map (·.getString))
  IO.println ("E21_OK " ++ j.compress)

/-- Ask the kernel directly, without elaborator-inserted adapters or coercions. -/
elab "#accept21 " cand:ident : command => do
  let env ← getEnv
  let name := cand.getId
  let some (.defnInfo d) := env.find? name | throwError "E21:missing_candidate"
  let app := mkApp (mkConst `AutoSpec21) (mkConst name)
  let ok := match Kernel.check env {} app with
    | .ok ty => ty.isProp
    | .error _ => false
  let ty ← liftTermElabM <| ppExpr d.type
  IO.println ("E21_TYPE " ++ (Json.mkObj [("compatible", toJson ok),
    ("candidate_type", toJson ty.pretty)]).compress)
end Extract21
