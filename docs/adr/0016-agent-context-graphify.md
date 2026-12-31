# ADR-0016: Agent context = intent docs + Graphify graph + CLAUDE.md/AGENTS.md
Status: Accepted (2026-12-30)

## Decision
Three layers:
1. Hand-written intent (PRD, CONTEXT, ARCHITECTURE, EDIT_ENGINE, ADRs).
2. **Graphify** knowledge graph (tree-sitter, local, free). `graph.json` + `GRAPH_REPORT.md` committed, rebuilt by a git hook, checked in CI, **local MCP server** registered. The hosted endpoint is never used.
3. `CLAUDE.md` + `AGENTS.md` as entry points.

Understand-Anything is not used.
## Consequences
Future agents can query structure and read the reasons before changing code. Some churn in commits from `graph.json`.
