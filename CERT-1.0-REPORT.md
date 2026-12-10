# envread 1.0.0 certification report

Reviewed revision: `b4392d6a0de5298a18158269e587823d70e781af`. Neither release archive contains this report.

## Final scorecard

| Item | Result | Evidence |
| --- | --- | --- |
| 1 | PASS | Thirteen public exports and 24 inspectable signatures compared with PyPI 0.2.0. Intentional behavior differences are documented. |
| 2 | PASS | All public names resolve from `envread`; examples use package imports. |
| 3 | PASS | Runnable examples for all exported objects, two guide transcripts and four README blocks passed. |
| 4 | PASS | Strict mypy passed and the wheel ships `py.typed`. The guide describes the typing of JSON and dataclass fields. |
| 5 | PASS | Typed, bounded diagnostics; documented distinctions between ordinary errors and masked secret errors. All checks used fictitious inputs. |
| 6 | PASS | Contracts cover typed getters, expansion, precedence, transactional assignment, stream failures and literal inputs. |
| 7 | PASS | Pinned CPython and python-dotenv references. Independent synthetic dotenv comparisons, a seeded grammar oracle and native Windows size boundaries agreed with the documented scope. |
| 8 | PASS | Fresh wheel and real PyPI 0.2.0 upgrade passed in separate environments. Independent fresh and upgrade tests on Windows 3.14.6 used the exact release wheel. API, both launchers and pip check passed. |
| 9 | PASS | Windows and Ubuntu covered closed readers, unavailable streams, real full output, invalid file encoding and size limits. The caller's streams were preserved. |
| 10 | PASS | Eight Windows interpreters and Ubuntu 3.14.4 verified; skip reasons are recorded below. |
| 11 | PASS | Both native archives passed strict Twine; README and guide document CLI usage and value masking. |
| 12 | PASS | The dated 1.0.0 changelog records deliberate behavior changes. |
| 13 | PASS | Version 1.0.0, Production/Stable, Python 3.10 through 3.14, MIT metadata and no runtime dependencies. |
| 14 | PASS | All 28 wheel and 30 sdist entries inspected. RECORD, license, typing marker and console launcher verified. |
| 15 | PASS | Ruff format and lint, strict mypy and pytest passed on the reviewed release. |
| 16 | PASS | A separate reviewer verified the exact archive members, the source pins, nine interpreter records, both mutation rounds and the fixed public diagnostic paths on a fresh and upgraded wheel. |
| 17 | Ready | Release branch derives from main; the merge and registry verification are recorded separately. |
| 18 | PASS | Twenty-four Windows author mutations and one Ubuntu formatter mutation were detected; twenty-four independent mutations were detected in a separate round. |
| 19 | PASS | Five distinct independent reviewers converged on the final candidate. |

## Interpreter results

| CPython | Passed | Skipped |
| --- | ---: | ---: |
| Windows 3.10.19 | 303 | 12 |
| Windows 3.11.9 | 305 | 10 |
| Windows 3.11.11 (Blender) | 305 | 10 |
| Windows 3.12.12 | 305 | 10 |
| Windows 3.13.2 | 305 | 10 |
| Windows 3.13.17 | 305 | 10 |
| Windows 3.14.2 | 305 | 10 |
| Windows 3.14.2t (GIL disabled) | 305 | 10 |
| Ubuntu 3.14.4 (WSL, unprivileged user) | 312 | 3 |

Windows omits POSIX-only tests; 3.10.19 also omits two tests for the standard-library TOML reader. Ubuntu omits Windows-specific behavior.

## Distribution and upgrade

The baseline wheel from public PyPI (0.2.0) had SHA-256 `72c49de83fba8e70445352b8ad72b6ccb2f20a132c001bcdf0e730daab9d1fe4`. The audited 1.0.0 wheel had SHA-256 `d008251a28936846ada7a17d14c03a30f08874e8cfbb48a134b9a932252417a7`, and the audited sdist had SHA-256 `bed2312d13b389a2ba2a086e15a677f90828560365ed2b00a753e965c10bfe81`.

## Independent reviews

- A, Public API and docs: compatibility, structured fields, bounded diagnostic text, and how secret-masked results are presented.
- B, References: both pinned sources and 120 fictitious dotenv documents reproduced; the documented comment-only assignment difference was checked.
- C, CLI and portability: closed and unavailable streams, bounded diagnostic text, output that cannot be encoded, and the difference between a quiet validation report and a configuration error.
- D, Distribution: clean install and true upgrade from 0.2.0 independently verified on the exact wheel; both archive inventories checked against the final Git tree.
- E, Mutation: twenty-four independently selected changes detected by named tests. Each patch was restored and the original source verified.