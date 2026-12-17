"""Validate the Health-RI profile/registry and compose isolated LinkML exports."""
from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from linkml_runtime.dumpers import yaml_dumper
from linkml_runtime.utils.schemaview import SchemaView
from rdflib import URIRef

PUBLISHED_PREFIXES = {
    "adms": "http://www.w3.org/ns/adms#",
    "csvw": "http://www.w3.org/ns/csvw#",
    "dash": "http://datashapes.org/dash#",
    "dcat": "http://www.w3.org/ns/dcat#",
    "dcatap": "http://data.europa.eu/r5r/",
    "dct": "http://purl.org/dc/terms/",
    "dpv": "https://w3id.org/dpv#",
    "dqv": "http://www.w3.org/ns/dqv#",
    "eli": "http://data.europa.eu/eli/ontology#",
    "foaf": "http://xmlns.com/foaf/0.1/",
    "healthdcatap": "http://healthdataportal.eu/ns/health#",
    "hri": "https://w3id.org/health-ri/metadata-vocabulary#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "sh": "http://www.w3.org/ns/shacl#",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "spdx": "http://spdx.org/rdf/terms#",
    "vcard": "http://www.w3.org/2006/vcard/ns#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "edam": "http://edamontology.org/",
    "oa": "http://www.w3.org/ns/oa#",
    "prov": "http://www.w3.org/ns/prov#",
    "schema": "https://schema.org/",
    "hrishapes": "http://data.health-ri.nl/core/p2/",
}
CARDINALITY_FIELDS = ("required", "recommended", "multivalued",
                      "minimum_cardinality", "maximum_cardinality")
DATATYPES = {"string": "xsd:string", "datetime": "xsd:dateTime",
             "nonnegative_integer": "xsd:nonNegativeInteger",
             "xml_duration": "xsd:duration", "hex_binary": "xsd:hexBinary"}


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject duplicate keys at every mapping level, including YAML merges."""

    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in result:
                raise ValueError(f"Duplicate YAML key {key!r} at {key_node.start_mark}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def read_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return yaml.load(handle, Loader=UniqueKeyLoader)


def relative_to_root(root: Path, path: Path) -> Path:
    return path if path.is_absolute() else root / path


def require(condition, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_document(data: dict, schema_path: Path) -> dict:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(data), key=lambda e: e.json_path)
    require(not errors, f"{schema_path.name}: " +
            "; ".join(f"{e.json_path}: {e.message}" for e in errors))
    return schema


def load_config(root: Path, profile_path: Path, vocabulary_path: Path, schema_dir: Path):
    profile = read_yaml(relative_to_root(root, profile_path))
    vocab = read_yaml(relative_to_root(root, vocabulary_path))
    validate_document(profile, schema_dir / "fdp-profile.schema.json")
    vocab_schema = validate_document(vocab, schema_dir / "vocabularies.schema.json")
    require(profile["scope"] == vocab["scope"], "Profile/vocabulary scope mismatch")
    return profile, vocab, vocab_schema


def expand(curie: str) -> URIRef:
    """Resolve only a published CURIE, never guess aliases from RDFLib."""
    prefix, sep, local = str(curie).partition(":")
    require(sep and prefix in PUBLISHED_PREFIXES and
            re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", local),
            f"Invalid or unresolved Health-RI CURIE: {curie!r}")
    return URIRef(PUBLISHED_PREFIXES[prefix] + local)


def verify_prefixes(view: SchemaView) -> None:
    """Check root and every project module; accept types' known schema alias."""
    for module in view.all_schema():
        if module.id == "https://w3id.org/linkml/types":
            continue
        for key, iri in PUBLISHED_PREFIXES.items():
            entry = module.prefixes.get(key)
            require(entry is not None and entry.prefix_reference == iri,
                    f"{module.name}: prefix drift for {key}, expected {iri}")
        require("linkml" in module.prefixes and
                module.prefixes["linkml"].prefix_reference == "https://w3id.org/linkml/",
                f"{module.name}: invalid linkml namespace")
    for key, iri in PUBLISHED_PREFIXES.items():
        require(str(view.namespaces().get(key)) == iri,
                f"Effective prefix drift for {key}, expected {iri}")
    require(view.schema.default_prefix == "hrishapes", "Unexpected default_prefix")


def annotation(element, tag: str) -> str:
    value = element.annotations[tag] if tag in element.annotations else None
    require(value is not None and value.value is not None,
            f"{element.name}: missing annotation {tag}")
    return str(value.value)


