# Benchmark integration

> Status: **input ready, no suite**, 2026-12-06. Twelve replay records and a
> deterministic regression report exist; no benchmark suite, sample, threshold
> or ecosystem result exists in this repository.

## 1. Boundary

`jcheng-benchmark` owns ecosystem measurement: suite declarations, samples,
aggregation, thresholds and provenance-labelled reports. This repository owns
skill definitions and their invocations/results. It does not define a metric,
choose a sample size, set a business threshold or report a success rate.

A skill result is an input to a future suite, not an ecosystem result. A mock
result is a fixture, not a sample.

## 2. What v0.2.0 has and does not have

Has:

- Twelve hash-pinned historical records and a `replay-report.v1` regression
  report (8 match, 0 regression, 4 incomparable on the traditional provider).
- A fixed metric vocabulary in
  [SKILL_VALIDATION_PROTOCOL.md](SKILL_VALIDATION_PROTOCOL.md): success rate,
  physical verification rate, false success rate, latency, position/orientation
  error, failure detection rate, unknown rate, replay regression rate,
  cross-embodiment adaptation cost and definition reuse rate.

Does not have:

- A benchmark suite or suite ID in `jcheng-benchmark`.
- A sample set, recorded run or baseline for a physical skill.
- A metric threshold or acceptance target owned by a suite.
- A report that claims a measured hardware success rate.
- A cross-device comparison.

`ACCEPTANCE.md` reports L0/L1/L2/L4 offline results for this repository; it
does not make an ecosystem measurement claim. A replay report is an input to a
suite, not a suite result.

## 3. What a future suite would need

Before a suite can consume a skill:

1. A reviewed consumer format. If the suite parses a skill definition or a
   result, the format must be proposed to `jcheng-interfaces` first; the current
   schemas are repository-local.
2. A declared skill ID and version, a binding ID and an embodiment reference.
3. A result document with the evidence class (`mock`, `offline`, `replay`,
   `hardware`) and an explicit simulated flag.
4. A sample definition: how many invocations, under which cell and observation
   conditions, with which operator authorization.
5. A metric and threshold owned by the benchmark suite, or an empty threshold
   that produces an `inconclusive` report.
6. Provenance: dataset, commit, contract hash, binding hash and skill
   fingerprint.
7. A failure policy: rejected, failed and unknown results are counted, not
   dropped.
8. A pre-registered sample size and threshold; an underpowered or incomparable
   run is `Inconclusive`, not a pass.

## 4. Comparisons that would become possible

| Comparison | Prerequisite |
|---|---|
| Traditional vs learned provider for one skill | A real provider of each kind, the same definition and binding, benchmark-owned suite |
| One skill across two robots | M6 hardware evidence on both robots and a suite with separate samples |
| A skill version regression | A released version, a recorded baseline and the same suite |
| Mock vs hardware | Both evidence classes recorded; never merged into one success rate |

## 5. Non-goals

- A benchmark suite in this repository.
- A threshold chosen by a skill definition.
- A report that mixes mock and hardware samples.
- A cross-device transfer claim from mock results.
- A leaderboard or a marketing metric.

## Related

- [Skill model](SKILL_MODEL.md)
- [Source of truth](SOURCE_OF_TRUTH.md)
- [Cross-embodiment](CROSS_EMBODIMENT.md)
- [`jcheng-benchmark`](https://github.com/JCHENG-Robotics/jcheng-benchmark)
- [`.github` boundary specification](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-boundaries.md)
