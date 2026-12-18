# Local diagram rendering toolchain

The renderer uses local PlantUML, Graphviz and Mermaid CLI; it sends no schema
content to an external rendering service.

Qualified Linux toolchain (see `dist/diagrams/manifest.json` for the precise
recorded versions and digests):

- Python 3.12.16; LinkML and linkml-runtime 1.12.1, with the repository's existing dependencies
- PlantUML 1.2025.10; JAR SHA-256:
  `4a01ea09b317180fb8e7eef712dfdca725409d2ee1919e4b5adfe9d8362b6fe5`
- OpenJDK 21.0.13.1 and Graphviz 2.42.4
- Node.js 24.24.0, Mermaid CLI 11.12.0, Mermaid 11.17.2 (npm lock)
- Chromium 131.0.6778.0 (from the locked @sparticuz/chromium package)
- DejaVu Sans font, SHA-256 digest recorded in the manifest; Liberation fonts
  (`fonts-liberation` on Debian) for Chromium's fallback text measurements

Use a scratch directory outside the repository for the renderer dependencies.
With the qualified Python environment active, Java, Graphviz, Fontconfig and
DejaVu Sans and Liberation fonts installed, and a verified local PlantUML JAR:

```bash
TOOLS="$(mktemp -d)"
cp scripts/linkml_migration/diagram_tools/{package.json,package-lock.json,configure_chromium.cjs} "$TOOLS/"
PUPPETEER_SKIP_DOWNLOAD=true npm ci --prefix "$TOOLS"
node "$TOOLS/configure_chromium.cjs" "$TOOLS/puppeteer.json"
# Set PLANTUML_JAR to the absolute path of the verified JAR.
python scripts/linkml_migration/generate_diagrams.py --root . --write \
  --plantuml-jar "$PLANTUML_JAR" --mmdc "$TOOLS/node_modules/.bin/mmdc" \
  --puppeteer-config "$TOOLS/puppeteer.json"
python scripts/linkml_migration/generate_diagrams.py --root . --check \
  --plantuml-jar "$PLANTUML_JAR" --mmdc "$TOOLS/node_modules/.bin/mmdc" \
  --puppeteer-config "$TOOLS/puppeteer.json"
```

The existing model synchronization check must pass before rendering. If it
fails after editing the source model, regenerate the LinkML/SHACL artifacts
with the existing `sync_artifacts.py --write` workflow first. The diagram
generator checks rendered labels and relationships before writing and reports
missing, changed or unexpected SVGs. A separately managed `--source-dir`
may be used for reviewing intermediate PlantUML/Mermaid source files; these
are not production artifacts.

The exact same local renderer environment is required for strict byte-level
comparison. CI uses a Python 3.12.16 Debian trixie container on an Ubuntu runner with Node 24.24.0 and the lockfile. The manifest records the exact Java, Graphviz and font versions/digest; both cross-seed checks require strict byte equality. A changed system dependency must be investigated and qualified, not bypassed.
