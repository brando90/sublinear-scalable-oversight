import SublinearOversight.Scaling

/-!
Each slot in a trusted requirement index belongs to one group. A group
query checks every member, including its pointer. No premise says that
inspecting the shared definition itself can reveal an omission.
-/
namespace SublinearOversight.RealDefectAudit

/-- A checked group exposes a defect exactly when it contains a bad slot. -/
def flags {Slot Hub : Type} (owner : Slot → Hub) (bad : Slot → Prop) (h : Hub) : Prop :=
  ∃ x, owner x = h ∧ bad x

/-- If the checked groups cover all bad slots, any defect produces a flag. -/
theorem covered_detected {Slot Hub : Type} (owner : Slot → Hub) (bad : Slot → Prop)
    (checked : Hub → Prop) (cover : ∀ x, bad x → checked (owner x))
    (existsBad : ∃ x, bad x) :
    ∃ h, checked h ∧ flags owner bad h := by
  obtain ⟨x, hx⟩ := existsBad
  exact ⟨owner x, cover x hx, x, rfl, hx⟩

/-- With a single missing export, exactly its assigned group flags. -/
theorem single_owner {Slot Hub : Type} (owner : Slot → Hub) (lost : Slot) (h : Hub) :
    flags owner (fun x => x = lost) h ↔ owner lost = h := by
  constructor
  · rintro ⟨x, hx, rfl⟩
    exact hx
  · exact fun he => ⟨lost, he, rfl⟩

/-- G nonempty groups, N slots, R reads for one full pass. Uniform independent
starts with replacement miss one bad group with probability ((G-1)/G)^q.
A pass reads at least a statement and pointer per slot. With no caching
between starts, expected reads qR/G must be at least 2(19/20)N. -/
theorem partition_read_floor (G N R q : Nat) (positive : 0 < G)
    (cost : 2 * N ≤ R) (miss : 20 * (G - 1) ^ q ≤ G ^ q) :
    19 * G ≤ 20 * q ∧ 38 * N * G ≤ 20 * q * R := by
  have starts := single_defect_95 G q positive miss
  refine ⟨starts, ?_⟩
  calc
    38 * N * G = (19 * G) * (2 * N) := by
      change (19 * 2) * N * G = _
      ac_rfl
    _ ≤ 20 * q * R := Nat.mul_le_mul starts cost

/-- Two slots share a group. The second slot is missing. -/
theorem witness_group :
    (∃ h, h = true ∧ flags (fun _ : Bool => true) (fun x => x = true) h) ∧
    (flags (fun _ : Bool => true) (fun x => x = true) true ↔ true = true) := by
  exact ⟨covered_detected _ _ _ (by intros; rfl) ⟨true, rfl⟩, single_owner _ _ _⟩

/-- Two groups and three slots. Five starts leave a 1/32 miss chance. -/
theorem witness_floor :
    19 * 2 ≤ 20 * 5 ∧ 38 * 3 * 2 ≤ 20 * 5 * 8 :=
  partition_read_floor 2 3 8 5 (by decide) (by decide) (by decide)

/-- A concrete index lists member IDs and the number of distinct definitions
read in each group. Every member costs a pointer and a statement. -/
def passReads : List (List Nat × Nat) → Nat
  | [] => 0
  | (members, shared) :: rest => 1 + 2 * members.length + shared + passReads rest

/-- A Boolean scan of the index detects precisely the listed missing ID. -/
theorem scan_iff (groups : List (List Nat × Nat)) (lost : Nat) :
    groups.any (fun g => g.1.contains lost) = true ↔
    lost ∈ (groups.map Prod.fst).flatten := by
  simp

/-- Derive the per-pass cost assumption from the actual list of groups. -/
theorem index_cost (groups : List (List Nat × Nat)) :
    2 * (groups.map Prod.fst).flatten.length + groups.length ≤ passReads groups := by
  induction groups with
  | nil => simp [passReads]
  | cons g gs ih =>
    rcases g with ⟨members, shared⟩
    simp only [List.map_cons, List.flatten_cons, List.length_append,
      List.length_cons, passReads]
    omega

/-- A partition contains one occurrence per slot. Given the one-group miss
bound, clear the denominator of the uniform expected cost q * passReads / G.
The extra G term charges a lookup on each start. -/
theorem index_budget (groups : List (List Nat × Nat)) (q : Nat)
    (positive : 0 < groups.length)
    (miss : 20 * (groups.length - 1) ^ q ≤ groups.length ^ q) :
    19 * groups.length * (2 * (groups.map Prod.fst).flatten.length + groups.length)
      ≤ 20 * q * passReads groups :=
  Nat.mul_le_mul (single_defect_95 _ q positive miss) (index_cost groups)

/-- Two groups cover three slots and share one definition in the first group. -/
theorem witness_index :
    let gs : List (List Nat × Nat) := [([0, 1], 1), ([2], 0)]
    gs.any (fun g => g.1.contains 1) = true ∧ passReads gs = 9 ∧
      19 * gs.length * (2 * (gs.map Prod.fst).flatten.length + gs.length)
        ≤ 20 * 5 * passReads gs := by
  dsimp only
  exact ⟨by decide, by decide, index_budget _ 5 (by decide) (by decide)⟩

end SublinearOversight.RealDefectAudit
