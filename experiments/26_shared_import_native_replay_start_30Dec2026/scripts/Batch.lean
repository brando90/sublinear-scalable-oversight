import Lean

/- Use an unchanged environment for every input. Discard each returned environment.
   The caller changes only the first import line for the Mathlib group. -/
open Lean in
run_cmd do
  let base ← getEnv
  let opts := (← getOptions).setBool `Elab.async false
  let some dir ← IO.getEnv "REPLAY_DIR" | throwError "REPLAY_DIR required"
  let ids ← IO.FS.lines (dir ++ "/ids")
  for id in ids do
    let source ← IO.FS.readFile (dir ++ "/" ++ id ++ ".lean")
    let start ← IO.monoMsNow
    let (_, msgs) ← Lean.Elab.process source (base.setMainModule (.mkSimple ("Trial_" ++ id)))
      opts (some "Check.lean")
    let mut lines := #[]
    for msg in msgs.toList do
      let line ← if msg.severity == .information then msg.data.toString else msg.toString
      lines := lines.push line.trim
    let result := Json.mkObj [("id", toJson id), ("code", toJson (if msgs.hasErrors then 1 else 0)),
        ("log", toJson (String.intercalate "\n" lines.toList)), ("ms", toJson ((← IO.monoMsNow) - start))]
    IO.FS.writeFile (dir ++ "/" ++ id ++ ".json") result.compress
