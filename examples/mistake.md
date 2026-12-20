# Example: a mistakes-ledger entry

*A real entry, lightly shortened. It's about the system itself, so nothing personal is in it.*

```markdown
## M-028 — 2026-12-16 — caught by INEOS — kind: silent failure
- **What happened:** after a pull request merged, an instructions file carried two copies of the floor: the new twelve rules and an old seven-line block below them. The test passed, since every rule's words were present.
- **Why:** the test checked presence only, not that the floor appears once; and nobody read the merged file after resolving the merge, only its green check.
- **Prevention:** the test now fails unless the "The floor" heading appears exactly once (confirmed failing on the old file) · **control:** test · **status:** built
```
