# FDP profile

[fdp.yaml](fdp.yaml) is the authoritative configuration for deriving the FAIR Data Point (FDP) implementation from the [Reference model](../schema/). It defines:

- Class registry, shape names and file names.
- FDP-specific cardinality and range overrides.
- Technical SHACL constraints and DASH viewer/editor settings.
- Bundle membership, publication names and resource relationships.

The profile preserves the v2.1.0 FDP-specific differences, including the relaxed catalogue dataset requirement and the mandatory distribution title. These adaptations must not alter Reference semantics or documentation. The [Reference SHACL distribution](../Formalisation%28shacl%29/Reference/) is generated independently of this profile; only FDP SHACL uses these FDP-specific constraints and packaging settings.

The [FDP profile contract](../Documents/linkml-migration/schemas/fdp-profile.schema.json) validates its structure; the composer also checks cross-file consistency. Change this file when FDP requirements or packaging change, and regenerate using the [contributor workflow](../Documents/linkml-migration/CONTRIBUTING-LINKML.md).
