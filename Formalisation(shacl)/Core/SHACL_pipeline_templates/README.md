# SHACL templates

Excel templates for SHACL node and property shapes, organized by schema class. The corresponding core entity shape files are in [PiecesShape](../PiecesShape/).

The 19 v2.1.0 templates are intermediate SHACL definition workbooks associated with the individual class shapes. See [Documents](../../../Documents/README.md) for the model and FDP workbook roles, and the [core overview](../README.md) for the resulting shape outputs.

## Historical status

These templates are retained as evidence of the pre-LinkML v2.1.0 workflow and for legacy compatibility. They are not inputs to the current LinkML SSOT pipeline. Do not edit or regenerate them to change the Core model; follow the [LinkML contributor workflow](../../../Documents/linkml-migration/CONTRIBUTING-LINKML.md) instead.

In the historical workflow, the `prov:wasGeneratedBy` row in `SHACL-dataset.xlsx` needed both `sh:nodeKind sh:BlankNodeOrIRI` and `sh:node`. The former workbook-to-template converter emitted only `sh:node` for nested shapes. The current [FDP profile](../../../profiles/fdp.yaml) explicitly preserves this exception.
