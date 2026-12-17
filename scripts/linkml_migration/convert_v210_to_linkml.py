"""Convert frozen Health-RI Core 2.1.0 evidence into the seven SSOT YAML files.

This is a one-time migration tool, not a Release/Phase 4 generator. It reads
archived workbooks, the Phase 1 audit and design contracts without editing them.
Use --output-dir for regeneration in a disposable directory.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from openpyxl import load_workbook
from rdflib import Literal
import yaml

from compose_profile import (PUBLISHED_PREFIXES, expand, read_yaml, require,
                             validate_document)

BASELINE = "a0643906a3f6f234d0fad6f39b44069b6edce91c"
EVIDENCE = Path("Documents/linkml-migration")
CORE = Path("Formalisation(shacl)/Core")
REFERENCE = "Health-RI_v2.1.0.xlsx"
FDP = "Health-RI_v2.1.0-for-FDP.xlsx"
INSTRUCTIONS = "Controlled_Vocabularies_Instructions.xlsx"
ALIAS = {"Catalogue": "Catalog", "adms_Identifier": "Identifier",
         "Dataset Series": "DatasetSeries", "Data Service": "DataService",
         "Table Group": "TableGroup"}
MODULES = {
    "catalogue-model": ("Resource", "Catalog", "Dataset", "DatasetSeries",
                        "Distribution", "DataService"),
    "supporting-entities": ("Agent", "Kind", "Identifier", "PeriodOfTime",
                            "ProvenanceStatement", "Attribution", "Relationship",
                            "QualityCertificate", "Activity", "Checksum"),
    "tabular-model": ("TableGroup", "Table", "Column"),
}
IMPORTS = {
    "common": ["linkml:types"],
    "supporting-entities": ["common"],
    "tabular-model": ["common"],
    "catalogue-model": ["supporting-entities", "tabular-model", "common"],
    "health-ri-core": ["catalogue-model", "supporting-entities", "tabular-model"],
}
CUSTOM_TYPES = {
    "rdf_literal": {"base": "str", "uri": "rdfs:Literal"},
    "nonnegative_integer": {"base": "int", "uri": "xsd:nonNegativeInteger"},
    "xml_duration": {"base": "str", "uri": "xsd:duration"},
    "hex_binary": {"base": "str", "uri": "xsd:hexBinary"},
}
LITERAL_RANGES = {v["uri"]: k for k, v in CUSTOM_TYPES.items()} | {
    "xsd:string": "string", "xsd:dateTime": "datetime"}
METADATA = {"E": "usage_note", "I": "modelling_history",
            "J": "constraint_source", "K": "ckan_field"}
INSTRUCTION_KEYS = ("class_label", "property_label", "property_curie", "vocabulary",
                    "description", "example", "rdf_example", "alternative_view")
TECHNICAL_FIELDS = ("dash:viewer", "dash:editor", "sh:node", "sh:nodeKind", "sh:datatype")
OPTIONAL_FIELDS = ("sh:uniqueLang", "sh:defaultValue", "sh:pattern")


def canonical(name):
    return ALIAS.get(name, name)


def json_read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def slot_name(curie):
    prefix, local = curie.split(":", 1)
    local = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", local)
    return re.sub(r"[^a-zA-Z0-9]+", "_", prefix + "_" + local).lower()


def cell_links(cell):
    if not cell.hyperlink:
        return {}
    return {key: getattr(cell.hyperlink, key) for key in ("target", "location", "display", "tooltip")
            if getattr(cell.hyperlink, key) is not None}


def header_columns(sheet):
    return {cell.value: cell.column for cell in sheet[1] if cell.value is not None}


def verify_workbook(path, inventory, artifact):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == artifact["sha256"],
            f"Workbook differs from frozen baseline: {path.name}")
    workbook = load_workbook(path, data_only=False)
    require(workbook.sheetnames == inventory["sheet_names"], f"{path.name}: sheet mismatch")
    # Verify the exact inventoried values/hyperlinks, including ignored material.
    for name in workbook.sheetnames:
        sheet = workbook[name]
        expected = inventory["sheets"][name]
        cells = {c.coordinate: (c.value, cell_links(c)) for row in sheet.iter_rows()
                 for c in row if c.value is not None or c.hyperlink}
        recorded = {c["cell"]: (c["value"], c.get("hyperlink", {}))
                    for c in expected["nonempty_cells"]}
        require(cells == recorded, f"{path.name}/{name}: cell inventory mismatch")
    return workbook


def semantic_cardinality(value, requirement):
    value = str(value)
    require(value in ("1", "1..1", "0..1", "1..n", "0..n"),
            f"Unsupported cardinality {value}")
    required = value.startswith("1")
    require(requirement == ("Mandatory" if required else "Recommended"),
            f"Inconsistent requirement {value}/{requirement}")
    return {"required": required, "recommended": not required,
            "multivalued": value.endswith("n"), "minimum_cardinality": int(required),
            "maximum_cardinality": None if value.endswith("n") else 1}


def range_name(value, targets):
    if value.endswith(" (IRI)"):
        expand(value.removesuffix(" (IRI)"))
        return "uri"
    require(value in LITERAL_RANGES or value in targets, f"Unmapped range {value}")
    return LITERAL_RANGES[value] if value in LITERAL_RANGES else targets[value]


def source_slot(sheet, row, targets):
    val = lambda col: sheet[f"{col}{row}"].value
    curie, requirement, conceptual = val("C"), val("F"), val("G")
    annotations = {"property_curie": curie, "source_sheet": sheet.title,
                   "source_row": str(row), "source_cardinality": str(val("H")),
                   "requirement_level": requirement, "conceptual_range": conceptual,
                   "conceptual_range_curie": conceptual.removesuffix(" (IRI)")}
    for col, key in METADATA.items():
        if val(col) is not None:
            annotations[key] = str(val(col))
    links = {}
    for cell in sheet[row]:
        header = sheet.cell(1, cell.column).value
        if cell.column == 4 or header is None or (
                cell.column > 11 and not header.startswith(("SHACL_", "FDP_resources"))):
            continue
        if cell.hyperlink:
            links[header] = {"text": cell.value, **cell_links(cell)}
    if links:
        annotations["source_links"] = json.dumps(links, sort_keys=True, ensure_ascii=False)
    card = semantic_cardinality(val("H"), requirement)
    result = {"title": val("A"), "description": val("B").strip(),
              "range": range_name(conceptual, targets),
              **{k: v for k, v in card.items()
                 if v is not None and (k != "minimum_cardinality" or v != 0)},
              "annotations": annotations}
    if result["range"] in targets.values():
        result["inlined"] = True
        if card["multivalued"]:
            result["inlined_as_list"] = True
    return result


def scalar(actual, field):
    values = actual[field]
    require(len(values) <= 1, f"Expected at most one {field} value: {values}")
    return values[0] if values else None


def build_packaging(root, registry, reference_pairs):
    old = read_yaml(root / CORE / "Properties.yaml")
    resource_fields = {}
    for name, old_resource in old["resources"].items():
        parent = canonical(old_resource["parentResource"])
        curie, = [p for c, p in reference_pairs
                  if c == parent and str(expand(p)) == old_resource["parentRelationIri"]]
        sheet, row = reference_pairs[parent, curie]
        require(sheet.cell(row, header_columns(sheet)["FDP_resources"]).value == name,
                f"FDP_resources mismatch: {name}")
        resource_fields[name] = {"parent_class": parent, "property_curie": curie,
                                 "schema_class": canonical(old_resource["schema"])}
    result = {
        "bundles": {canonical(name): {"publication_name": name, "pieces": pieces}
                    for name, pieces in old["schemas"].items()},
        "parent_child": {canonical(name): [canonical(c) for c in values]
                         for name, values in old["parentChild"].items()},
        "resources": resource_fields,
        "schemas_to_publish": [canonical(c) for c in old["schemasToPublish"]],
        "schema_version": old["schemaVersion"], "input_dir": old["inputDir"],
        "pieces_dir": old["piecesDir"], "fair_data_point_dir": old["fairDataPointDir"],
        "validation_dir": old["validationDir"],
    }
    require(set(result["bundles"]) == {c for c, r in registry.items()
                                      if r["independent_fdp_class"]}, "Bundle registry mismatch")
    return result


def instructions_from_workbook(workbook, spec):
    sheet = workbook["Sheet1"]
    result = {}
    for row in range(2, 39):
        record = {key: sheet.cell(row, col).value
                  for col, key in enumerate(INSTRUCTION_KEYS, 1)}
        links = {key: sheet.cell(row, col).hyperlink.target
                 for col, key in enumerate(INSTRUCTION_KEYS, 1)
                 if sheet.cell(row, col).hyperlink}
        record["row"] = row
        if links:
            record["hyperlinks"] = links
        result[row] = record
    # The specification embeds the canonical, comment-free row objects.
    recorded = {record["row"]: record for block in re.findall(
        r"```json\n(.*?)\n```", spec, re.S)
        if isinstance((record := json.loads(block)), dict) and "row" in record}
    require(result == recorded and len(result) == 37, "Instruction specimen mismatch")
    return result


def build_vocabularies(spec, audit, schema, instruction_rows, reference_pairs):
    entries = {}
    review = {(canonical(r["class"]), r["property"]): r
              for r in audit["vocabulary_reconciliation"]}
    for line in spec.split("## 2. All 49 reconciled pairs", 1)[1].split("## 3.", 1)[0].splitlines():
        if not line.startswith("| ") or line.startswith(("| Class ", "| ---")):
            continue
        c, p, mode, _, sources, rows, editor, note = [
            field.strip() for field in line.strip("|").split("|")]
        key = c, p
        reviewed = review[key]
        sheet, row = reference_pairs[key]
        instructions = [instruction_rows[n] for n in json.loads(rows)]
        require(all(canonical(i["class_label"]) == c and i["property_curie"] == p
                    for i in instructions), f"{key}: instruction pair mismatch")
        text = sheet[f"D{row}"].value
        require(text == reviewed["excel_vocabulary"] and reviewed["committed_editor"] == [editor],
                f"{key}: workbook/audit mismatch")
        sources = json.loads(sources)
        status = ("no_prescribed_vocabulary" if mode == "recommended_external"
                  and text == "NA" and not sources and not instructions else "listed")
        entry = {"mode": mode, "workbook_text": text, "sources": sources,
                 "instructions": instructions, "guidance_status": status}
        if note not in ("listed", "no_prescribed_vocabulary"):
            entry["reconciliation_note"] = note
        if mode == "enforced_sh_in":
            entry.update(values=reviewed["committed_sh_in"][0], editor_override=editor)
        elif mode == "enforced_uri_pattern":
            entry["pattern"] = reviewed["committed_pattern"][0]
        elif mode == "value_list_tsv":
            entry["tsv"] = schema["properties"]["entries"]["properties"][c][
                "properties"][p]["allOf"][1]["properties"]["tsv"]["const"]
        if key in (("Dataset", "dcat:theme"), ("DataService", "dcat:theme")):
            entry["default_value_from_profile"] = True
        entries.setdefault(c, {})[p] = entry
    require({(c, p) for c, fields in entries.items() for p in fields} == set(review),
            "Vocabulary audit coverage mismatch")
    require(sorted(i["row"] for fields in entries.values() for entry in fields.values()
                   for i in entry["instructions"]) == list(range(2, 39)),
            "Instruction row coverage mismatch")
    return {"schema_version": "1.0.0", "baseline_commit": BASELINE,
            "scope": "full", "entries": entries}


def convert(root: Path, output_dir: Path):
    evidence = root / EVIDENCE
    manifest = json_read(evidence / "phase-1-baseline-manifest.json")["metadata"]
    require(manifest["develop_commit"] == BASELINE, "Wrong baseline commit")
    artifacts = {a["path"]: a for a in manifest["artifacts"]}
    inventory = json_read(evidence / "phase-1-workbook-inventory.json")
    audit = json_read(evidence / "phase-1-shacl-discrepancy-audit.json")
    specs = {name: (evidence / f"phase-1-{name}-spec.md").read_text(encoding="utf-8")
             for name in ("excel-to-linkml-mapping", "fdp-profile", "vocabularies")}
    schema_dir = evidence / "schemas"
    vocab_schema = json_read(schema_dir / "vocabularies.schema.json")
    reference, fdp, instructions = (
        verify_workbook(root / "Documents" / name, inventory["workbooks"][name],
                        artifacts["Documents/" + name])
        for name in (REFERENCE, FDP, INSTRUCTIONS))
    # Compare actual workbook cell differences exactly to the frozen inventory.
    changes = {(sheet, cell.coordinate): (cell.value, fdp[sheet][cell.coordinate].value)
               for sheet in reference.sheetnames for row in reference[sheet].iter_rows()
               for cell in row if cell.value != fdp[sheet][cell.coordinate].value}
    expected = {(d["sheet"], d["cell"]): (d["reference"], d["fdp"])
                for d in inventory["reference_vs_fdp_differences"] if d["kind"] == "value"}
    require(changes == expected and len(changes) == 56, "Reference/FDP cell diff mismatch")
    prefixes = {a.value: b.value for a, b in reference["prefixes"].iter_rows(
        min_row=2, max_col=2) if a.value is not None}
    require(prefixes == PUBLISHED_PREFIXES, "Published prefix mismatch")
    prefix_links = {a.value: {"text": b.value, **cell_links(b)}
                    for a, b in reference["prefixes"].iter_rows(min_row=2, max_col=2)
                    if a.value is not None and b.hyperlink}
    prefixes["linkml"] = "https://w3id.org/linkml/"
    modules = {name: {"id": f"https://w3id.org/health-ri/linkml/{name}",
                      "name": name, "version": "2.1.0", "prefixes": prefixes.copy(),
                      "default_prefix": "hrishapes", "default_range": "string",
                      "imports": imports} for name, imports in IMPORTS.items()}
    class_audit = {canonical(r["class"]): r for r in audit["class_inventory"]}
    actual_pairs = {(canonical(r["class"]), r["property"]): r
                    for r in audit["pair_comparisons"]}
    registry, classes, reference_pairs, targets = {}, {}, {}, {}
    properties = {}
    for row in reference["classes"].iter_rows(min_row=2, max_col=10):
        sheet, description, source_uri, target_uri, independent = (c.value for c in row[:5])
        if sheet is None:
            continue
        c = canonical(sheet)
        a = class_audit[c]
        require(a["targetClass"] == [target_uri] and a["rdfs_label"] == [f'"{c}"@en'],
                f"{c}: class metadata mismatch")
        require(all(cell.value is None for cell in row[5:]), f"{c}: unexpected SeMPyRO data")
        cls = {"class_uri": target_uri, "title": c,
               "annotations": {"sheet_name": sheet, "source_class_uri": source_uri}}
        if description is not None:
            cls["description"] = description
        classes[c], targets[target_uri] = cls, c
        registry[c] = {"sheet_name": sheet, "piece_filename": a["piece_files"][0],
                       "node_shape_name": a["expected_node_shape"].rsplit("/", 1)[-1],
                       "independent_fdp_class": bool(independent)}
        if independent:
            registry[c]["fdp_bundle_filename"] = c + ".ttl"
        properties[c] = {}
        for cells in reference[sheet].iter_rows(min_row=2):
            prop = cells[2].value
            if prop is None:
                continue
            key = c, prop
            require(key not in reference_pairs, f"Duplicate pair {key}")
            reference_pairs[key] = reference[sheet], cells[2].row
        require(sum(k[0] == c for k in reference_pairs) == a["excel_pairs"], f"{c}: pair count")
    require(set(classes) == set(class_audit) == {c for group in MODULES.values() for c in group}
            and set(reference_pairs) == set(actual_pairs), "Audit class/pair coverage mismatch")
    counts = Counter(p for _, p in reference_pairs)
    names = {p: slot_name(p) for p in counts}
    require(len(names) == len(set(names.values())) == 103, "Slot naming collision")
    # Compare each deterministic name and sharing decision with the locked table.
    slot_table = specs["excel-to-linkml-mapping"].split("### Exact 103 predicate-to-slot inventory", 1)[1].split("## 4.", 1)[0]
    locked = {p: (name, int(n), placement) for line in slot_table.splitlines()
              if line.startswith("| ") and not line.startswith(("| Property ", "| ---"))
              for p, name, n, placement in [[s.strip() for s in line.strip("|").split("|")]]}
    require(locked == {p: (names[p], n, "common + slot_usage" if n >= 2 else "class-local attribute")
                       for p, n in counts.items()}, "Locked slot table mismatch")
    common = modules["common"]
    common.update(annotations={"prefix_links": json.dumps(prefix_links, sort_keys=True, ensure_ascii=False)},
                  types=CUSTOM_TYPES,
                  slots={names[p]: {"slot_uri": str(expand(p)), "annotations": {"property_curie": p}}
                         for p in sorted(counts) if counts[p] >= 2})
    vocab = build_vocabularies(specs["vocabularies"], audit, vocab_schema,
                              instructions_from_workbook(instructions, specs["vocabularies"]),
                              reference_pairs)
    for (c, p), (sheet, row) in reference_pairs.items():
        a = actual_pairs[c, p]
        require(a["excel_row"] == row, f"{c}/{p}: source row mismatch")
        slot = source_slot(sheet, row, targets)
        name = names[p]
        if counts[p] >= 2:
            classes[c].setdefault("slots", []).append(name)
            classes[c].setdefault("slot_usage", {})[name] = slot
        else:
            slot["slot_uri"] = str(expand(p))
            classes[c].setdefault("attributes", {})[name] = slot
        fdp_sheet = fdp[sheet.title]
        require(fdp_sheet[f"C{row}"].value == p, f"{c}/{p}: FDP identity mismatch")
        actual = a["actual"]
        require(actual["sh:name"] == [Literal(slot["title"], lang="en").n3()] and
                actual["sh:description"] == [Literal(slot["description"], lang="en").n3()],
                f"{c}/{p}: label/normalized definition differs from frozen shape")
        rule = {field: scalar(actual, field) for field in TECHNICAL_FIELDS}
        for field in OPTIONAL_FIELDS:
            v = scalar(actual, field)
            if field == "sh:pattern" and vocab["entries"].get(c, {}).get(p, {}).get("mode") == "enforced_uri_pattern":
                continue
            if v is not None:
                rule[field] = v
        before = semantic_cardinality(sheet[f"H{row}"].value, sheet[f"F{row}"].value)
        after = semantic_cardinality(fdp_sheet[f"H{row}"].value, fdp_sheet[f"F{row}"].value)
        require(scalar(actual, "sh:minCount") == (after["minimum_cardinality"] or None)
                and scalar(actual, "sh:maxCount") == after["maximum_cardinality"],
                f"{c}/{p}: FDP cardinality differs from committed shape")
        if before != after:
            rule["cardinality_override"] = after
        if sheet[f"G{row}"].value != fdp_sheet[f"G{row}"].value:
            require(slot["range"] in classes and range_name(fdp_sheet[f"G{row}"].value, targets) == "uri",
                    f"{c}/{p}: unsupported range adaptation")
            rule["range_override"] = "uri"
        properties[c][p] = rule
    for module, members in MODULES.items():
        modules[module]["classes"] = {c: classes[c] for c in members}
    profile = {"schema_version": "1.0.0", "profile_name": "fdp",
               "target_namespace": prefixes["hrishapes"], "shape_suffix": "Shape",
               "base_reference_schema": "schema/health-ri-core.yaml", "scope": "full",
               "classes": registry, "properties": properties,
               "packaging": build_packaging(root, registry, reference_pairs)}
    validate_document(profile, schema_dir / "fdp-profile.schema.json")
    validate_document(vocab, schema_dir / "vocabularies.schema.json")
    lint_policy = specs["excel-to-linkml-mapping"].split("## 7. Exact future", 1)[1].split("```yaml\n", 1)[1].split("```", 1)[0]
    require(yaml.safe_load(lint_policy) == read_yaml(root / ".linkmllint.yaml"),
            "Lint policy disagrees with the frozen Phase 1 specification")
    outputs = {Path("schema") / (name + ".yaml"): obj for name, obj in modules.items()}
    outputs.update({Path("profiles/fdp.yaml"): profile, Path("vocabularies/vocabularies.yaml"): vocab})
    for relative, obj in outputs.items():
        dest = output_dir / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=110),
                        encoding="utf-8")
    (output_dir / ".linkmllint.yaml").write_bytes((root / ".linkmllint.yaml").read_bytes())
    entries = [entry for fields in vocab["entries"].values() for entry in fields.values()]
    print(f"Converted {len(classes)} classes / {len(reference_pairs)} pairs / {len(counts)} distinct predicates; "
          f"{sum(n >= 2 for n in counts.values())} shared / {sum(n == 1 for n in counts.values())} local; "
          f"{len(entries)} vocabulary entries / {sum(len(e['instructions']) for e in entries)} instruction rows; "
          f"{len(changes)} workbook cell differences")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    args = parser.parse_args()
    try:
        convert(args.root, args.output_dir)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Conversion failed: {exc}\n")


if __name__ == "__main__":
    main()
