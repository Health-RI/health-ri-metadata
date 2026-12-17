"""Audit the full Core 2.1.0 SSOT directly against frozen source artifacts.

The composer is exercised as a black box. Expectations are independently
extracted from the three archived Excel workbooks, the 19 committed Turtle
pieces, Properties.yaml and the two committed TSVs; no converter or Phase 1
inventory/audit JSON is used as an oracle.
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import fields
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
import zipfile

from linkml_runtime.utils.schemaview import SchemaView
from openpyxl import load_workbook
from rdflib import Graph, Literal, URIRef
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, SH, XSD
import yaml

CORE = Path("Formalisation(shacl)/Core")
PROFILE = Path("profiles/fdp.yaml")
VOCAB = Path("vocabularies/vocabularies.yaml")
DOCS = Path("Documents")
REFERENCE = DOCS / "Health-RI_v2.1.0.xlsx"
FDP = DOCS / "Health-RI_v2.1.0-for-FDP.xlsx"
INSTRUCTIONS = DOCS / "Controlled_Vocabularies_Instructions.xlsx"
IMPORTS = {
    "health-ri-core": ["catalogue-model", "supporting-entities", "tabular-model"],
    "catalogue-model": ["supporting-entities", "tabular-model", "common"],
    "supporting-entities": ["common"], "tabular-model": ["common"],
    "common": ["linkml:types"],
}
MODULE_CLASSES = {
    "health-ri-core": set(), "common": set(),
    "catalogue-model": {"Resource", "Catalog", "Dataset", "DatasetSeries", "Distribution", "DataService"},
    "supporting-entities": {"Agent", "Kind", "Identifier", "PeriodOfTime", "ProvenanceStatement",
                            "Attribution", "Relationship", "QualityCertificate", "Activity", "Checksum"},
    "tabular-model": {"TableGroup", "Table", "Column"},
}
TYPE_MAP = {
    "rdfs:Literal": ("rdf_literal", "str"),
    "xsd:nonNegativeInteger": ("nonnegative_integer", "int"),
    "xsd:duration": ("xml_duration", "str"),
    "xsd:hexBinary": ("hex_binary", "str"),
}
METADATA = {"E": "usage_note", "I": "modelling_history", "J": "constraint_source", "K": "ckan_field"}
INSTRUCTION_FIELDS = ("class_label", "property_label", "property_curie", "vocabulary",
                      "description", "example", "rdf_example", "alternative_view")
# These eight explicitly reviewed open-guidance pairs have NA in column D.
# They are policy selections, not inferred closed vocabularies from NA cells.
OPEN_GUIDANCE = {
    ("Dataset", "healthdcatap:hasCodeValues"), ("Dataset", "healthdcatap:hasCodingSystem"),
    ("Dataset", "dct:conformsTo"), ("Dataset", "healthdcatap:healthTheme"),
    ("Dataset", "prov:qualifiedAttribution"), ("Dataset", "dcat:qualifiedRelation"),
    ("Catalog", "dcat:themeTaxonomy"), ("Column", "csvw:propertyUrl"),
}
VOCAB_PATTERNS = {("Dataset", "hri:anatomicalLocationCovered"),
                  ("Dataset", "hri:healthConditionOfInterest")}
TSVS = {("Dataset", "edam:has_topic"): ("edam-has-topic.tsv", 9),
        ("Dataset", "schema:measurementTechnique"): ("schema-measurement-technique.tsv", 27)}
ENUMS = {("Dataset", "dct:accessRights"): 3, ("Distribution", "adms:status"): 9}
R03 = ("Dataset", "prov:wasGeneratedBy")
REQUIRED_TECH = ("dash:viewer", "dash:editor", "sh:node", "sh:nodeKind", "sh:datatype")
OPTIONAL_TECH = ("sh:uniqueLang", "sh:defaultValue", "sh:pattern")
CARD_FIELDS = ("required", "recommended", "multivalued", "minimum_cardinality", "maximum_cardinality")
CATEGORIES = ("prefixes_architecture", "class_registry", "reference_pairs",
              "fdp_realization", "vocabularies", "packaging", "intentional_omissions")


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def flatten(mapping):
    return {(c, p): record for c, props in mapping.items() for p, record in props.items()}


def label_class(name):
    return {"Catalogue": "Catalog", "adms_Identifier": "Identifier",
            "Dataset Series": "DatasetSeries", "Data Service": "DataService",
            "Table Group": "TableGroup"}.get(name, name)


def link_record(cell):
    """Preserve the visible value and each non-empty OOXML hyperlink component."""
    return {"text": cell.value, **{k: getattr(cell.hyperlink, k)
            for k in ("target", "location", "display", "tooltip")
            if getattr(cell.hyperlink, k) is not None}}


def annotations(element):
    return {str(k): str(v.value) for k, v in (element.annotations.items() if isinstance(element.annotations, dict) else element.annotations._items())}


def effective_slots(view):
    pairs = {}
    for c in view.all_classes():
        for slot in view.class_induced_slots(c):
            key = c, annotations(slot)["property_curie"]
            if key in pairs:
                raise ValueError(f"Duplicate induced pair {key}")
            pairs[key] = slot
    return pairs


def bounds_from_excel(sheet, row):
    requirement = sheet.cell(row, 6).value
    card = str(sheet.cell(row, 8).value)
    if card not in ("1", "1..1", "0..1", "1..n", "0..n"):
        raise ValueError(f"{sheet.title}:{row}: invalid cardinality {card}")
    required = card.startswith("1")
    if requirement != ("Mandatory" if required else "Recommended"):
        raise ValueError(f"{sheet.title}:{row}: requirement/cardinality disagreement")
    return (required, not required, card.endswith("n"), 1 if required else None,
            None if card.endswith("n") else 1)


def bounds(slot):
    return tuple(getattr(slot, k) for k in CARD_FIELDS)


def scalar_strings(value):
    """Traverse YAML keys and strings, including nested JSON annotation text."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield str(k)
            yield from scalar_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from scalar_strings(v)
    elif isinstance(value, str):
        yield value


