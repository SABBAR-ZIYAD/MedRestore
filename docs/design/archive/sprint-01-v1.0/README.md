# MedRestore — Sprint 1 documentation package

**Start here:** [SPRINT-01-ARCHITECTURE.md](SPRINT-01-ARCHITECTURE.md)

This package consolidates the architecture discussion from T1.1 to T1.14. T1.1–T1.13 were explicitly validated in the conversation; T1.14 was presented and is included for final review. This is design documentation, not an implemented backend.

## Open in VS Code

1. Extract the ZIP, keeping the folder structure intact.
2. In VS Code, select **File → Open Folder** and choose `MedRestore-Sprint-01`.
3. Open `SPRINT-01-ARCHITECTURE.md` and press **Ctrl+Shift+V** (Windows/Linux) or **Cmd+Shift+V** (macOS) for the Markdown preview. SVG diagrams use relative links and render in the preview without Mermaid or Graphviz extensions.
4. Open any SVG directly in a browser or use the VS Code image preview. The `sources/` directory contains editable Graphviz DOT definitions. The PNG is a fallback for the global architecture.

## Files

- `SPRINT-01-ARCHITECTURE.md`: complete requirements, actors, domains, service sheets, technology/database matrix, communication matrix, infrastructure, security, resilience, architectural justification and Sprint 2 handoff.
- `diagrams/`: rendered SVG figures, plus a PNG of the global architecture.
- `sources/`: corresponding editable DOT sources.

To regenerate a figure after editing a DOT file (optional, requires Graphviz installed):

```bash
dot -Tsvg sources/13-global-architecture.dot -o diagrams/13-global-architecture.svg
```

All diagrams are static architecture/design views, not evidence of a running application. No source code, model checkpoints, Docker images or credentials are included. The existing ML repository remains separate until implementation.
