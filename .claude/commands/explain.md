---
description: Teach one file of Frugalia and finish with 3 quiz questions
argument-hint: <path/to/file>
---

Explain the file `$ARGUMENTS` to the owner, who is learning.

1. Read the whole file, including its header, REFERENCE block and COMMON MISTAKES footer.
2. Explain, in plain language:
   - what problem the file solves inside Frugalia and which SRS IDs it covers;
   - each function: inputs, output, the algorithm step by step, and WHY it is designed that way;
   - the Kubernetes / Prometheus / MCP / Python concepts it relies on (one short paragraph each);
   - how it connects to the files in DEPENDS ON and USED BY.
3. Point out the edge cases and the tests that cover them.
4. End with exactly 3 quiz questions (one "what", one "why", one "what if") and do NOT give the
   answers until the owner replies.
5. Do not change any file. Never run git commands.
