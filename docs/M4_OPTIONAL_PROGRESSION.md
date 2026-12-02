# Optional Adventure progression pilot

Tracking #128, parent #97. The owner reported successful functional
MVP testing and explicitly chose optional, disableable XP and Level.
Default off is the conservative implementation decision. This is a
disposable-demo usability pilot, not production adoption or evidence
of learning efficacy. The remaining qualitative gates in
[M4_XP_PREVIEW.md](M4_XP_PREVIEW.md) still apply.

## Projection contract

`m4_progression.py` projects the five existing participation-v1
milestones, at 100 cosmetic XP each, once per distinct award identity
within the report's exact learner/content/review/audit scope. Both
the fictional preview and the demo use the same finite calculation
and title sequence: 0–500 XP, levels 1–6. Progression version:
`participation-xp-v1`. No new award is issued. Scientific rules must
remain locked. The projection checks rule versions, the expected
rule set, thresholds and award identity; it trusts the participation
engine's validated projection, not arbitrary supplied reports.
Replaying the same scoped history gives the same XP regardless of
display preference. There is no cross-snapshot credit or persistent
reward balance. No XP from raw review counts, speed, self-ratings,
quests, personal best, or weekly goal counts.

## Try it in an existing demo workspace

```bash
uv run python -m english_exam.m4_demo gallery --workspace "$demo" --xp
uv run python -m english_exam.m4_demo gallery --workspace "$demo" --no-xp
```

The first command exports an experimental XP panel calculated from
the existing demo history, not the fictional three-badge scenario.
Select its native disclosure heading to hide/show the panel without
JavaScript. The second command produces a new export with no panel.
Old exports remain snapshots. These flags override only the current
export. The [local preferences contract](M4_DEMO_PREFERENCES.md) (#130)
provides a separate saved setting; missing preference means off.
Existing demo workspaces need no initialization or migration.
The original fictional previews remain unchanged in meaning.

The [private learner progression stage](M4_PRIVATE_PROGRESSION.md)
extends the same projection to ordinary private exports by explicit opt-in.
The synthetic workspace is trusted local storage, not a security sandbox. Do not
substitute real learner inputs. No actual learner files are used in
tests. The panel clearly labels participation, not language proficiency.
Existing verified PNG art, achievement cards, offline CSP and accessible
native progress controls remain unchanged. No new asset bytes.

## Remaining evaluation

Observe whether hiding and omitting the panel are understandable,
whether XP adds useful information beyond badges, whether the display
suggests mastery or creates pressure to repeat or practice late, and
whether mobile/keyboard/assistive use is satisfactory. Owner preference
and functional success are recorded, not invented task ratings or
learning outcomes. The owner subsequently confirmed all five qualitative checks;
see M4_PRIVATE_PROGRESSION.md. Persistent rewards and wider release
remain outside this stage.
No changes to scheduler, scientific criteria, database, content gates,
Android or publication. #96 deferred, D-010 unchanged, #97 open.
