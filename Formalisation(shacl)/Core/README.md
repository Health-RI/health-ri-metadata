# Health-RI Core Shapes

The **FDP-specific** core SHACL shapes for v2.1.0 are available in three layouts. Each layout serves a different FDP publication or RDF instance validation workflow. For independent Reference validation, use the separate [Reference distribution](../Reference/); see the [SHACL overview](../README.md#which-shapes-should-i-use).

The 27 Turtle files and `Properties.yaml` are generated from the LinkML Reference schema, FDP profile and vocabulary policy. They are not editable sources. Follow the [LinkML contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md) to regenerate them. The [ValueLists](ValueLists/) TSV files are maintained vocabulary inputs.

## Which shapes should I use?

| Directory | v2.1.0 layout | Purpose |
|---|---|---|
| [PiecesShape](PiecesShape/) | 19 individual class shape files | Main and supporting class shapes used to build the combined outputs and as input to `FAIRDataPointSchemaTool`. |
| [FairDataPointShape](FairDataPointShape/) | 7 schema bundles | Schema-specific groupings of the individual shapes, configured in `Properties.yaml` and prepared for FDP use. |
| [ValidationShape](ValidationShape/) | 1 combined shape file | All FDP individual shapes in a single graph for FDP-oriented RDF instance validation. |

## Packaging and consumers

The individual shapes in `PiecesShape` are grouped by schema into `FairDataPointShape` bundles, using the groupings defined in `Properties.yaml`, or combined into `ValidationShape` for RDF instance validation. `FAIRDataPointSchemaTool` consumes the individual pieces for schema publication to a FAIR Data Point. The `FairDataPointShape` bundles provide another path for supplying shapes to a FAIR Data Point.

In the diagram, solid arrows show shape aggregation or use, while the dashed arrow identifies configuration. Colors distinguish **SHACL artifacts** (blue), **configuration** (amber), **tools and validation activities** (gray), and the **FAIR Data Point service** (green).

```mermaid
flowchart TD
    P["PiecesShape"] -->|group by schema| F["FairDataPointShape"]
    P -->|combine all shapes| V["ValidationShape"]
    Y["Properties.yaml"] -.->|schema groupings| F
    P --> S["FAIRDataPointSchemaTool"]
    S --> D["FAIR Data Point"]
    F --> D["FAIR Data Point"]
    V --> I["RDF instance validation"]

    classDef artifact fill:#DBEAFE,stroke:#2563EB,color:#172554;
    classDef configuration fill:#FEF3C7,stroke:#B45309,color:#451A03;
    classDef tool fill:#F1F5F9,stroke:#64748B,color:#0F172A;
    classDef service fill:#DCFCE7,stroke:#15803D,color:#14532D;

    class P,F,V artifact;
    class Y configuration;
    class S,I tool;
    class D service;
```

[Properties.yaml](Properties.yaml) defines the pieces included in each schema bundle, the schemas to publish, FDP resource relationships, the schema version, and the input/output locations. For v2.1.0, its `inputDir` references the upstream `v2.1.0` tag.

The legacy Excel-based SHACL templates are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8/Formalisation%28shacl%29/Core/SHACL_pipeline_templates). They are not inputs to the current pipeline.

## Validation considerations

All three SHACL layouts are based on the FDP-oriented specification, not directly on the Reference LinkML model. They therefore retain FDP-specific validation adaptations, including the relaxed minimum cardinality of `dcat:dataset` for catalogues and the additional mandatory `dct:title` constraint for distributions.

In particular, the combined `ValidationShape` graph should not be interpreted as an independent implementation of the reference specification.

See [FDP-specific validation rules](../../Documents/README.md#fdp-specific-validation-rules) for the precise differences and their rationale. Inspect the actual SHACL revision used by your workflow to determine which constraints are enforced.
