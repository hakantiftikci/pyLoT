---
description: mirror AI artifacts to the project repository
---
// turbo-all
Whenever an artifact is created or modified in `C:\Users\Esteban\.gemini\antigravity\brain\<conversation-id>`, it must be mirrored to the project repository at `c:\TMP\SOURCE\merge-LawsOfThought\syncLOT\gemini-help\<conversation-id>\`.

### Steps:
1. Identify the current `<conversation-id>` (e.g., from the path of the artifact being edited).
2. Ensure the destination folder `gemini-help/<conversation-id>/` exists in the repository.
3. After every `write_to_file` or `replace_file_content` call to the brain directory, immediately run a command to copy the updated file to the mirrored directory.

Example:
```powershell
copy C:\Users\Esteban\.gemini\antigravity\brain\39f0b7c6-195c-4db4-a3dc-674756fac984\task.md c:\TMP\SOURCE\merge-LawsOfThought\syncLOT\gemini-help\39f0b7c6-195c-4db4-a3dc-674756fac984\
```
