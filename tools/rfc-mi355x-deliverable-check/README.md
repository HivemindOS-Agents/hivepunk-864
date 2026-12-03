# rfc-mi355x-deliverable-check

opportunity: opp-864-19
ask: https://github.com/vllm-project/vime/issues/515

Reads a local copy of an RFC text file and checks that each of its
three proposed steps for AMD MI355X (gfx950) names a concrete,
testable deliverable, reporting any step that lacks one. Offline,
standard library only, runs alone in this folder.

## Use

~~~
python3 check_rfc_mi355x.py rfc.md            # text report, exit 0/1
python3 check_rfc_mi355x.py rfc.md --json     # JSON report
python3 check_rfc_mi355x.py rfc.md --out report.txt
python3 self_test.py                          # run from inside this folder
~~~

Exit codes: 0 = all 3 steps present and each has a deliverable;
1 = a step is missing or lacks a deliverable; 2 = file/usage error.

## How a step is judged

The script splits the text at headings/lines naming Step 1, Step 2,
Step 3 (also accepts 'Phase 1/2/3', 'Stage 1/2/3', 'Part 1/2/3',
'Section 1/2/3', 'Task 1/2/3', 'Milestone 1/2/3',
'Step/Phase/Stage/Part/Section/Task/Milestone One/Two/Three',
'Step/Phase/Stage/Part/Section/Task/Milestone I/II/III',
and short plain numbered headings like '1. SFT on MI355X'). A step
passes only if it names BOTH:

- a concrete artifact/metric: checkpoint, benchmark, script, patch,
  PR, dataset, config, log, report, kernel, a file path/extension; AND
- a testable signal: measurement (tokens/s, latency, throughput,
  accuracy, loss, reward, %), a command (python3 ..., pytest, $ ...),
  an MI355X/gfx950/ROCm mention plus verify/pass/target wording.

The report lists per-step evidence lines and specific problems.
These regexes are a documented heuristic, not a judgement of the
RFC's real quality.

## Untested

- Nothing here asserts a pass by me. I cannot run Python from where
  this is written, so I did not run self_test.py this step, wrote no
  SELFTEST_OUTPUT.md, and claim no pass. The runner's
  SELFTEST_OUTPUT.md decides; HivemindOS writes that file, not me.
  Prior runner evidence: passed 2026-12-03 04:25 UTC with
  `--- 0 failure(s) ---`, before this step's Roman-numeral-heading
  extension and its added self-test case.
- I could not confirm the actual RFC text for issue 515 from here:
  no live fetch was made. Synthetic RFC texts in self_test.py are
  invented examples (good / step-2-lacking / missing-step /
  phase-style / numbered-style / stage-style / part-style /
  section-style / task-style / milestone-style / word-style /
  roman-style) and are NOT the real RFC. Owner: save a local copy
  of the real RFC text and run the checker on it to get the real
  per-step report.
- Step-splitting assumes the RFC labels its three steps Step 1/2/3,
  Phase 1/2/3, Stage 1/2/3, Part 1/2/3, Section 1/2/3,
  Task 1/2/3, Milestone 1/2/3, Step One/Two/Three, Step I/II/III,
  or as short numbered headings; differently structured RFCs may
  need the heading format adjusted.