def pair_slots(view: SchemaView) -> dict:
    """Resolve pair identity from effective induced slots, not internal names."""
    result = {}
    for class_name in view.all_classes():
        paths = set()
        for slot in view.class_induced_slots(class_name):
            curie = annotation(slot, "property_curie")
            path = expand(curie)
            require(str(slot.slot_uri) == str(path),
                    f"{class_name}/{curie}: slot_uri differs from expanded CURIE")
            require(path not in paths, f"{class_name}/{curie}: duplicate expanded path")
            require(slot.title and slot.description is not None,
                    f"{class_name}/{curie}: missing property title/definition")
            paths.add(path)
            result[class_name, curie] = slot
    return result


def cardinality(slot) -> dict:
    """Effective cardinality of an induced slot; reject inconsistent fields."""
    minimum = int(bool(slot.required))
    maximum = None if slot.multivalued else 1
    require(bool(slot.recommended) != bool(slot.required) and
            slot.minimum_cardinality in (None, minimum) and
            (minimum == 0 or slot.minimum_cardinality == 1) and
            slot.maximum_cardinality == maximum,
            f"{slot.name}: inconsistent required/recommended/min/max/multivalued")
    return dict(zip(CARDINALITY_FIELDS, (bool(slot.required), bool(slot.recommended),
                bool(slot.multivalued), minimum, maximum)))


def flattened(mapping: dict) -> dict:
    return {(c, p): record for c, props in mapping.items() for p, record in props.items()}


def validate_semantics(view: SchemaView, profile: dict, vocab: dict,
                       vocab_schema: dict, *, derived=False) -> dict:
    """Check cross-file identity, cardinality, range and constraint ownership."""
    classes = set(view.all_classes())
    require(classes == set(profile["classes"]) == set(profile["properties"]),
            "FDP class registry/properties do not exactly cover schema classes")
    slots = pair_slots(view)
    rules = flattened(profile["properties"])
    entries = flattened(vocab["entries"])
    require(set(slots) == set(rules),
            f"FDP pair mismatch: missing {set(slots)-set(rules)}, extra {set(rules)-set(slots)}")
    expected = {(c, p) for c, definition in
                vocab_schema["properties"]["entries"]["properties"].items()
                for p in definition["properties"] if (c, p) in slots}
    require(set(entries) == expected and set(vocab["entries"]) <= classes,
            f"Vocabulary pair mismatch: missing {expected-set(entries)}, extra {set(entries)-expected}")
    if profile["scope"] == "full":
        require(sum("cardinality_override" in r for r in rules.values()) == 2 and
                sum("range_override" in r for r in rules.values()) == 13,
                "Full baseline requires exactly two cardinality and thirteen range overrides")
    for c, class_rule in profile["classes"].items():
        cls = view.get_class(c)
        expand(cls.class_uri)
        expand(annotation(cls, "source_class_uri"))
        require(cls.title == c and annotation(cls, "sheet_name") == class_rule["sheet_name"],
                f"{c}: class metadata disagrees with registry")
        require(class_rule["node_shape_name"] == c + profile["shape_suffix"],
                f"{c}: inconsistent shape name")
    for key, slot in slots.items():
        rule = rules[key]
        entry = entries.get(key, {})
        label = "/".join(key)
        expand(annotation(slot, "conceptual_range_curie"))
        card = cardinality(slot)
        if "cardinality_override" in rule and derived:
            require(card == rule["cardinality_override"], f"{label}: override lost")
        range_name = slot.range
        if "range_override" in rule:
            require(range_name == "uri" if derived else range_name in classes,
                    f"{label}: invalid class-to-IRI override")
            range_name = "uri"
        for field in ("dash:viewer", "dash:editor", "sh:node", "sh:nodeKind", "sh:datatype"):
            if rule[field] is not None:
                expand(rule[field])
        if range_name in classes:
            require(rule["sh:node"] == "hrishapes:" + range_name + profile["shape_suffix"]
                    and rule["sh:nodeKind"] in (None, "sh:BlankNodeOrIRI")
                    and rule["sh:datatype"] is None, f"{label}: nested realization mismatch")
        elif range_name == "uri":
            require(rule["sh:node"] is None and rule["sh:nodeKind"] == "sh:IRI"
                    and rule["sh:datatype"] is None, f"{label}: IRI realization mismatch")
        elif range_name in DATATYPES or range_name == "rdf_literal":
            require(rule["sh:node"] is None and rule["sh:nodeKind"] == "sh:Literal"
                    and rule["sh:datatype"] == DATATYPES.get(range_name),
                    f"{label}: literal realization mismatch")
        else:
            raise ValueError(f"{label}: unsupported range {range_name}")
        mode = entry.get("mode")
        require((rule["dash:editor"] == "dash:EnumSelectEditor") == (mode == "enforced_sh_in"),
                f"{label}: enum editor/registry mismatch")
        if mode == "enforced_sh_in":
            require(entry["editor_override"] == rule["dash:editor"] and
                    rule["sh:nodeKind"] == "sh:IRI", f"{label}: enum realization mismatch")
        if mode == "enforced_uri_pattern":
            require("sh:pattern" not in rule and rule["sh:nodeKind"] == "sh:IRI",
                    f"{label}: duplicate pattern ownership or non-IRI pattern")
        if entry.get("default_value_from_profile"):
            require("sh:defaultValue" in rule, f"{label}: missing profile default")
        if "sh:defaultValue" in rule:
            require(rule["sh:nodeKind"] == "sh:IRI", f"{label}: IRI default on non-IRI slot")
    return slots


