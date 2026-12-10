# Modelling rationale

These PDFs explain the modelling decisions behind specific releases of the Health-RI Metadata Schema.

| PDF | Contents |
| --- | --- |
| [v2.0.0-rationale.pdf](v2.0.0-rationale.pdf) | Historical decision log for the initial v2 release. [Archived Markdown source](https://github.com/Health-RI/health-ri-metadata/blob/fe81f2afc2f0e2bca3f67346f9f7540200a80de1/Documents/V2_decisionLog.md) |
| [v2.1.0-rationale.pdf](v2.1.0-rationale.pdf) | Published modelling rationale and design considerations for v2.1.0. [Zenodo DOI for citation](https://doi.org/10.5281/zenodo.24396797) |

## Add a rationale PDF

1. Save the document as a PDF named `vX.Y.Z-rationale.pdf`, using the full schema release version. For example, use `v2.1.0-rationale.pdf` for release v2.1.0.
2. Add the file to `Documents/modelling-rationale/`. When it is published on the upstream `develop` branch, the existing w3id rule will redirect `https://w3id.org/health-ri/metadata/vX.Y.Z-rationale` to it.
3. After merging, open the versioned w3id URL and confirm it returns the correct PDF.

The redirect builds the target path from the version in the URL. The folder name, filename and `.pdf` extension must match exactly, including case. The same rule covers each new version. [w3id redirect rule](https://github.com/perma-id/w3id.org/pull/7450/files)
