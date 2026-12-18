"""Generate the review-only Excel representation of the canonical Reference model."""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from textwrap import wrap
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from linkml_runtime.utils.schemaview import SchemaView
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink
import yaml

if __package__:
    from .compose_profile import (PUBLISHED_PREFIXES, annotation, cardinality, compose,
                                  load_config, require, validate_semantics, verify_prefixes)
else:
    from compose_profile import (PUBLISHED_PREFIXES, annotation, cardinality, compose,
                                 load_config, require, validate_semantics, verify_prefixes)

EXCEL_FILENAME = "Health-RI_Reference.xlsx"
PROFILE = Path("profiles/fdp.yaml")
VOCAB = Path("vocabularies/vocabularies.yaml")
SCHEMA_DIR = Path("Documents/linkml-migration/schemas")
COMMON = Path("schema/common.yaml")
GUIDANCE = "Vocabulary guidance"
PROPERTY_HEADERS = (
    "Property label", "Definition", "Property URI", "Controlled vocabulary (if applicable)",
    "Usage note", "Requirement level", "Range", "Cardinality", "History",
    "Source of constraint", "CKAN dataset field",
)
PROPERTY_WIDTHS = (25, 50, 30, 43, 65, 17, 30, 15, 24, 28, 27)
GUIDANCE_HEADERS = ("Record", "Class", "Property label", "Property URI", "Vocabulary / source",
                    "Description / guidance", "Example", "RDF example", "Alternative view", "Source row")
GUIDANCE_WIDTHS = (15, 22, 28, 30, 52, 65, 44, 66, 50, 14)
FONT = "Calibri"
FIXED_TIMESTAMP = "2000-01-01T00:00:00Z"


def optional_annotation(element, name):
    item = element.annotations[name] if name in element.annotations else None
    return None if item is None or item.value is None else str(item.value)


def display_cardinality(slot) -> tuple[str, str]:
    """Use effective Reference semantics; preserve equivalent historical notation."""
    card = cardinality(slot)
    minimum, maximum = card["minimum_cardinality"], card["maximum_cardinality"]
    level = "Mandatory" if card["required"] else "Recommended"
    value = f"{minimum}..{'n' if maximum is None else maximum}"
    historical = optional_annotation(slot, "source_cardinality")
    if value == "1..1" and historical == "1":
        value = "1"
    require(historical is None or historical == value,
            f"{slot.name}: source cardinality disagrees with effective Reference cardinality")
    declared = optional_annotation(slot, "requirement_level")
    require(declared is None or declared == level,
            f"{slot.name}: requirement annotation disagrees with effective Reference requirement")
    return level, value


def row_order(slot):
    source_row = optional_annotation(slot, "source_row")
    return (int(source_row) if source_row else float("inf"), annotation(slot, "property_curie"))


def write_row(sheet, values, widths, *, header=False):
    """Keep every string literal (including strings beginning with '=') and fit wrapped text."""
    index = sheet.max_row + 1 if sheet.cell(1, 1).value is not None else 1
    max_lines = 1
    for col, (value, width) in enumerate(zip(values, widths, strict=True), 1):
        cell = sheet.cell(index, col, value)
        if isinstance(value, str):
            require(len(value) <= 32767, f"{sheet.title}!{cell.coordinate}: Excel text limit exceeded")
            cell.data_type = "s"
        cell.font = Font(name=FONT, size=10, bold=header, color="FFFFFF" if header else "233B50")
        cell.fill = PatternFill("solid", fgColor="233B50" if header else ("F0F5F8" if index % 2 == 0 else "FFFFFF"))
        cell.alignment = Alignment(horizontal="center" if header else "left", vertical="center", wrap_text=True)
        if value is not None:
            # Conservative estimate for Excel's proportional font, retaining explicit line breaks.
            max_lines = max(max_lines, sum(max(1, len(wrap(line, width=max(5, int(width * .86)))))
                                           for line in str(value).split("\n")))
    sheet.row_dimensions[index].height = min(409, max(28 if header else 18, max_lines * 14 + 8))
    return index


def init_table(sheet, headers, widths, *, freeze="A2"):
    sheet.sheet_view.showGridLines = False
    sheet.sheet_view.zoomScale = 85
    for col, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(col)].width = width
    write_row(sheet, headers, widths, header=True)
    sheet.freeze_panes = freeze
    sheet.print_title_rows = "1:1"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0


def finish_table(sheet):
    sheet.auto_filter.ref = sheet.dimensions


