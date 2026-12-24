# Maintaining CodeCraft

Keep the complete domain agent under `package/`, with declared tools and skills matching the contents of `agent.toml`. Package tools run with isolated Python 3.12 and use the standard library. Keep paths confined to the assigned workspace and bound each JSON response to 48 KiB.

Keep README.md in English with a current-language badge and links to each capability. Put translations in separate files. Published documentation covers user-facing operation. Keep the release self-contained and omit user data, temporary files and signing secrets. Preserve the full CC BY-NC 4.0 license and the separate written authorization requirement for commercial use.