def normalized(text):
    return " ".join(str(text).split())


class Audit:
    def __init__(self, root, output):
        self.root, self.output = root, output
        self.results = {name: {"counts": {}, "discrepancies": []} for name in CATEGORIES}
        self.category = CATEGORIES[0]

    def check(self, condition, message):
        if not condition:
            self.results[self.category]["discrepancies"].append(message)

    def equal(self, actual, expected, label):
        if actual != expected:
            self.check(False, f"{label}: expected {expected!r}; got {actual!r}")

    def counts(self, **values):
        self.results[self.category]["counts"].update(values)

    def expand(self, curie):
        prefix, separator, local = str(curie).partition(":")
        if not separator or prefix not in self.prefixes or not local:
            raise ValueError(f"Unresolved source CURIE {curie!r}")
        return URIRef(self.prefixes[prefix] + local)

    def load(self):
        self.reference = load_workbook(self.root / REFERENCE)
        self.fdp = load_workbook(self.root / FDP)
        self.instructions = load_workbook(self.root / INSTRUCTIONS)
        self.profile = load_yaml(self.root / PROFILE)
        self.vocab = load_yaml(self.root / VOCAB)
        self.rules = flatten(self.profile["properties"])
        self.entries = flatten(self.vocab["entries"])
        self.modules = {p.stem: load_yaml(p) for p in (self.root / "schema").glob("*.yaml")}
        self.prefixes = {r[0].value: r[1].value for r in self.reference["prefixes"].iter_rows(
            min_row=2, max_col=2) if r[0].value is not None}
        self.classes = {}
        self.source_pairs = {}
        self.graphs = {}
        for row in self.reference["classes"].iter_rows(min_row=2, max_col=5, values_only=True):
            sheet, description, source_uri, target_uri, independent = row
            if sheet is None:
                continue
            c = label_class(sheet)
            self.classes[c] = (sheet, description, source_uri, target_uri, bool(independent))
            for cells in self.reference[sheet].iter_rows(min_row=2, max_col=3):
                if cells[2].value is not None:
                    key = c, cells[2].value
                    if key in self.source_pairs:
                        raise ValueError(f"Duplicate raw property pair {key}")
                    self.source_pairs[key] = sheet, cells[2].row
        for path in sorted((self.root / CORE / "PiecesShape").glob("*.ttl")):
            g = Graph().parse(path, format="turtle")
            (node,) = set(g.subjects(RDF.type, SH.NodeShape))
            if node in self.graphs:
                raise ValueError(f"Duplicate frozen NodeShape {node}")
            self.graphs[node] = path.name, g
        # Compose through the committed implementation, but independently inspect
        # its outputs rather than using any composer validation as our oracle.
        cmd = [sys.executable, str(self.root / "scripts/linkml_migration/compose_profile.py"),
               "--root", str(self.root), "--schema-dir",
               str(self.root / DOCS / "linkml-migration/schemas"),
               "--output-dir", str(self.output)]
        run = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True, check=False)
        if run.returncode:
            raise ValueError(f"Composition failed (exit {run.returncode}): {run.stdout}{run.stderr}")
        self.ref_view = SchemaView(str(self.output / "consolidated-reference.yaml"))
        self.derived_yaml = load_yaml(self.output / "derived-fdp.yaml")
        self.fdp_view = SchemaView(str(self.output / "derived-fdp.yaml"))
        self.ref_slots = effective_slots(self.ref_view)
        self.fdp_slots = effective_slots(self.fdp_view)

    def architecture(self):
        self.equal(set(self.modules), set(IMPORTS), "module set")
        self.equal(len(self.prefixes), 25, "published prefix count")
        expected_prefixes = self.prefixes | {"linkml": "https://w3id.org/linkml/"}
        for name, imports in IMPORTS.items():
            m = self.modules[name]
            expected = {"id": f"https://w3id.org/health-ri/linkml/{name}", "name": name,
                        "version": "2.1.0", "default_prefix": "hrishapes",
                        "default_range": "string", "prefixes": expected_prefixes, "imports": imports}
            self.equal({k: m.get(k) for k in expected}, expected, f"{name}: module header/imports")
            self.equal(set(m.get("classes", {})), MODULE_CLASSES[name], f"{name}: class membership")
        for view in (self.ref_view, self.fdp_view):
            self.equal({k: str(view.namespaces().get(k)) for k in expected_prefixes},
                       expected_prefixes, "composed effective prefixes")
        common = self.modules["common"]
        expected_types = {name: {"base": base, "uri": curie} for curie, (name, base) in TYPE_MAP.items()}
        self.equal(common.get("types"), expected_types, "custom types")
        prefix_links = {r[0].value: link_record(r[1]) for r in self.reference["prefixes"].iter_rows(
            min_row=2, max_col=2) if r[0].value is not None and r[1].hyperlink}
        self.equal(json.loads(common["annotations"]["prefix_links"]), prefix_links, "prefix hyperlinks")
        counts = Counter(p for _, p in self.source_pairs)
        shared = {p for p, count in counts.items() if count > 1}
        declared = common.get("slots", {})
        neutral = {}
        for name, slot in declared.items():
            p = slot["annotations"]["property_curie"]
            self.equal(slot, {"slot_uri": str(self.expand(p)), "annotations": {"property_curie": p}},
                       f"common/{name}: neutral definition")
            self.check(p not in neutral, f"Duplicate global property {p}")
            neutral[p] = name
        self.equal(set(neutral), shared, "exact shared predicates")
        self.equal(len(shared), 29, "shared count")
        self.equal(len(counts), 103, "distinct predicates")
        for name, m in self.modules.items():
            if name != "common":
                self.equal(m.get("slots", {}), {}, f"{name}: no extra global slots")
            for c, definition in m.get("classes", {}).items():
                expected_shared = {neutral[p] for cls, p in self.source_pairs if cls == c and p in shared}
                self.equal(set(definition.get("slots", [])), expected_shared, f"{c}: shared references")
                self.equal(set(definition.get("slot_usage", {})), expected_shared, f"{c}: usage overrides")
                expected_local = {p for cls, p in self.source_pairs if cls == c and p not in shared}
                self.equal({v["annotations"]["property_curie"] for v in definition.get("attributes", {}).values()},
                           expected_local, f"{c}: local attributes")
        spec = (self.root / DOCS / "linkml-migration/phase-1-excel-to-linkml-mapping-spec.md").read_text(
            encoding="utf-8")
        lint_policy = spec.split("## 7. Exact future", 1)[1].split("```yaml\n", 1)[1].split("```", 1)[0]
        self.equal(load_yaml(self.root / ".linkmllint.yaml"), yaml.safe_load(lint_policy),
                   "qualified lint policy from the frozen Phase 1 specification")
        self.counts(modules=len(self.modules), published_prefixes=len(self.prefixes),
                    prefix_links=len(prefix_links), neutral_slots=len(declared),
                    distinct_predicates=len(counts), local_predicates=len(counts)-len(shared),
                    custom_types=len(common["types"]), shared_uses=sum(counts[p] for p in shared))

    def registry(self):
        expected_classes = set(self.classes)
        self.equal(len(expected_classes), 19, "source classes")
        self.equal(len(self.graphs), 19, "pieces")
        self.equal(set(self.profile["classes"]), expected_classes, "registry class keys")
        self.equal(set(self.profile["properties"]), expected_classes, "profile class keys")
        independent_count = 0
        nodes = set()
        for c, (sheet, description, source_uri, target_uri, independent) in self.classes.items():
            node = self.expand(source_uri + "Shape")
            nodes.add(node)
            filename, graph = self.graphs[node]
            self.equal(filename, f"hrishapes-{sheet.lower()}.ttl", f"{c}: piece name")
            expected = {"sheet_name": sheet, "piece_filename": filename,
                        "node_shape_name": c + "Shape", "independent_fdp_class": independent}
            if independent:
                independent_count += 1
                expected["fdp_bundle_filename"] = c + ".ttl"
            self.equal(self.profile["classes"][c], expected, f"{c}: registry")
            self.equal(set(graph.objects(node, SH.targetClass)), {self.expand(target_uri)}, f"{c}: target class")
            self.equal(set(graph.objects(node, RDFS.label)), {Literal(c, lang="en")}, f"{c}: shape label")
            for view in (self.ref_view, self.fdp_view):
                self.equal(set(view.all_classes()), expected_classes, "composed class set")
                cls = view.get_class(c)
                self.equal((cls.class_uri, cls.title, cls.description), (target_uri, c, description),
                           f"{c}: class semantics")
                self.equal(annotations(cls), {"sheet_name": sheet, "source_class_uri": source_uri},
                           f"{c}: source annotations")
        self.equal(nodes, set(self.graphs), "exact frozen NodeShape set")
        self.equal(independent_count, 7, "independent classes")
        for view in (self.ref_view, self.fdp_view):
            resource = view.get_class("Resource")
            self.check(not resource.slots and not resource.attributes and not resource.slot_usage and
                       not view.class_induced_slots("Resource"), "Resource is not empty")
        self.equal(self.profile["properties"]["Resource"], {}, "Resource profile")
        self.counts(classes=len(expected_classes), frozen_pieces=len(self.graphs),
                    independent_classes=independent_count, resource_properties=0)

    def range_for(self, conceptual):
        target_map = {r[3]: c for c, r in self.classes.items()}
        if conceptual.endswith(" (IRI)"):
            return "uri"
        if conceptual in target_map:
            return target_map[conceptual]
        if conceptual in TYPE_MAP:
            return TYPE_MAP[conceptual][0]
        return {"xsd:string": "string", "xsd:dateTime": "datetime"}[conceptual]

    def source_annotations(self, sheet, row):
        val = lambda col: sheet[f"{col}{row}"].value
        expected = {"property_curie": val("C"), "source_sheet": sheet.title, "source_row": str(row),
                    "source_cardinality": str(val("H")), "requirement_level": val("F"),
                    "conceptual_range": val("G"), "conceptual_range_curie": val("G").removesuffix(" (IRI)")}
        for col, name in METADATA.items():
            if val(col) is not None:
                expected[name] = str(val(col))
        links = {}
        for cell in sheet[row]:
            header = sheet.cell(1, cell.column).value
            if cell.hyperlink and cell.column != 4 and header and (
                    cell.column <= 11 or header.startswith(("SHACL_", "FDP_resources"))):
                links[header] = link_record(cell)
        return expected, links

    def reference_pairs(self):
        self.equal(set(self.ref_slots), set(self.source_pairs), "Reference pair coverage")
        self.equal(len(self.source_pairs), 165, "source pair count")
        metadata_counts, trimmed = Counter(), set()
        for key, (name, row) in self.source_pairs.items():
            c, p = key
            sheet = self.reference[name]
            slot = self.ref_slots[key]
            node = self.expand(self.classes[c][2] + "Shape")
            _, graph = self.graphs[node]
            shape = URIRef(str(node) + "#" + p)
            title, raw_description, conceptual = (sheet[f"{col}{row}"].value for col in ("A", "B", "G"))
            description = raw_description.strip()
            if description != raw_description:
                trimmed.add(key)
            self.equal((slot.title, slot.description), (title, description), f"{key}: title/description")
            self.equal(set(graph.objects(shape, SH.name)), {Literal(title, lang="en")}, f"{key}: sh:name")
            self.equal(set(graph.objects(shape, SH.description)), {Literal(description, lang="en")},
                       f"{key}: sh:description")
            self.equal(str(slot.slot_uri), str(self.expand(p)), f"{key}: slot URI")
            self.equal(set(graph.objects(shape, SH.path)), {self.expand(p)}, f"{key}: sh:path")
            self.equal(bounds(slot), bounds_from_excel(sheet, row), f"{key}: Reference bounds")
            expected_range = self.range_for(conceptual)
            self.equal(slot.range, expected_range, f"{key}: Reference range")
            self.equal(bool(slot.inlined), expected_range in self.classes, f"{key}: inlined")
            self.equal(bool(slot.inlined_as_list), expected_range in self.classes and bool(slot.multivalued),
                       f"{key}: inlined_as_list")
            expected, links = self.source_annotations(sheet, row)
            actual = annotations(slot)
            actual_links = json.loads(actual.pop("source_links")) if "source_links" in actual else {}
            self.equal(actual, expected, f"{key}: source annotations")
            self.equal(actual_links, links, f"{key}: source hyperlinks")
            metadata_counts.update(actual.keys())
            if actual_links:
                metadata_counts["source_links"] += 1
        self.equal(trimmed, {("Dataset", "hri:healthConditionOfInterest"), ("Identifier", "skos:notation")},
                   "R09 whitespace-only pairs")
        expected = {"usage_note": 149, "modelling_history": 162, "constraint_source": 157,
                    "ckan_field": 96, "source_links": 11}
        for field, count in expected.items():
            self.equal(metadata_counts[field], count, f"metadata count {field}")
        self.counts(pairs=len(self.ref_slots), whitespace_normalizations=len(trimmed), **dict(metadata_counts))

    def fdp_realization(self):
        changes, changed_pairs = Counter(), set()
        self.equal(self.reference.sheetnames, self.fdp.sheetnames, "workbook sheet order")
        for sheet in self.reference:
            other = self.fdp[sheet.title]
            for row in range(1, max(sheet.max_row, other.max_row) + 1):
                for col in range(1, max(sheet.max_column, other.max_column) + 1):
                    left, right = sheet.cell(row, col), other.cell(row, col)
                    if left.value != right.value or (
                            link_record(left) if left.hyperlink else None) != (
                            link_record(right) if right.hyperlink else None):
                        changes[sheet.cell(1, col).value] += 1
                        changed_pairs.add((label_class(sheet.title), sheet.cell(row, 3).value))
        self.equal(dict(changes), {"Range": 13, "SHACL_sh:node": 13, "SHACL_dash:viewer": 13,
                                  "SHACL_dash:editor": 13, "Requirement level": 2, "Cardinality": 2},
                   "complete Reference/FDP workbook diff")
        self.equal(len(changed_pairs), 14, "changed workbook pairs")
        self.equal(set(self.fdp_slots), set(self.source_pairs), "derived pair coverage")
        self.equal(set(self.rules), set(self.source_pairs), "profile pair coverage")
        card_changes, range_changes, nodekinds, counts = set(), set(), Counter(), Counter()
        for key, (sheet_name, row) in self.source_pairs.items():
            c, p = key
            before, after = self.ref_slots[key], self.fdp_slots[key]
            rule, entry = self.rules[key], self.entries.get(key, {})
            fdp_sheet = self.fdp[sheet_name]
            fdp_bounds = bounds_from_excel(fdp_sheet, row)
            fdp_range = self.range_for(fdp_sheet[f"G{row}"].value)
            self.equal(bounds(after), fdp_bounds, f"{key}: FDP bounds")
            self.equal(after.range, fdp_range, f"{key}: FDP range")
            self.equal(bool(after.inlined), fdp_range in self.classes, f"{key}: FDP inlined")
            self.equal(bool(after.inlined_as_list), fdp_range in self.classes and bool(after.multivalued),
                       f"{key}: FDP inlined_as_list")
            expected_changed = {"domain_of"}  # intentionally class-specific materialization
            self.equal(self.derived_yaml["classes"][c]["attributes"][after.name].get("domain_of"), [c],
                       f"{key}: materialized owner")
            if bounds(before) != fdp_bounds:
                card_changes.add(key)
                expected_changed.update(CARD_FIELDS)
                card_record = dict(zip(CARD_FIELDS, fdp_bounds))
                card_record["minimum_cardinality"] = card_record["minimum_cardinality"] or 0
                self.equal(rule.get("cardinality_override"), card_record, f"{key}: atomic override")
            else:
                self.check("cardinality_override" not in rule, f"{key}: unintended cardinality override")
            if before.range != fdp_range:
                range_changes.add(key)
                expected_changed.update(("range", "inlined", "inlined_as_list"))
                self.equal(rule.get("range_override"), "uri", f"{key}: range override")
            else:
                self.check("range_override" not in rule, f"{key}: unintended range override")
            actual_changed = {f.name for f in fields(before) if getattr(before, f.name) != getattr(after, f.name)}
            self.check(actual_changed <= expected_changed, f"{key}: unintended induced-slot change {actual_changed-expected_changed}")
            node = self.expand(self.classes[c][2] + "Shape")
            _, graph = self.graphs[node]
            shape = URIRef(str(node) + "#" + p)
            self.check((node, SH.property, shape) in graph, f"{key}: missing frozen property shape")
            self.equal(set(graph.objects(shape, SH.minCount)), {Literal(1)} if fdp_bounds[3] else set(),
                       f"{key}: frozen minCount")
            self.equal(set(graph.objects(shape, SH.maxCount)), {Literal(1)} if fdp_bounds[4] else set(),
                       f"{key}: frozen maxCount")
            for field in REQUIRED_TECH:
                self.check(field in rule, f"{key}: missing required technical field {field}")
            for field in REQUIRED_TECH + OPTIONAL_TECH:
                value = rule.get(field)
                if field == "sh:pattern" and key in VOCAB_PATTERNS:
                    self.check(field not in rule, f"{key}: duplicate vocabulary pattern ownership")
                    value = entry["pattern"]
                    counts["vocabulary_patterns"] += 1
                elif field == "sh:pattern" and value is not None:
                    counts["profile_patterns"] += 1
                expected = set()
                if value is not None:
                    if field == "sh:uniqueLang":
                        self.check(value is True, f"{key}: uniqueLang is not true")
                        expected = {Literal(True, datatype=XSD.boolean)}
                    elif field == "sh:pattern":
                        expected = {Literal(value)}
                    elif field == "sh:defaultValue":
                        self.check(bool(re.match(r"^https?://", value)), f"{key}: default is not absolute IRI")
                        expected = {URIRef(value)}
                    else:
                        expected = {self.expand(value)}
                    counts[field] += 1
                self.equal(set(graph.objects(shape, self.expand(field))), expected, f"{key}: {field}")
            nodekinds[rule["sh:nodeKind"]] += 1
            if rule["sh:node"]:
                self.equal(rule["sh:nodeKind"], "sh:BlankNodeOrIRI" if key == R03 else None,
                           f"{key}: nested nodeKind")
            headers = {cell.value: cell.column for cell in fdp_sheet[1] if cell.value}
            for field, header in (("dash:viewer", "SHACL_dash:viewer"), ("dash:editor", "SHACL_dash:editor"),
                                  ("sh:node", "SHACL_sh:node"), ("sh:uniqueLang", "SHACL_sh:uniqueLang"),
                                  ("sh:defaultValue", "SHACL_default_value"), ("sh:pattern", "SHACL_pattern")):
                raw = fdp_sheet.cell(row, headers[header]).value
                expected = rule.get(field)
                if key in ENUMS and field == "dash:editor":
                    self.equal(raw, "dash:URIEditor", f"{key}: legacy Excel editor")
                    expected = "dash:EnumSelectEditor"
                    self.equal(rule[field], expected, f"{key}: committed enum editor")
                elif key in VOCAB_PATTERNS and field == "sh:pattern":
                    self.equal(raw, entry["pattern"], f"{key}: raw vocabulary pattern")
                else:
                    self.equal(raw, expected, f"{key}: FDP cell {header}")
            heads = list(graph.objects(shape, SH["in"]))
            if key in ENUMS:
                self.equal(len(heads), 1, f"{key}: sh:in list count")
                if len(heads) == 1:
                    terms = list(Collection(graph, heads[0]))
                    self.equal(terms, list(map(URIRef, entry["values"])), f"{key}: ordered sh:in")
                    self.equal(len(terms), ENUMS[key], f"{key}: list length")
                counts["sh:in"] += 1
            else:
                self.equal(heads, [], f"{key}: no sh:in")
        for c, (_, _, uri, _, _) in self.classes.items():
            node = self.expand(uri + "Shape")
            _, g = self.graphs[node]
            self.equal(set(g.objects(node, SH.property)),
                       {URIRef(str(node)+"#"+p) for cls,p in self.source_pairs if cls==c},
                       f"{c}: exact frozen property membership")
        self.equal(card_changes, {("Catalog","dcat:dataset"), ("Distribution","dct:title")}, "cardinality changes")
        self.equal(len(range_changes), 13, "range changes")
        self.equal(card_changes | range_changes, changed_pairs, "exact 14 changed pair identities")
        self.equal(dict(nodekinds), {"sh:IRI":87, "sh:Literal":51, "sh:BlankNodeOrIRI":1, None:26}, "nodeKind distribution")
        self.equal(self.rules[R03]["sh:node"], "hrishapes:ActivityShape", "R03 target")
        self.equal(dict(counts), {"dash:viewer":165,"dash:editor":165,"sh:node":27,"sh:nodeKind":139,
                    "sh:datatype":20,"sh:uniqueLang":17,"sh:defaultValue":3,"sh:pattern":15,"sh:in":2,
                    "profile_patterns":13,"vocabulary_patterns":2}, "technical totals")
        self.equal(self.rules["DataService","dct:accessRights"]["dash:editor"], "dash:URIEditor", "R02 DataService editor")
        self.counts(changed_cells=sum(changes.values()), changed_pairs=len(changed_pairs),
                    cardinality_overrides=len(card_changes), range_overrides=len(range_changes),
                    unchanged_pairs=len(self.source_pairs)-len(changed_pairs),
                    nodekind_iri=nodekinds["sh:IRI"], nodekind_literal=nodekinds["sh:Literal"],
                    nodekind_blank_node_or_iri=nodekinds["sh:BlankNodeOrIRI"], nodekind_null=nodekinds[None],
                    **dict(counts))

    def vocabularies(self):
        ins = self.instructions["Sheet1"]
        by_pair = defaultdict(list)
        for row in range(2, 39):
            record = {field: ins.cell(row, col).value for col,field in enumerate(INSTRUCTION_FIELDS, 1)}
            record["row"] = row
            links = {field: ins.cell(row,col).hyperlink.target for col,field in enumerate(INSTRUCTION_FIELDS,1)
                     if ins.cell(row,col).hyperlink}
            if links:
                record["hyperlinks"] = links
            key = label_class(record["class_label"]), record["property_curie"]
            by_pair[key].append(record)
        explicit_vocab = {key for key,(s,r) in self.source_pairs.items()
                          if self.reference[s][f"D{r}"].value not in ("NA",None)}
        selected = explicit_vocab | set(by_pair) | OPEN_GUIDANCE | VOCAB_PATTERNS | set(TSVS) | set(ENUMS)
        self.equal(set(self.entries), selected, "vocabulary pair set")
        self.equal(len(selected), 49, "vocabulary count")
        modes, seen_rows, source_count = Counter(), [], 0
        for key in sorted(selected):
            name,row = self.source_pairs[key]
            sheet = self.reference[name]
            entry = self.entries[key]
            self.equal(entry["workbook_text"], sheet[f"D{row}"].value, f"{key}: vocabulary text")
            self.equal(entry["instructions"], by_pair[key], f"{key}: exact instruction rows/hyperlinks")
            seen_rows.extend(r["row"] for r in entry["instructions"])
            sources = []
            # Workbook vocabulary cells and their continuation rows are the
            # primary sources. If visible URI includes a fragment not in its
            # cell hyperlink, retain both; plain multiline URLs become entries.
            for current in range(row, sheet.max_row+1):
                if current != row and sheet.cell(current,3).value is not None:
                    break
                cell = sheet.cell(current,4)
                value = cell.value
                if value in ("NA",None):
                    continue
                if cell.hyperlink:
                    sources.append({"label": value, "url": cell.hyperlink.target})
                    if re.fullmatch(r"https?://\S+", value) and value != cell.hyperlink.target:
                        sources.append({"label":value,"url":value})
                else:
                    for url in re.findall(r"https?://[^\s]+", value):
                        sources.append({"label":url,"url":url})
            # The anatomy source is specified in the instruction hyperlink,
            # despite NA in the Reference vocabulary cell.
            if key == ("Dataset","hri:anatomicalLocationCovered"):
                url = by_pair[key][0]["hyperlinks"]["vocabulary"]
                sources.append({"label":url,"url":url})
            self.equal(entry["sources"], sources, f"{key}: sources including continuation cells")
            source_count += len(sources)
            mode = ("enforced_sh_in" if key in ENUMS else "enforced_uri_pattern" if key in VOCAB_PATTERNS
                    else "value_list_tsv" if key in TSVS else "recommended_external")
            self.equal(entry["mode"], mode, f"{key}: mode")
            modes[entry["mode"]] += 1
            self.equal(entry["guidance_status"], "listed" if sources or mode != "recommended_external" else "no_prescribed_vocabulary",
                       f"{key}: guidance status")
            if mode == "enforced_sh_in":
                self.equal(entry.get("editor_override"), "dash:EnumSelectEditor", f"{key}: editor override")
            self.equal(bool(entry.get("default_value_from_profile")),
                       key in {("Dataset","dcat:theme"),("DataService","dcat:theme")}, f"{key}: default linkage")
            if key in TSVS:
                filename, count = TSVS[key]
                path = CORE / "ValueLists" / filename
                self.check(filename in str(sheet[f"E{row}"].value), f"{key}: TSV not referenced by usage note")
                data = (self.root/path).read_bytes()
                table = list(csv.reader(io.StringIO(data.decode("utf-8"),newline=""),delimiter="\t"))
                expected = {"path":path.as_posix(),"git_blob_sha":hashlib.sha1(
                    f"blob {len(data)}\0".encode()+data).hexdigest(),
                    "sha256":hashlib.sha256(data).hexdigest(),"columns":table[0],"data_rows":len(table)-1}
                self.equal(table[0],["iri","label","source_vocabulary"], f"{key}: TSV columns")
                self.equal(len(table)-1,count,f"{key}: TSV data rows")
                self.check(all(len(r)==len(table[0]) for r in table[1:]),f"{key}: TSV row widths")
                self.equal(entry["tsv"], expected, f"{key}: TSV bytes/schema")
        self.equal(sorted(seen_rows),list(range(2,39)),"exact instruction row coverage")
        self.equal(dict(modes),{"enforced_sh_in":2,"enforced_uri_pattern":2,
                               "value_list_tsv":2,"recommended_external":43},"mode totals")
        self.counts(entries=len(self.entries), instructions=len(seen_rows), source_records=source_count,
                    tsv_files=len(TSVS), tsv_data_rows=36, **dict(modes))

    def packaging(self):
        raw = load_yaml(self.root / CORE / "Properties.yaml")
        package = self.profile["packaging"]
        # Reconstruct the frozen interface in memory only, never emit Properties.yaml.
        names = {c: b["publication_name"] for c,b in package["bundles"].items()}
        reconstructed = {
            "schemas": {names[c]:b["pieces"] for c,b in package["bundles"].items()},
            "parentChild": {names[c]:[names[child] for child in children]
                            for c,children in package["parent_child"].items()},
            "resources": {name:{"parentResource":names[r["parent_class"]],
                               "parentRelationIri":str(self.expand(r["property_curie"])),
                               "schema":names[r["schema_class"]]}
                          for name,r in package["resources"].items()},
            "schemasToPublish":[names[c] for c in package["schemas_to_publish"]],
            "schemaVersion":package["schema_version"], "inputDir":package["input_dir"],
            "piecesDir":package["pieces_dir"], "fairDataPointDir":package["fair_data_point_dir"],
            "validationDir":package["validation_dir"],
        }
        self.equal(reconstructed,raw,"complete Properties.yaml interface")
        self.equal(len(raw),9,"Properties.yaml field count")
        self.equal(list(reconstructed["schemas"]),list(raw["schemas"]),"bundle order")
        resources = {}
        for key,(sheet,row) in self.source_pairs.items():
            ws=self.reference[sheet]
            headers={c.value:c.column for c in ws[1] if c.value}
            if "FDP_resources" in headers:
                cell=ws.cell(row,headers["FDP_resources"])
                if cell.value:
                    resources[cell.value]={"parent_class":key[0],"property_curie":key[1],
                                           "schema_class":self.ref_slots[key].range}
        self.equal(package["resources"],resources,"raw FDP_resources")
        self.equal(len(resources),5,"resource count")
        self.equal(len(package["bundles"]),7,"bundle count")
        self.counts(properties_yaml_fields=len(raw),bundles=len(package["bundles"]),
                    resources=len(resources),schemas_to_publish=len(package["schemas_to_publish"]))

    def intentional_omissions(self):
        documents = [*self.modules.values(),self.profile,self.vocab]
        scalar_values = [normalized(s) for d in documents for s in scalar_strings(d)]
        keys_and_values = "\n".join(scalar_values)
        self.check("sempyro_" not in keys_and_values.lower(),"SeMPyRO leakage in SSOT")
        for view in (self.ref_view,self.fdp_view):
            for element in [view.schema,*view.all_classes().values(),*effective_slots(view).values(),
                            *view.all_slots().values(),*view.all_types().values()]:
                self.check(not any(str(k).lower().startswith("sempyro_") for k in element.annotations),
                           "SeMPyRO annotation in composed schema")
        self.check(not ({"Info","User Guide"} & set(self.ref_view.all_classes())),"Excel guide as class")
        self.check("http://13.81.34.152:1101/" not in keys_and_values,"Unapproved comment URL leaked")
        for coord in ("G15","D18"):
            comment=self.instructions["Sheet1"][coord].comment
            self.check(comment is not None,f"{coord}: missing frozen comment")
            if comment:
                body=normalized(comment.text.split("Comment:\n",1)[-1])
                self.check(body not in keys_and_values,f"{coord}: comment leaked")
        headers,values,legitimate = [],[],[]
        for sheet in self.reference:
            if sheet.title in ("Info","User Guide"):
                continue
            for cell in sheet[1]:
                if isinstance(cell.value,str) and cell.value.startswith(("Value","Add more columns")):
                    headers.append(cell.value)
                    values.extend(c.value for c in sheet[cell.column_letter][1:] if c.value is not None)
                elif cell.value is not None:
                    legitimate.extend(c.value for c in sheet[cell.column_letter][1:] if c.value is not None)
        legitimate.extend(c.value for row in self.instructions["Sheet1"].iter_rows() for c in row if c.value is not None)
        allowed_text=[normalized(s) for s in legitimate]
        # Generic "Value" is a legitimate semantic word, not a distinctive
        # spreadsheet instruction. Check annotation keys structurally for all
        # instance headers, and scan distinctive header text separately.
        def annotation_keys(obj):
            if isinstance(obj, dict):
                if isinstance(obj.get("annotations"), dict):
                    yield from obj["annotations"]
                for value in obj.values():
                    yield from annotation_keys(value)
            elif isinstance(obj, list):
                for value in obj:
                    yield from annotation_keys(value)

        instance_names = {normalized(h) for h in headers}
        for document in documents:
            self.check(not instance_names.intersection(annotation_keys(document)),
                       "Instance input annotation leaked")
        for header in headers:
            if header != "Value" and normalized(header) not in allowed_text:
                self.check(normalized(header) not in keys_and_values, f"Instance header leaked: {header}")
        for value in set(map(str,values)):
            text=normalized(value)
            if any(text in source for source in allowed_text):
                continue  # legitimate independently preserved source example/default
            self.check(not any(text in s for s in scalar_values),f"Instance input leaked: {value}")
        self.equal(len(values),65,"omitted instance cell count")
        self.check(all(cell.value is None for row in self.reference["Dataset"].iter_rows(
            min_col=25,max_col=52) for cell in row),"Dataset blank columns not blank")
        paragraphs=[]
        with zipfile.ZipFile(self.root/REFERENCE) as archive:
            for name in archive.namelist():
                if re.fullmatch(r"xl/drawings/drawing\d+\.xml",name):
                    root=ET.fromstring(archive.read(name))
                    for p in root.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}p"):
                        text=normalized("".join(t.text or "" for t in p.iter(
                            "{http://schemas.openxmlformats.org/drawingml/2006/main}t")))
                        if len(text)>=20:
                            paragraphs.append(text)
        for text in paragraphs:
            if any(text in source for source in allowed_text):
                continue
            self.check(not any(text in s for s in scalar_values),f"Drawing paragraph leaked: {text}")
        self.counts(omitted_instance_headers=len(headers),omitted_instance_cells=len(values),
                    checked_drawing_paragraphs=len(paragraphs),omitted_comments=2,
                    dataset_blank_columns=28,sempyro_annotations=0)

    def run(self):
        methods = (self.architecture,self.registry,self.reference_pairs,self.fdp_realization,
                   self.vocabularies,self.packaging,self.intentional_omissions)
        try:
            self.load()
        except Exception as exc:
            for name in CATEGORIES:
                self.results[name]["discrepancies"].append(f"Cannot audit source/composed inputs: {exc}")
        else:
            for category,method in zip(CATEGORIES,methods):
                self.category=category
                try:
                    method()
                except Exception as exc:
                    self.check(False,f"Audit could not complete category: {type(exc).__name__}: {exc}")
        return {"categories":self.results,"discrepancies":sum(
                len(r["discrepancies"]) for r in self.results.values())}


def audit_completeness(root: Path, output_dir: Path | None = None) -> dict:
    """Return seven category results; compose only into disposable output."""
    root=Path(root).resolve()
    if output_dir is not None:
        return Audit(root,Path(output_dir).resolve()).run()
    with TemporaryDirectory(prefix="health-ri-completeness-") as directory:
        return Audit(root,Path(directory)).run()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("."))
    parser.add_argument("--output-dir",type=Path,help="Directory for disposable composed YAML")
    parser.add_argument("--json-output",type=Path,help="Optional structured report file")
    args=parser.parse_args()
    result=audit_completeness(args.root,args.output_dir)
    text=json.dumps(result,indent=2,ensure_ascii=False)
    print(text)
    if args.json_output:
        args.json_output.write_text(text+"\n",encoding="utf-8")
    return int(result["discrepancies"]!=0)


if __name__=="__main__":
    sys.exit(main())