def link(cell, target=None, *, location=None, tooltip=None):
    """Native hyperlinks; a single cell can point to one destination."""
    if not target and not location:
        return
    cell.hyperlink = Hyperlink(ref=cell.coordinate, target=target, location=location, tooltip=tooltip)
    cell.font = Font(name=FONT, size=10, color="0563A6", underline="single")


def metadata_link(cell, record):
    target, location = record.get("target"), record.get("location")
    if target and location:
        target, location = target + "#" + location, None
    link(cell, target, location=location, tooltip=record.get("tooltip"))


def guidance_rows(sheet, class_name, label, curie, entry):
    """An assignment row, all source links, and all original instruction rows."""
    guidance = "No prescribed vocabulary" if entry.get("guidance_status") == "no_prescribed_vocabulary" else None
    if entry.get("tsv"):
        guidance = "Versioned value list: " + entry["tsv"]["path"]
    start = write_row(sheet, ("Assignment", class_name, label, curie, entry.get("workbook_text"),
                              guidance, None, None, None, None), GUIDANCE_WIDTHS)
    for source in entry["sources"]:
        row = write_row(sheet, ("Source", class_name, label, curie, source["label"],
                                source["url"], None, None, None, None), GUIDANCE_WIDTHS)
        link(sheet.cell(row, 5), source["url"])
        link(sheet.cell(row, 6), source["url"])
    for item in sorted(entry["instructions"], key=lambda record: record["row"]):
        fields = ("vocabulary", "description", "example", "rdf_example", "alternative_view")
        row = write_row(sheet, ("Instruction", item["class_label"], item["property_label"],
                                item["property_curie"], *(item[field] for field in fields), item["row"]),
                        GUIDANCE_WIDTHS)
        for col, field in enumerate(fields, 5):
            if field in item.get("hyperlinks", {}):
                link(sheet.cell(row, col), item["hyperlinks"][field])
    return start


def canonical_xlsx(workbook: Workbook) -> bytes:
    """Normalize openpyxl's save-time metadata and ZIP container across independent builds."""
    unsorted = BytesIO()
    workbook.save(unsorted)
    result = BytesIO()
    with ZipFile(unsorted) as source, ZipFile(result, "w", compression=ZIP_STORED) as target:
        for name in sorted(source.namelist()):
            data = source.read(name)
            if name == "docProps/core.xml":
                for field in (b"created", b"modified"):
                    pattern = rb"(<dcterms:" + field + rb"[^>]*>)[^<]*(</dcterms:" + field + rb">)"
                    data, count = re.subn(pattern, rb"\g<1>" + FIXED_TIMESTAMP.encode() + rb"\g<2>", data)
                    require(count == 1, f"Unexpected openpyxl core metadata: {field!r}")
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            # Stored members avoid platform-dependent deflate streams.
            target.writestr(info, data)
    return result.getvalue()


