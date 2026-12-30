import Extract21

/- Declaration-level fallback for the frozen packet. Each named theorem
   becomes a reflexive envelope around its statement. No original theorem
   is assumed. Anonymous tests and diagnostic commands are excluded. -/
namespace Headers22
open Lean Elab Command Meta Extract21

partial def firstAtom (c : Syntax) : String :=
  if c.isAtom then c.getAtomVal else if c.getNumArgs == 0 then "" else firstAtom c[0]

def envelope (c : Syntax) : CommandElabM Syntax := do
  let st := c[1]
  let sig := st[2]
  unless sig.isOfKind ``Parser.Command.declSig do throwError "E22:signature"
  let ty : Term := ⟨sig[1][1]⟩
  let iff ← `(Iff ($ty) ($ty))
  let templ ← `(command| theorem wrapper22 : True := Iff.rfl)
  let newSig := sig.setArg 1 (sig[1].setArg 1 iff.raw)
  let body := ((st.setArg 2 newSig).setArg 3 templ.raw[1][3])
  return (c.setArg 0 (c[0].setArg 1 (mkNullNode #[]))).setArg 1 body

/-- A scoped command nests its declaration under the right child.
    Never pass a nested theorem proof through to the normal elaborator. -/
partial def prepare (c : Syntax) : CommandElabM (Option Syntax) := do
  if c.isOfKind ``Parser.Command.«in» then
    return (← prepare c[2]).map (c.setArg 2 ·)
  if c.isOfKind ``Parser.Command.mutual then throwError "E22:mutual"
  let keyword := c[1][0].getAtomVal
  let decl := c.isOfKind ``Parser.Command.declaration ||
    c.isOfKind `Batteries.Tactic.Lemma.lemmaCmd
  if decl && (keyword == "theorem" || keyword == "lemma") then
    return some (← envelope c)
  if (decl && keyword == "example") || (firstAtom c).startsWith "#" ||
      firstAtom c == "run_cmd" then
    return none
  return some c

partial def ingest (input : Parser.InputContext) (ps : Parser.ModuleParserState) : CommandElabM Unit := do
  let scope ← getScope
  let ctx := { env := ← getEnv, options := scope.opts, currNamespace := scope.currNamespace,
               openDecls := scope.openDecls : Parser.ParserModuleContext }
  let (c, next, msgs) := Parser.parseCommand input ctx ps {}
  if msgs.hasErrors then throwError "E22:parse {input.fileMap.toPosition ps.pos}"
  if Parser.isTerminalCommand c then return
  if let some st ← prepare c then elabCommand st
  ingest input next

elab "#headers22 " path:str : command => do
  let content ← IO.FS.readFile path.getString
  let input := Parser.mkInputContext content path.getString
  let (_, ps, msgs) ← Parser.parseHeader input
  if msgs.hasErrors then throwError "E22:imports"
  withReader (fun ctx => {ctx with fileMap := input.fileMap, fileName := path.getString}) do
    ingest input ps

partial def readProposition (e : Expr) : MetaM Expr := do
  if let .forallE n ty body bi := e then
    return .forallE n ty (← readProposition body) bi
  unless e.isAppOfArity ``Iff 2 && e.appFn!.appArg! == e.appArg! do
    throwError "E22:wrapper"
  return e.appArg!

partial def wrapped (e : Expr) : Bool :=
  if e.isForall then wrapped e.bindingBody!
  else e.isAppOfArity ``Iff 2 && e.appFn!.appArg! == e.appArg!

def extract (src : String) (names : Array String) : MetaM Json := do
  let env ← getEnv
  let cs := env.constants.map₂.toList
  let entry ← choose cs src
  let target := follow env entry
  let impl ← getConstInfo target
  let thms ← names.mapM (resolve cs)
  let resolved := thms.map (·.name.toString)
  unless resolved.toList.eraseDups.length == names.size do throwError "E22:duplicate"
  if !impl.levelParams.isEmpty then throwError "E22:polymorphic_target"
  let bad := closure cs (({} : NameSet).insert target)
  -- Even an indirect use of a rewritten theorem as data invalidates the header.
  let mut props : NameSet := {}
  for (n, c) in cs do
    if let .thmInfo th := c then
      if wrapped th.type then props := props.insert n
  let forbidden := closure cs props
  let mut params : List Name := []
  let mut types := #[]
  let mut direct := #[]
  let mut linked := #[]
  for t in thms do
    let fresh := t.levelParams.zipIdx.map (fun (_, j) => Name.mkSimple ("u" ++ toString (params.length + j)))
    params := params ++ fresh
    let e ← readProposition (t.type.instantiateLevelParams t.levelParams (fresh.map Level.param))
    let used := e.getUsedConstants
    if used.any (forbidden.contains ·) then throwError "E22:theorem_dependency"
    if used.contains target then direct := direct.push t.name.toString
    if used.any (bad.contains ·) then linked := linked.push t.name.toString
    types := types.push e
  if linked.isEmpty then throwError "E22:no_link"
  let predicate ← withLocalDeclD `f impl.type fun f => do
    let bodies := types.map (abstractTarget env bad target f)
    if bodies.any (fun e => e.getUsedConstants.any (bad.contains ·)) ||
       (bodies.filter (·.hasFVar)).size != linked.size then throwError "E22:residual"
    mkLambdaFVars #[f] (conj bodies)
  let predTy ← mkArrow impl.type (mkSort .zero)
  let predName := `AutoSpec22
  let certName := `roundTrip22
  addDecl (.defnDecl { name := predName, type := predTy, value := predicate, levelParams := params,
                        hints := .regular 1, safety := .safe })
  let old := conj types
  let goal ← mkEq (mkApp (mkConst predName (params.map Level.param)) (mkConst target)) old
  let pf ← mkEqRefl old
  addDecl (.thmDecl { name := certName, type := goal, value := pf, levelParams := params })
  let axs ← collectAxioms certName
  unless axs.all (fun n => [``propext, ``Classical.choice, ``Quot.sound].contains n) do
    throwError "E22:axioms {axs}"
  return Json.mkObj [
    ("entry", toJson entry.toString), ("target", toJson target.toString),
    ("target_type", toJson (← ppExpr impl.type).pretty),
    ("inventory", toJson resolved), ("direct", toJson direct), ("linked", toJson linked),
    ("levels", toJson params.length), ("axioms", toJson (axs.map (·.toString)))]

elab "#extract22 " src:str " [" ns:str,* "]" : command => do
  let j ← liftTermElabM <| Headers22.extract src.getString (ns.getElems.map (·.getString))
  IO.println ("E22_OK " ++ j.compress)

elab "#accept22 " cand:ident : command => do
  let env ← getEnv
  let some (.defnInfo d) := env.find? cand.getId | throwError "E22:missing_candidate"
  let spec ← getConstInfo `AutoSpec22
  let app := mkApp (mkConst spec.name (spec.levelParams.map Level.param)) (mkConst cand.getId)
  let ok := match Kernel.check env {} app with
    | .ok ty => ty.isProp
    | .error _ => false
  let ty ← liftTermElabM <| ppExpr d.type
  IO.println ("E22_TYPE " ++ (Json.mkObj [("compatible", toJson ok),
    ("candidate_type", toJson ty.pretty)]).compress)
end Headers22
