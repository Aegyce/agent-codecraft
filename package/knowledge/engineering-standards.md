# Workspace engineering practices

Start with the package manifest and the paths that own the requested behavior. Follow references from an entry point to its implementation and tests. Generated output and dependency directories rarely show the source of a defect.

For a replacement, locate a unique block of surrounding text. Check a unified diff for unintended changes to indentation, line endings and adjacent code. When a match is ambiguous, find more context. Existing callers, stable formats and project constraints determine which behaviors a change must preserve.

Run the project's test suite in its execution sandbox. A timeout, a missing runner or a truncated excerpt limits what can be inferred. Include the selected project directory, runner and exit status in the handoff.
