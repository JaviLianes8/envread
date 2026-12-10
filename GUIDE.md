# Reading configuration

An explicit mapping gives each test its own environment. A prefix is added to
the key before lookup. By default an empty string counts as a value, not as a
missing key.

```pycon
>>> from envread import Env
>>> cfg = Env({"APP_PORT": "8020", "APP_DEBUG": "off"}, prefix="APP_")
>>> cfg.int("PORT"), cfg.bool("DEBUG")
(8020, False)
>>> cfg.int("WORKERS", 4)
4
```

Omit a required value and the reader raises `MissingEnvError`. A malformed
value raises `InvalidEnvError`. `load` aggregates configuration errors into
`EnvValidationError.errors`. Mark sensitive fields with `secret=True` or
give a dataclass field the `Secret` type. Reading the raw string or calling
`reveal()` deliberately returns it. The CLI's `get` prints its successful
result, so do not use that command for a secret in a shared terminal.

```pycon
>>> from envread import Secret, parse_dotenv
>>> str(Secret("sample"))
'***'
>>> parse_dotenv("NAME=green\nLABEL=${NAME}", environ={})
{'NAME': 'green', 'LABEL': 'green'}
```

`read_dotenv` reads a UTF-8 file without changing the environment.
`load_dotenv` copies selected entries into the process environment. A null
character cannot be stored there. The Windows limit is measured in UTF-16
code units, including the key and equals sign. Both checks run before any
entry is written. Other OS errors may still occur when assigning variables.

Pass a trusted dataclass type to `load`. The CLI's `module:Class` form imports
the module, which runs its top-level Python code. A text spec needs no imports.
The dynamic JSON getter returns `Any`; narrow its result before using it.
`var` also returns `Any` for dataclass-field assignment: annotate the field.

## Upgrading from 0.2.0

Distribution, import and console command are all named `envread`.
The thirteen exports retain their existing call patterns. Before 1.0, a null
could cause a partial load; now it produces a line-numbered `DotenvError`.
No external service, network connection or runtime dependency is needed.

A hash immediately after an equals sign is literal (`K=#note`). Whitespace
before it starts a comment (`K= #note` has an empty value), matching
python-dotenv 1.2.4. Version 1.1.1 read that second spelling as `#note`.

A value has a limit of 1,048,576 characters after expansion. A file can assign
8,388,608 key and value characters in total, counting repeated assignments.

Dotenv and plain-text spec files accept UTF-8, with or without a BOM, up to 16 MiB.
The string parser accepts up to 16,777,216 characters. Invalid UTF-8 produces a
line-numbered diagnostic without repeating bytes from the file.

The CLI exits 1 quietly if its output consumer goes away. Other output errors
and unavailable or closed streams return 1, with a diagnostic on stderr when
it is available. Help and version are never sent to stderr as a fallback. Usage errors do
not repeat unrecognized arguments.
