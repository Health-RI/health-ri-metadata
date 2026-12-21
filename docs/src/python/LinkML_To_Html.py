"""Generate property tables exclusively from local Reference LinkML artifacts.

The presentation helpers retain the historical Excel generator's formatting
contract; no workbook is read or imported by this module.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
from urllib.parse import urlparse, urlunparse

import pandas as pd
import yaml
from linkml_runtime.utils.schemaview import SchemaView


ROOT = Path(__file__).resolve().parents[2]
MODEL_ROOT = ROOT.parent
SCHEMA = MODEL_ROOT / "dist/linkml/consolidated-reference.yaml"
VOCABULARIES = MODEL_ROOT / "vocabularies/vocabularies.yaml"
SOURCE = MODEL_ROOT / "dist/linkml/release-manifest.json"
LINKS = ROOT / "src/python/links.json"
OUTPUT = ROOT / "src/property"
COLUMNS = ["Property label", "Definition", "Property URI", "Range", "Cardinality", "Usage note"]


def extract_urls(text):
    if not isinstance(text, str):
        return []
    return re.findall(r'https?://[^\s\]\),]+', text)


def strip_urls(text):
    if not isinstance(text, str):
        return ""
    return re.sub(r'https?://[^\s\]\),]+', '', text)


def make_clickable(url):
    return f'<a href="{url}">{url}</a>'


def normalize_url(url):
    parsed = urlparse(url)
    return urlunparse((
        "",
        parsed.netloc,
        parsed.path.rstrip("/"),
        "", "", ""
    ))


def select_canonical_urls(urls):
    groups = {}

    for url in urls:
        if not url:
            continue

        base = normalize_url(url)
        groups.setdefault(base, []).append(url)

    final = []

    for variants in groups.values():
        fragments = [u for u in variants if "#" in u]
        if fragments:
            final.append(fragments[0])
        else:
            https = [u for u in variants if u.startswith("https")]
            final.append(https[0] if https else variants[0])

    return final


def resolve_vocab_labels(text, mapping):
    if not isinstance(text, str):
        return []

    return [
        url for label, url in mapping.items()
        if label.lower() in text.lower()
    ]


def normalize_table_text(value):
    """
    Convert line breaks and tabs in Excel/table cell text to spaces before
    pandas serializes the DataFrame to HTML.

    pandas.to_html() can serialize newline characters in a way that
    results in the literal characters "\\n" appearing in the generated
    HTML. Bikeshed then displays those characters instead of treating
    them as whitespace.

    This handles:
      - Windows line breaks: \\r\\n
      - Unix line breaks: \\n
      - Old Mac line breaks: \\r
      - Tabs: \\t
      - Literal escaped sequences: \\\\n
    """
    if not isinstance(value, str):
        return value

    return re.sub(r"(?:\r\n|\r|\n|\t|\\n)+", " ", value)


def preserve_usage_spacing(text):
    """Preserve intentional indentation and repeated spaces in HTML prose.

    Browsers collapse plain spaces. The existing published fragments use
    non-breaking spaces for the indented access-rights paragraphs and
    double-space separators; keep that presentation without changing text.
    """
    text = re.sub(r"(?:\r\n|\r|\n)( {2,})",
                  lambda match: "&nbsp;" * len(match.group(1)) + " ", text)
    return re.sub(r" {2,}", lambda match: "&nbsp;" * len(match.group()),
                  normalize_table_text(text))


def build_usage_note(row, source_urls, links):

    base = row["Usage note"]
    if not isinstance(base, str) or not base.strip():
        base = "N.A."
    base = preserve_usage_spacing(base)

    # Format deprecation notices at generation time, not in the workbook.
    base = base.replace(
        "This property will be deprecated in the next major release.",
        "<strong>This property will be deprecated in the next major release.</strong>"
    )
    base = base.replace(
        "Note: This property will be deprecated in the upcoming major release.",
        "<strong>Note: This property will be deprecated in the upcoming major release.</strong>"
    )

    vocab = row["Controlled vocabulary (if applicable)"]

    if not isinstance(vocab, str) or not vocab.strip():
        return base

    # URLs
    text_urls = extract_urls(vocab)
    mapped_urls = resolve_vocab_labels(
        vocab,
        links["vocabLabelMapping"]
    )

    urls = select_canonical_urls(
        text_urls + source_urls + mapped_urls
    )

    # Clean vocab text
    mapping_labels = [
        k.lower()
        for k in links["vocabLabelMapping"].keys()
    ]

    clean_lines = []

    for line in strip_urls(vocab).split("\n"):
        l = line.strip()

        if not l:
            continue

        lower = l.lower()

        if any(label in lower for label in mapping_labels):
            continue

        if len(l.split()) <= 6:
            continue

        if not re.search(
            r"\b(is|are|must|should|may|use|used|provides|represents)\b",
            lower
        ):
            continue

        clean_lines.append(l)

    clean_text = "<br>".join(clean_lines)

    parts = []


    if clean_text:
        parts.append(clean_text)

    if urls:
        if clean_text:
            parts.append("")
        parts.extend([
            make_clickable(u)
            for u in urls
        ])
        parts.append("")

    vocab_block = "<br>".join(parts)

    return (
        base
        + "<br><br><strong>Controlled vocabulary:</strong>"
        + (" " + vocab_block if vocab_block else "")
    )


def annotation(element, name, default=None):
    item = element.annotations[name] if name in element.annotations else None
    return str(item.value) if item is not None and item.value is not None else default


def resolve(path):
    path = Path(path)
    return path if path.is_absolute() else ROOT / path


def verify_record(path, record):
    data = path.read_bytes()
    if record["sha256"] != hashlib.sha256(data).hexdigest() or record["size_bytes"] != len(data):
        raise ValueError(f"{path}: Reference build provenance checksum mismatch")


def verify_inputs(schema_path, vocabulary_path, manifest_path, model_root):
    provenance = json.loads(manifest_path.read_text(encoding="utf-8"))
    if provenance["manifest_schema_version"] != "1.0.0":
        raise ValueError("Unsupported Reference release manifest version")
    records = provenance["authoritative_sources"]
    sources = {r["path"]: r for r in records}
    expected = {".linkmllint.yaml", "profiles/fdp.yaml", "vocabularies/vocabularies.yaml",
                *[f"schema/{name}.yaml" for name in ("common", "health-ri-core",
                    "catalogue-model", "supporting-entities", "tabular-model")],
                *[f"Formalisation(shacl)/Core/ValueLists/{name}.tsv" for name in
                    ("edam-has-topic", "schema-measurement-technique")]}
    if len(records) != len(sources) or set(sources) != expected:
        raise ValueError("Unexpected Reference source manifest inventory")
    for rel, record in sources.items():
        verify_record(model_root / rel, record)
    exports = [r for r in provenance["generated_artifacts"]["linkml"]
               if r["path"] == "linkml/consolidated-reference.yaml"]
    if len(exports) != 1:
        raise ValueError("Manifest must designate one canonical Reference export")
    verify_record(schema_path, exports[0])
    verify_record(vocabulary_path, sources["vocabularies/vocabularies.yaml"])
    return provenance


def reference_cardinality(slot):
    """Use exact source display spelling only after checking resolved semantics."""
    cardinality = annotation(slot, "source_cardinality")
    requirement = annotation(slot, "requirement_level")
    bounds = {"1": (1, 1), "1..1": (1, 1), "0..1": (0, 1),
              "0..n": (0, None), "1..n": (1, None)}
    if cardinality not in bounds:
        raise ValueError(f"{slot.name}: unsupported Reference cardinality {cardinality!r}")
    minimum, maximum = bounds[cardinality]
    expected_requirement = "Mandatory" if minimum else "Recommended"
    if (requirement != expected_requirement or bool(slot.required) != bool(minimum)
            or bool(slot.recommended) != (not minimum)
            or bool(slot.multivalued) != (maximum is None)
            or (slot.minimum_cardinality or 0) != minimum
            or slot.maximum_cardinality != maximum):
        raise ValueError(f"{slot.name}: non-Reference cardinality/requirement realization")
    return cardinality


def reference_range(view, slot):
    """Check that the actual range agrees with the preserved conceptual range."""
    display = annotation(slot, "conceptual_range")
    curie = annotation(slot, "conceptual_range_curie")
    if not display or not curie:
        raise ValueError(f"{slot.name}: missing Reference conceptual range")
    if display.endswith(" (IRI)"):
        valid = slot.range == "uri" and display == curie + " (IRI)"
    elif slot.range in view.all_classes():
        valid = str(view.get_class(slot.range).class_uri) == curie == display
    else:
        type_definition = view.get_type(slot.range)
        valid = type_definition is not None and str(type_definition.uri) == curie == display
    if not valid:
        raise ValueError(f"{slot.name}: non-Reference range realization")
    return display


def vocabulary_presentation(entry):
    """Reconstruct workbook presentation text from the structured vocabulary data.

    The legacy table omitted NA cells. Continuation rows appear as additional
    source labels; retain their order without duplicating text already present.
    """
    vocab = entry.get("workbook_text")
    if not vocab or vocab == "NA":
        return "", []
    sources = entry.get("sources", [])
    if sources and sources[0].get("label") == vocab:
        seen = {vocab}
        for source in sources[1:]:
            label = source.get("label")
            if label and label not in seen:
                vocab += "\n" + label
                seen.add(label)
    return vocab, [source["url"] for source in sources if source.get("url")]


def render_tables(schema_path, vocabulary_path, links_path, source_path=SOURCE, *, model_root=MODEL_ROOT):
    """Validate all inputs and render every fragment before publishing any file."""
    if schema_path.name.lower() == "derived-fdp.yaml":
        raise ValueError("FDP schema is not a Reference documentation source")
    provenance = verify_inputs(schema_path, vocabulary_path, source_path, model_root)
    view = SchemaView(str(schema_path))
    if (str(view.schema.version) != provenance["model_version"] or view.schema.imports
            or not view.schema.slots):
        raise ValueError("Expected standalone canonical Reference schema, not FDP profile")
    vocab = yaml.safe_load(vocabulary_path.read_text(encoding="utf-8"))["entries"]
    links = json.loads(links_path.read_text(encoding="utf-8"))
    tables = {}
    seen_pairs = set()
    for class_name, cls in view.all_classes().items():
        sheet_name = annotation(cls, "sheet_name")
        if not sheet_name or not re.fullmatch(r"[A-Za-z0-9_]+", sheet_name):
            raise ValueError(f"{class_name}: invalid or missing source sheet name")
        rows = []
        order = set()
        for slot in view.class_induced_slots(class_name):
            curie = annotation(slot, "property_curie")
            source_row = int(annotation(slot, "source_row"))
            if (not curie or (class_name, curie) in seen_pairs or source_row in order
                    or source_row < 2 or annotation(slot, "source_sheet") != sheet_name
                    or not slot.title or slot.description is None):
                raise ValueError(f"{class_name}/{slot.name}: incomplete/duplicate source metadata")
            seen_pairs.add((class_name, curie))
            order.add(source_row)
            vocab_text, urls = vocabulary_presentation(vocab.get(class_name, {}).get(curie, {}))
            row = {
                "Property label": slot.title,
                "Definition": slot.description,
                "Property URI": curie,
                "Range": reference_range(view, slot),
                "Cardinality": reference_cardinality(slot),
                "Usage note": annotation(slot, "usage_note"),
                "Controlled vocabulary (if applicable)": vocab_text,
            }
            row["Usage note"] = build_usage_note(row, urls, links)
            rows.append((source_row, {key: normalize_table_text(row[key]) for key in COLUMNS}))
        if not rows:
            continue
        filename = f"properties-{sheet_name.lower()}.html"
        if filename in tables:
            raise ValueError(f"Duplicate table name: {filename}")
        frame = pd.DataFrame([row for _, row in sorted(rows)], columns=COLUMNS)
        tables[filename] = frame.to_html(index=False, escape=False).encode("utf-8")
    if not tables:
        raise ValueError("Reference schema contains no property tables")
    return tables


def synchronize(tables, directory, check):
    """Check every output byte and unexpected HTML file, without writes in check mode."""
    extras = sorted(p.name for p in directory.glob("*.html") if p.name not in tables)
    if extras:
        raise ValueError("Unexpected HTML tables: " + ", ".join(extras))
    if check:
        drift = [name for name, data in sorted(tables.items())
                 if not (directory / name).is_file() or (directory / name).read_bytes() != data]
        if drift:
            raise ValueError("Property-table drift: " + ", ".join(drift))
        print(f"Verified {len(tables)}/{len(tables)} property tables byte-for-byte")
        return
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in sorted(tables.items()):
        (directory / name).write_bytes(data)
        print(f"Generated {directory / name}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", type=Path, default=SCHEMA)
    parser.add_argument("--vocabularies", type=Path, default=VOCABULARIES)
    parser.add_argument("--links", type=Path, default=LINKS)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    parser.add_argument("--manifest", type=Path, default=SOURCE)
    parser.add_argument("--check", action="store_true", help="Verify expected HTML without writing files")
    args = parser.parse_args(argv)
    try:
        tables = render_tables(resolve(args.schema), resolve(args.vocabularies), resolve(args.links), resolve(args.manifest))
        synchronize(tables, resolve(args.output_dir), args.check)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
