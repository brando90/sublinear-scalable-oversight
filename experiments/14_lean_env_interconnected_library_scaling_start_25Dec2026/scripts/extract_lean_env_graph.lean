import Lean
open Lean

def hasSubstr (s sub : String) : Bool :=
  (s.splitOn sub).length > 1

/-- Return true if a constant name is an internal compiler-generated auxiliary declaration. -/
def isAuxDecl (n : Name) : Bool :=
  let s := n.toString
  n.isInternalDetail ||
  hasSubstr s "_private" ||
  hasSubstr s "._" ||
  hasSubstr s ".match_" ||
  hasSubstr s ".proof_" ||
  s.endsWith ".rec" ||
  s.endsWith ".recOn" ||
  s.endsWith ".casesOn" ||
  s.endsWith ".noConfusion" ||
  s.endsWith ".noConfusionType" ||
  s.endsWith ".brecOn" ||
  s.endsWith ".below" ||
  s.endsWith ".ibelow" ||
  s.endsWith ".sizeOf_spec" ||
  s.endsWith ".inj" ||
  s.endsWith ".injEq" ||
  s.endsWith ".ctorIdx" ||
  s.endsWith ".toCtorIdx" ||
  s.endsWith ".eq_1" ||
  s.endsWith ".eq_def"

def escapeJson (s : String) : String :=
  s.replace "\\" "\\\\" |>.replace "\"" "\\\"" |>.replace "\n" "\\n"

def main (args : List String) : IO Unit := do
  let outPath := args.headD "/tmp/init_std_graph.jsonl"
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `Init }, { module := `Std }] {}
  let modNames := env.header.moduleNames
  let modData := env.header.moduleData

  -- Collect retained declarations first so we can filter edges to retained def_like constants
  let mut totalRaw : Nat := 0
  let mut defSet : NameSet := {}
  let mut decls : Array (Name × String × String × ConstantInfo) := #[]
  for (n, cinfo) in env.constants.map₁.toList do
    totalRaw := totalRaw + 1
    if isAuxDecl n then
      continue
    let kind := match cinfo with
      | .thmInfo _ => "theorem"
      | .defnInfo _ => "def"
      | .inductInfo _ => "inductive"
      | .ctorInfo _ => "ctor"
      | .opaqueInfo _ => "opaque"
      | .axiomInfo _ => "axiom"
      | _ => "other"
    if kind == "other" || kind == "ctor" then
      continue
    let modStr := match env.getModuleIdxFor? n with
      | some idx =>
        if h : idx.toNat < modNames.size then (modNames[idx.toNat]'h).toString else "unknown"
      | none => "local"
    if kind != "theorem" then
      defSet := defSet.insert n
    decls := decls.push (n, modStr, kind, cinfo)

  -- Write header record (modules + import edges + raw counts) followed by declaration records
  let handle ← IO.FS.Handle.mk outPath .write
  -- Emit module import graph
  let mut modLines : Array String := #[]
  for i in [:modNames.size] do
    let mName := modNames[i]!.toString
    let mut imps : Array String := #[]
    if h : i < modData.size then
      for imp in (modData[i]'h).imports do
        imps := imps.push s!"\"{escapeJson imp.module.toString}\""
    let impsJson := "[" ++ String.intercalate "," imps.toList ++ "]"
    modLines := modLines.push s!"\{\"record\":\"module\",\"name\":\"{escapeJson mName}\",\"imports\":{impsJson}}"
  handle.putStrLn s!"\{\"record\":\"meta\",\"total_raw\":{totalRaw},\"retained\":{decls.size},\"n_modules\":{modNames.size},\"n_defs\":{defSet.size}}"
  for l in modLines do
    handle.putStrLn l

  for (n, modStr, kind, cinfo) in decls do
    -- For theorems: strictly statement-only (cinfo.type), ZERO proof body!
    -- For defs: type union value (if present)
    let mut used : NameSet := {}
    for u in cinfo.type.getUsedConstants do
      if defSet.contains u && u != n then
        used := used.insert u
    if kind != "theorem" then
      if let some val := cinfo.value? then
        for u in val.getUsedConstants do
          if defSet.contains u && u != n then
            used := used.insert u
    let depsList := used.toList.map (fun u => s!"\"{escapeJson u.toString}\"")
    let depsJson := "[" ++ String.intercalate "," depsList ++ "]"
    handle.putStrLn s!"\{\"record\":\"decl\",\"name\":\"{escapeJson n.toString}\",\"module\":\"{escapeJson modStr}\",\"kind\":\"{kind}\",\"deps\":{depsJson}}"
  handle.flush
  IO.println s!"Wrote {decls.size} declarations across {modNames.size} modules (raw={totalRaw}, defs={defSet.size}) to {outPath}"
