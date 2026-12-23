# Controlled vocabulary policy

[vocabularies.yaml](vocabularies.yaml) is the authoritative vocabulary registry. Entries are scoped by class and property, so the same property can have different vocabulary rules in different classes.

The four policy modes are:

| Mode | Purpose |
|---|---|
| `enforced_sh_in` | Explicit ordered list of permitted IRIs |
| `enforced_uri_pattern` | URI-pattern validation |
| `value_list_tsv` | Reference to a versioned TSV list, with integrity metadata |
| `recommended_external` | Recommended external vocabulary without list enforcement |

Both SHACL generators use the existing registry enforcement modes. Reference SHACL applies `enforced_sh_in` and `enforced_uri_pattern` without FDP editor settings or defaults; `value_list_tsv` and `recommended_external` entries are not converted into closed-list validation. The file also preserves vocabulary guidance and source links used by the Reference documentation. The two versioned TSV inputs are under [Core/ValueLists](../Formalisation%28shacl%29/Core/ValueLists/).

Use the [vocabulary contract](../Documents/linkml-migration/schemas/vocabularies.schema.json) and the [contributor workflow](../Documents/linkml-migration/CONTRIBUTING-LINKML.md) when changing a policy. Keep TSV checksums and row metadata consistent when changing a value list. The historical controlled-vocabulary instructions workbook is preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8/Documents), not used as a pipeline input.
