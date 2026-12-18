# Reference model diagrams

These diagrams are generated from the canonical Reference LinkML export
(`dist/linkml/consolidated-reference.yaml`). They do not describe the derived
FDP constraints. The authoritative model remains the modular LinkML schema;
do not edit the rendered SVGs or the diagram manifest by hand.

Each of the `plantuml/` and `mermaid/` directories contains:

- `overview.svg`: all modeled classes and direct relationships;
- `full.svg`: all modeled classes, relationships and non-modeled-range properties;
- `classes/<CanonicalClass>.svg`: the selected class, its own attribute rows,
  and all directly incoming and outgoing modeled relationships.

An arrow points from the owning class to the modeled range class. The label
uses the exact property CURIE and the cardinality at the target, with M
(Mandatory) or R (Recommended). No inverse multiplicities or undeclared
inheritance are inferred. External class ranges and literal ranges appear as
attribute rows. Mermaid groups self-loop labels only when their endpoints,
cardinality and requirement agree. The focused class uses the teal highlight;
core, supporting and tabular classes use the corresponding module colors.

The full view is deliberately detailed: open the SVG in a separate browser tab
and zoom, or use the individual class views for easier reading.

`manifest.json` records the model version, canonical Reference digest, local
renderer toolchain, relative paths, file sizes, SHA-256 digests and coverage
counts. Diagram artifacts are independent of the existing SHACL/distribution
release manifest.

To regenerate and verify the diagrams, follow
[the local renderer setup](../../scripts/linkml_migration/diagram_tools/README.md).
