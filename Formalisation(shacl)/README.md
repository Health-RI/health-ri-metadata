# SHACL materials

Contains two independent Core-model SHACL distributions and supporting materials for the Health-RI metadata schema.

## Which shapes should I use?

| Distribution | Generated outputs | Use |
|---|---|---|
| [Reference](Reference/) | [19 individual class shapes](Reference/PiecesShape/) and [1 combined validation graph](Reference/ValidationShape/HRI-Reference-Datamodel-shapes.ttl) | Validate against the machine-readable Reference model, independently of FDP implementation choices. |
| [Core (FDP)](Core/) | 19 individual class shapes, 7 FDP bundles, [1 combined validation graph](Core/ValidationShape/HRI-Datamodel-shapes.ttl) and `Properties.yaml` | Validate for FDP or publish schemas to an FDP using the existing packaging interfaces. |

For comprehensive validation of RDF instances, use the corresponding combined graph, not an isolated class file. Do not combine the two distributions: their shape identifiers are distinct, but they target the same RDF classes and enforce different requirements. For example:

| Property | Reference | FDP |
|---|---|---|
| Catalog / `dcat:dataset` | `1..n` | `0..n` |
| Distribution / `dct:title` | `0..n` | `1..n` |

## Reference validation scope

The Reference generator ([generate_reference_shacl.py](../scripts/linkml_migration/generate_reference_shacl.py)) resolves the canonical [schema modules](../schema/) directly and uses the existing [vocabulary registry and value lists](../vocabularies/). It does not read the FDP profile or derived FDP model. Reference shapes cover all 19 classes and 165 class–property pairs in v2.1.0. They retain the model's cardinalities (Recommended properties have minimum zero), broad literal ranges, explicit datatypes and modeled class ranges. Modeled class ranges use `sh:class`, not FDP nested `sh:node` constraints. External ranges represented as IRIs in LinkML are checked for IRI kind, not external RDF class membership.

The existing vocabulary registry's two `enforced_sh_in` lists and two `enforced_uri_pattern` rules are used; recommended external vocabularies and TSV lists do not become closed-list constraints. The registry's existing terms are retained, including the nine-value Distribution status list; this task does not reconcile vocabulary policy with conflicting narrative guidance. External terminology membership and other prose-only requirements are not automatically validated. There are no DASH settings, default values, closed shapes or FDP bundles in the Reference distribution.

The Reference shape identifiers use `http://data.health-ri.nl/core/reference/`; the RDF class and property IRIs are unchanged. The existing FDP shape identifiers, paths and publication interfaces are preserved. See [FDP packaging and validation](Core/README.md) for the layouts and [the contributor guide](../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for generation, verification and synchronization.

- [Domain modules](Modules%28Leaves_Petals%29/): module-specific SHACL materials.
