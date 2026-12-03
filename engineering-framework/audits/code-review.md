# Independent code review procedure

1. Read ticket/acceptance criteria and inspect the diff.
2. Trace the complete execution path, including callers, persistence and frontend use.
3. Check business invariants and backward compatibility.
4. Check authorization at the server and resource level.
5. Check validation, error handling, concurrency and transaction semantics.
6. Check performance characteristics and resource bounds.
7. Inspect tests: do they fail before the fix and pass after it where practical?
8. Run relevant format, lint, compile, tests and static analysis.
9. Report only actionable findings; separate defects from preferences.
10. Re-review changed lines after remediation.

Review output: APPROVE, APPROVE_WITH_COMMENTS or REQUEST_CHANGES. Explain scope and checks not run.