def generate_excel(reference: Path, root: Path, profile: dict, vocab: dict, vocab_schema: dict,
                   output: Path) -> Path:
    """Render a composed, validated Reference export; reject the FDP realization."""
    root, reference, output = Path(root), Path(reference), Path(output)
    require(profile["scope"] == vocab["scope"] == "full", "Excel export requires scope: full")
    view = SchemaView(str(reference))
    verify_prefixes(view)
    try:
        slots = validate_semantics(view, profile, vocab, vocab_schema, derived=False)
    except ValueError as exc:
        raise ValueError(f"Not a validated Reference schema: {exc}") from exc
    common = yaml.safe_load((root / COMMON).read_text(encoding="utf-8"))
    prefix_links = json.loads(common.get("annotations", {}).get("prefix_links", "{}"))
    require({k: v for k, v in common["prefixes"].items() if k != "linkml"} == PUBLISHED_PREFIXES,
            "Unexpected published prefixes")

    workbook = Workbook()
    info = workbook.active
    info.title = "Info"
    workbook.properties.creator = "Health-RI"
    workbook.properties.title = "Health-RI Reference metadata specification"
    workbook.properties.created = workbook.properties.modified = datetime(2000, 1, 1)
    init_table(info, ("Health-RI Reference metadata specification", "Details"), (42, 100))
    for row in (
        ("Model version", str(view.schema.version)),
        ("Status", "Generated for review. The seven YAML files remain authoritative; do not edit this workbook as the model."),
        ("Classes / class-property pairs", f"{len(profile['classes'])} / {len(slots)}"),
        ("Reference model", "schema/health-ri-core.yaml and imported modules; not derived-fdp.yaml"),
        ("Vocabulary guidance", "vocabularies/vocabularies.yaml; class-specific sources and instructions are on the Vocabulary guidance tab. NA indicates no prescribed vocabulary in the property table."),
        ("Reference SHA-256", hashlib.sha256(reference.read_bytes()).hexdigest()),
        ("Vocabulary SHA-256", hashlib.sha256((root / VOCAB).read_bytes()).hexdigest()),
        ("Regenerate", "python scripts/linkml_migration/sync_artifacts.py --root . --write"),
        ("Propose changes", "Edit and review the authoritative YAML in Git; refer to Documents/linkml-migration/CONTRIBUTING-LINKML.md."),
    ):
        write_row(info, row, (42, 100))
    prefixes = workbook.create_sheet("prefixes")
    init_table(prefixes, ("prefix", "namespace"), (21, 86))
    for prefix, namespace in common["prefixes"].items():
        if prefix == "linkml":
            continue
        row = write_row(prefixes, (prefix, namespace), (21, 86))
        if prefix in prefix_links:
            metadata_link(prefixes.cell(row, 2), prefix_links[prefix])
    finish_table(prefixes)
    classes = workbook.create_sheet("classes")
    class_widths = (26, 50, 31, 31)
    init_table(classes, ("sheet_name", "description", "class_URI", "SHACL_target_ontology_name"), class_widths)
    # The validated registry provides stable display order and historical sheet aliases.
    sheets = {}
    for name in profile["classes"]:
        cls = view.get_class(name)
        sheet_name = annotation(cls, "sheet_name")
        require(len(sheet_name) <= 31 and not re.search(r"[\\/*?:\[\]]", sheet_name) and
                sheet_name.casefold() not in {s.casefold() for s in (*workbook.sheetnames, GUIDANCE)},
                f"Invalid or duplicate Excel sheet name: {sheet_name}")
        row = write_row(classes, (sheet_name, cls.description, annotation(cls, "source_class_uri"), cls.class_uri),
                        class_widths)
        link(classes.cell(row, 1), location=f"'{sheet_name.replace(chr(39), chr(39)*2)}'!A1")
        sheets[name] = workbook.create_sheet(sheet_name)
        init_table(sheets[name], PROPERTY_HEADERS, PROPERTY_WIDTHS, freeze="B2")
    finish_table(classes)
    guidance = workbook.create_sheet(GUIDANCE)
    init_table(guidance, GUIDANCE_HEADERS, GUIDANCE_WIDTHS, freeze="C2")
    for name, sheet in sheets.items():
        for slot in sorted((slot for (c, _), slot in slots.items() if c == name), key=row_order):
            curie = annotation(slot, "property_curie")
            level, card = display_cardinality(slot)
            entry = vocab["entries"].get(name, {}).get(curie)
            vocabulary = entry.get("workbook_text") if entry else "NA"
            if entry and entry.get("guidance_status") == "listed" and vocabulary in (None, "", "NA"):
                vocabulary = "See Vocabulary guidance"
            row = write_row(sheet, (slot.title, slot.description, curie, vocabulary,
                                    optional_annotation(slot, "usage_note"), level,
                                    annotation(slot, "conceptual_range"), card,
                                    optional_annotation(slot, "modelling_history"),
                                    optional_annotation(slot, "constraint_source"),
                                    optional_annotation(slot, "ckan_field")), PROPERTY_WIDTHS)
            metadata = json.loads(optional_annotation(slot, "source_links") or "{}")
            for col, field in enumerate(PROPERTY_HEADERS, 1):
                if field in metadata:
                    metadata_link(sheet.cell(row, col), metadata[field])
            if entry:
                start = guidance_rows(guidance, sheet.title, slot.title, curie, entry)
                # Preserve the direct primary source where its label matches the cell;
                # all other links (including alternate authorities) remain in guidance.
                primary = next((s for s in entry["sources"] if s["label"] == vocabulary), None)
                if primary:
                    link(sheet.cell(row, 4), primary["url"])
                elif vocabulary != "NA":
                    link(sheet.cell(row, 4), location=f"'{GUIDANCE}'!A{start}")
        finish_table(sheet)
    finish_table(guidance)
    data = canonical_xlsx(workbook)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--schema-dir", type=Path, default=SCHEMA_DIR)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        profile, vocab, vocab_schema = load_config(root, PROFILE, VOCAB, args.schema_dir)
        with TemporaryDirectory(prefix="healthri-excel-") as temp:
            reference, _ = compose(root, PROFILE, VOCAB, args.schema_dir, Path(temp))
            result = generate_excel(reference, root, profile, vocab, vocab_schema,
                                    args.output_dir / EXCEL_FILENAME)
        print(f"Generated Reference workbook: {result}")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Excel generation failed: {exc}\n")


if __name__ == "__main__":
    main()
