# SHACL test data

- [knownGood.ttl](knownGood.ttl) contains conforming metadata for the core SHACL shapes. `http://www.example.com/test_dataset2` is the minimal Dataset used for isolated cases. `http://www.example.com/test_catalog` is the FDP Catalog control with no Dataset links.
- [knownBad.ttl](knownBad.ttl) contains intentional violations. Its comments identify the conditions exercised, including the three Checksum records with an incorrect value datatype. The combined-shape test checks the expected direct and nested results.

Keep the two graphs separate. Some resources are shared within a graph, and identifiers can recur across graphs. Derive single-case inputs from fresh graphs in pytest. See the [testing guide](../TestingDocumentation.md) for details.
