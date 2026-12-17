# Active configuration contracts

These JSON Schema Draft 2020-12 contracts are runtime inputs to the LinkML pipeline, despite their location under the migration documentation.

| File | Validates |
|---|---|
| [fdp-profile.schema.json](fdp-profile.schema.json) | [profiles/fdp.yaml](../../../profiles/fdp.yaml) |
| [vocabularies.schema.json](vocabularies.schema.json) | [vocabularies/vocabularies.yaml](../../../vocabularies/vocabularies.yaml) |

The composer validates configuration against these contracts and separately enforces cross-file semantic checks. The permanent SSOT tests exercise the contracts and fail-fast behavior. Do not remove or move them as historical migration debris. If the supported configuration format changes, review the contracts, composer, tests and dependent packaged copies together.