def compose(root: Path, profile_path: Path, vocabulary_path: Path,
            schema_dir: Path, output_dir: Path) -> tuple[Path, Path]:
    """Fail before publishing files; round-trip both standalone schemas."""
    profile, vocab, vocab_schema = load_config(root, profile_path, vocabulary_path, schema_dir)
    reference = SchemaView(str(relative_to_root(root, Path(profile["base_reference_schema"]))))
    verify_prefixes(reference)
    reference.merge_imports()
    verify_prefixes(reference)
    reference.schema.source_file = None
    original = validate_semantics(reference, profile, vocab, vocab_schema)
    reference_yaml = yaml_dumper.dumps(reference.schema)
    derived = SchemaView(copy.deepcopy(reference.schema))
    rules = flattened(profile["properties"])
    for class_name, cls in derived.schema.classes.items():
        cls.attributes = {}
        for key, slot in original.items():
            if key[0] != class_name:
                continue
            attr = copy.deepcopy(slot)
            attr.domain_of = [class_name]
            rule = rules[key]
            if "cardinality_override" in rule:
                for field, value in rule["cardinality_override"].items():
                    setattr(attr, field, None if field == "minimum_cardinality" and value == 0 else value)
            if "range_override" in rule:
                attr.range = rule["range_override"]
                attr.inlined = attr.inlined_as_list = None
            cls.attributes[attr.name] = attr
        cls.slots = []
        cls.slot_usage = {}
    derived.schema.slots = {}
    derived.set_modified()
    derived_yaml = yaml_dumper.dumps(derived.schema)
    require(yaml_dumper.dumps(reference.schema) == reference_yaml, "Reference was mutated")
    with TemporaryDirectory() as directory:
        for name, content, is_derived in (
            ("consolidated-reference.yaml", reference_yaml, False),
            ("derived-fdp.yaml", derived_yaml, True),
        ):
            temp = Path(directory) / name
            temp.write_text(content, encoding="utf-8")
            check = SchemaView(str(temp))
            verify_prefixes(check)
            reloaded = validate_semantics(check, profile, vocab, vocab_schema, derived=is_derived)
            for key, before in original.items():
                after = reloaded[key]
                rule = rules[key] if is_derived else {}
                require(cardinality(after) == rule.get("cardinality_override", cardinality(before))
                        and after.range == rule.get("range_override", before.range)
                        and after.title == before.title and after.description == before.description
                        and after.annotations == before.annotations and after.slot_uri == before.slot_uri,
                        f"{key}: effective slot changed on round trip")
                if "range_override" in rule:
                    require(not after.inlined and not after.inlined_as_list, f"{key}: stale inlining")
            if is_derived:
                require(not check.schema.slots and all(not c.slots and not c.slot_usage
                        for c in check.schema.classes.values()), "Stale global slot references")
    output_dir.mkdir(parents=True, exist_ok=True)
    ref_file, fdp_file = (output_dir / n for n in ("consolidated-reference.yaml", "derived-fdp.yaml"))
    ref_file.write_text(reference_yaml, encoding="utf-8")
    fdp_file.write_text(derived_yaml, encoding="utf-8")
    print(f"Validated {len(profile['classes'])} classes / {len(original)} pairs; wrote {ref_file} and {fdp_file}")
    return ref_file, fdp_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--profile", type=Path, default=Path("profiles/fdp.yaml"))
    parser.add_argument("--vocabularies", type=Path, default=Path("vocabularies/vocabularies.yaml"))
    parser.add_argument("--schema-dir", type=Path, default=Path("Documents/linkml-migration/schemas"))
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        compose(args.root, args.profile, args.vocabularies, args.schema_dir, args.output_dir)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Composition failed: {exc}\n")


if __name__ == "__main__":
    main()
