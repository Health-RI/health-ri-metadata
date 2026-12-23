"""Generate and synchronize SVG diagrams from the canonical Reference LinkML export.

The shared SchemaView inventory is the only semantic input to either renderer.
No remote rendering services, FDP constraints, or manually maintained graph.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from linkml_runtime.utils.schemaview import SchemaView

if __package__:
    from .sync_artifacts import sync as sync_model
else:
    from sync_artifacts import sync as sync_model

REFERENCE = Path("dist/linkml/consolidated-reference.yaml")
MODULES = Path("schema/health-ri-core.yaml")
DESTINATION = Path("dist/diagrams")
SVG = "{http://www.w3.org/2000/svg}"
COLORS = {"core": "#E3EFF9", "support": "#F1F4F7",
          "tabular": "#E6F3E9", "other": "#F4F4F4", "focal": "#C8E7EB"}
CATEGORIES = {"catalogue-model": "core", "supporting-entities": "support",
              "tabular-model": "tabular"}
CURIE = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*:[A-Za-z0-9_.-]+\Z")
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
CARDINALITY = re.compile(r"\d+(?:\.\.(?:\d+|n))?\Z")
RENDERERS = ("plantuml", "mermaid")


@dataclass(frozen=True)
class Class:
    name: str
    curie: str
    category: str


@dataclass(frozen=True)
class Property:
    owner: str
    curie: str
    target: str | None
    range_curie: str
    cardinality: str
    requirement: str

    @property
    def multiplicity(self) -> str:
        return f"{self.cardinality} {self.requirement[0]}"

    @property
    def label(self) -> str:
        return f"{self.curie} : {self.range_curie} [{self.cardinality}] {self.requirement[0]}"


@dataclass(frozen=True)
class Model:
    version: str
    classes: dict[str, Class]
    properties: tuple[Property, ...]


@dataclass(frozen=True)
class View:
    path: Path
    nodes: tuple[str, ...]
    rows: tuple[Property, ...]
    edges: tuple[Property, ...]
    focal: str | None = None


def require(condition, message: str) -> None:
    if not condition:
        raise ValueError(message)


def annotation(slot, name: str) -> str:
    require(name in slot.annotations, f"{slot.name}: missing {name} annotation")
    return str(slot.annotations[name].value)


def extract(root: Path) -> Model:
    """Load verified canonical Reference semantics, grouping classes by source module."""
    reference = SchemaView(str(root / REFERENCE))
    source = SchemaView(str(root / MODULES))
    classes = reference.all_classes()
    original = source.all_classes()
    require(set(classes) == set(original), "Reference classes differ from modular sources")
    result = {}
    props = []
    for name in sorted(classes):
        c = classes[name]
        require(NAME.fullmatch(name) and CURIE.fullmatch(c.class_uri or ""),
                f"Unsupported class name/URI: {name}, {c.class_uri}")
        require(not c.is_a and not c.mixins,
                f"{name}: declared inheritance/mixins require an explicit diagram rule")
        module = str(original[name].from_schema).rsplit("/", 1)[-1]
        result[name] = Class(name, c.class_uri, CATEGORIES.get(module, "other"))
        # Induced slots include shared slots with class-level overrides.
        for slot in reference.class_induced_slots(name):
            curie = annotation(slot, "property_curie")
            concept = annotation(slot, "conceptual_range_curie")
            cardinality = annotation(slot, "source_cardinality")
            requirement = annotation(slot, "requirement_level")
            require(CURIE.fullmatch(curie) and CURIE.fullmatch(concept),
                    f"{name}/{curie}: unsupported CURIE in labels")
            require(CARDINALITY.fullmatch(cardinality) and
                    requirement in {"Mandatory", "Recommended"},
                    f"{name}/{curie}: unsupported cardinality or requirement")
            target = slot.range if slot.range in classes else None
            if target:
                require(concept == classes[target].class_uri,
                        f"{name}/{curie}: modeled and conceptual range disagree")
            # No FDP fallback: even a class-valued slot mapped to a URI by mistake
            # is inconsistent with its canonical Reference conceptual range.
            elif concept in {item.class_uri for item in classes.values()}:
                raise ValueError(f"{name}/{curie}: modeled class range lost from Reference export")
            props.append(Property(name, curie, target, concept, cardinality, requirement))
    props.sort(key=lambda p: (p.owner, p.curie))
    require(len({(p.owner, p.curie) for p in props}) == len(props),
            "Duplicate class/property pair")
    require(bool(reference.schema.version) and reference.schema.version == source.schema.version,
            "Reference model version mismatch")
    return Model(str(reference.schema.version), result, tuple(props))


def views(model: Model) -> list[View]:
    relationships = tuple(p for p in model.properties if p.target is not None)
    attributes = tuple(p for p in model.properties if p.target is None)
    nodes = tuple(sorted(model.classes))
    result = [View(Path("overview.svg"), nodes, (), relationships),
              View(Path("full.svg"), nodes, attributes, relationships)]
    for focal in nodes:
        edges = tuple(p for p in relationships if focal in (p.owner, p.target))
        neighbours = {focal} | {p.owner for p in edges} | {p.target for p in edges}
        rows = tuple(p for p in attributes if p.owner == focal)
        result.append(View(Path("classes") / f"{focal}.svg",
                           (focal, *sorted(neighbours - {focal})), rows, edges, focal))
    return result


def view_title(model: Model, view: View) -> str:
    label = model.classes[view.focal].curie if view.focal else (
        "Overview" if view.path.stem == "overview" else "Detailed model")
    return f"Health-RI Reference model v{model.version} | {label}"


def plantuml(model: Model, view: View) -> str:
    lines = ["@startuml", "hide circle", "hide empty members",
             "skinparam backgroundColor #FFFFFF", "skinparam defaultFontName DejaVu Sans",
             "skinparam defaultFontSize 14", "skinparam classBorderColor #536779",
             "skinparam ArrowColor #536779", "skinparam ArrowFontColor #253A4A",
             "skinparam ArrowFontSize 12", "skinparam classAttributeFontSize 13",
             "skinparam shadowing false", "skinparam linetype polyline",
             "skinparam nodesep 52", "skinparam ranksep 72",
             "title " + view_title(model, view),
             "caption M = Mandatory, R = Recommended | Multiplicity at target only"]
    if view.path.stem == "overview" and not view.focal:
        lines.append("left to right direction")
    for name in view.nodes:
        item = model.classes[name]
        color = COLORS["focal" if name == view.focal else item.category]
        lines.append(f'class "{item.curie}" as {name} {color} {{')
        lines.extend("  {field} " + p.label for p in view.rows if p.owner == name)
        lines.append("}")
    for p in view.edges:
        lines.append(f'{p.owner} --> "{p.multiplicity}" {p.target} : {p.curie}')
    lines.extend(["legend bottom", "|<#E3EFF9>   | Core |",
                  "|<#F1F4F7>   | Supporting |", "|<#E6F3E9>   | Tabular |"])
    if view.focal:
        lines.append("|<#C8E7EB>   | Selected class |")
    if any(model.classes[n].category == "other" for n in view.nodes):
        lines.append("|<#F4F4F4>   | Other |")
    lines.extend(["endlegend", "@enduml"])
    return "\n".join(lines) + "\n"


def mermaid_edges(view: View) -> list[list[Property]]:
    groups = {}
    for p in view.edges:
        # Mermaid merges self-loops in its class diagram renderer. Group only
        # loops sharing the same endpoint, multiplicity and requirement.
        key = (p.owner, p.target, p.multiplicity,
               None if p.owner == p.target else p.curie)
        groups.setdefault(key, []).append(p)
    return list(groups.values())


def mermaid(model: Model, view: View) -> str:
    title = view_title(model, view) + " | M = Mandatory, R = Recommended"
    direction = "LR" if view.path.stem == "overview" and not view.focal else "TB"
    lines = ["---", 'title: "' + title + '"', "---", "classDiagram", f"    direction {direction}"]
    for name in view.nodes:
        item = model.classes[name]
        lines.append(f'    class {name}["{item.curie}"]')
        rows = [p for p in view.rows if p.owner == name]
        if rows:
            lines.append(f"    class {name} {{")
            lines.extend("        " + p.label for p in rows)
            lines.append("    }")
    for group in mermaid_edges(view):
        p = group[0]
        labels = ", ".join(x.curie.replace(":", "#58;") for x in group)
        lines.append(f'    {p.owner} --> "{p.multiplicity}" {p.target} : {labels}')
    for category, color in COLORS.items():
        lines.append(f"    classDef {category} fill:{color},stroke:#536779,color:#183247")
    for name in view.nodes:
        category = "focal" if name == view.focal else model.classes[name].category
        lines.append(f'    cssClass "{name}" {category}')
    return "\n".join(lines) + "\n"


def mermaid_config() -> dict:
    # Mermaid's rough.js geometry is not repeatable with deterministicIds alone.
    # A nonzero seed controls the geometry as well as deterministic element IDs.
    css = " ".join(
        f".node.{cat} .label-container path {{fill:{color}!important;"
        f"stroke:{'#0D7C8C' if cat == 'focal' else '#536779'}!important;}}"
        for cat, color in COLORS.items()
    )
    return {"theme": "base", "themeVariables": {
        "fontFamily": "DejaVu Sans", "fontSize": "14px",
        "primaryTextColor": "#183247", "lineColor": "#536779",
        "edgeLabelBackground": "#ffffff", "mainBkg": "#ffffff"},
        "themeCSS": css, "deterministicIds": True,
        "deterministicIDSeed": "health-ri-diagrams", "handDrawnSeed": 42,
        "look": "classic", "securityLevel": "strict",
        "class": {"hideEmptyMembersBox": True, "nodeSpacing": 90, "rankSpacing": 120}, "flowchart": {"htmlLabels": False}}


def command(args: list[str], *, cwd: Path | None = None) -> str:
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=False,
                            env={**os.environ, "TZ": "UTC", "LC_ALL": "C.UTF-8"})
    if result.returncode:
        raise ValueError(f"{args[0]} failed ({result.returncode}):\n{result.stdout}\n{result.stderr}")
    return result.stdout.strip() or result.stderr.strip()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def installed_toolchain(jar: Path, mmdc: Path, puppeteer: Path) -> dict:
    cli_root = mmdc.resolve().parent.parent
    cli_version = json.loads((cli_root / "package.json").read_text())["version"]
    engine = next((p / "mermaid/package.json" for p in
                   [cli_root / "node_modules", *[x / "node_modules" for x in cli_root.parents]]
                   if (p / "mermaid/package.json").is_file()), None)
    require(engine is not None, "Cannot identify installed Mermaid engine")
    config = json.loads(puppeteer.read_text())
    browser = config.get("executablePath")
    require(browser and Path(browser).is_file(),
            "Puppeteer configuration must select an explicit local Chromium executable")
    font_file = Path(command(["fc-match", "-f", "%{file}", "DejaVu Sans"]))
    return {"python": platform.python_version(), "linkml": version("linkml"),
            "linkml-runtime": version("linkml-runtime"),
            "java": command(["java", "-version"]).splitlines()[0],
            "plantuml": command(["java", "-jar", str(jar), "-version"]).splitlines()[0].split(" (", 1)[0],
            "plantuml_jar_sha256": sha(jar.read_bytes()),
            "graphviz": command(["dot", "-V"]).splitlines()[0],
            "node": command(["node", "--version"]), "mermaid-cli": cli_version,
            "mermaid": json.loads(engine.read_text())["version"],
            "chromium": command([browser, "--version"]),
            "font": "DejaVu Sans", "font_sha256": sha(font_file.read_bytes())}


def groups(svg, cls: str):
    return [x for x in svg.iter(SVG + "g") if x.get("class") == cls]


def text(element) -> str:
    return " ".join("".join(element.itertext()).split())


def assert_svg(path: Path, model: Model, view: View, renderer: str) -> None:
    """Verify rendered labels and relationship endpoints, not just input syntax."""
    svg = ET.parse(path).getroot()
    require(svg.tag == SVG + "svg" and bool(svg.get("viewBox")),
            f"{path}: missing SVG geometry")
    rows = Counter((p.owner, p.label) for p in view.rows)
    expected_edges = Counter((p.owner, p.target, p.curie, p.multiplicity) for p in view.edges)
    actual_rows, actual_edges = Counter(), Counter()
    if renderer == "plantuml":
        elements = groups(svg, "entity")
        require(Counter(x.get("data-entity") for x in elements) == Counter(view.nodes),
                f"{path}: class coverage differs")
        for x in elements:
            name = x.get("data-entity")
            labels = [text(y) for y in x if y.tag == SVG + "text"]
            require(labels and labels[0] == model.classes[name].curie,
                    f"{path}: class label differs")
            actual_rows.update((name, v) for v in labels[1:])
        for x in groups(svg, "link"):
            owner, target = x.get("data-entity-1"), x.get("data-entity-2")
            labels = [text(y) for y in x if y.tag == SVG + "text"]
            match = [p for p in view.edges if p.owner == owner and p.target == target
                     and p.curie in labels and p.multiplicity in labels]
            require(len(match) == 1, f"{path}: ambiguous or missing relationship labels {labels}")
            p = match[0]
            actual_edges[p.owner, p.target, p.curie, p.multiplicity] += 1
    else:
        nodes = [x for x in svg.iter(SVG + "g") if x.get("class", "").startswith("node default ")]
        require(len(nodes) == len(view.nodes), f"{path}: class count differs")
        seen = []
        for x in nodes:
            label = groups(x, "label-group text")
            member = groups(x, "members-group text")
            require(len(label) == len(member) == 1, f"{path}: malformed class groups")
            names = [name for name in view.nodes if model.classes[name].curie == text(label[0])]
            require(len(names) == 1, f"{path}: unexpected class {text(label[0])}")
            name = names[0]
            seen.append(name)
            actual_rows.update((name, text(y)) for y in member[0])
        require(Counter(seen) == Counter(view.nodes), f"{path}: class coverage differs")
        labels, terminals = groups(svg, "edgeLabel"), groups(svg, "edgeTerminals")
        paths = [x for x in svg.iter(SVG + "path") if x.get("data-edge") == "true"]
        expected = mermaid_edges(view)
        require(len(labels) == len(terminals) == len(paths) == len(expected),
                f"{path}: edge coverage differs")
        # Layout can reorder paths independently of labels. Join by Mermaid's
        # explicit data-id (id_<source>_<target>_<sequence>) instead of path order.
        path_ids = Counter(edge.get("data-id") for edge in paths)
        require(all(edge.get("marker-end") and not edge.get("marker-start")
                    for edge in paths), f"{path}: unexpected Mermaid arrow direction")
        label_ids = Counter()
        for label, terminal in zip(labels, terminals):
            anchor = groups(label, "label")
            require(len(anchor) == 1, f"{path}: missing Mermaid edge label identifier")
            edge_id = anchor[0].get("data-id", "")
            label_ids[edge_id] += 1
            curies = [v.strip() for v in text(label).split(",")]
            card = text(terminal)
            matches = [group for group in expected
                       if re.fullmatch(re.escape(f"id_{group[0].owner}_{group[0].target}_") + r"\d+", edge_id)
                       and [p.curie for p in group] == curies
                       and group[0].multiplicity == card]
            require(len(matches) == 1, f"{path}: incorrect Mermaid edge {edge_id} {curies} {card}")
            for p in matches[0]:
                actual_edges[p.owner, p.target, p.curie, card] += 1
        require(label_ids == path_ids, f"{path}: edge labels do not resolve to drawn paths")
    require(rows == actual_rows, f"{path}: property row mismatch: {rows - actual_rows} / {actual_rows - rows}")
    require(expected_edges == actual_edges, f"{path}: relationship mismatch")


def build(root: Path, output: Path, *, jar: Path, mmdc: Path, puppeteer: Path,
          source_dir: Path | None = None) -> dict:
    """Validate existing SSOT synchronization before any diagram generation."""
    sync_model(root, write=False, include_reference=False)
    model = extract(root)
    all_views = views(model)
    tools = installed_toolchain(jar, mmdc, puppeteer)
    require(not output.exists() or not any(output.iterdir()), "Build output must be empty")
    output.mkdir(parents=True, exist_ok=True)
    records = []
    with tempfile.TemporaryDirectory(prefix="healthri-diagrams-render-") as temp:
        scratch = Path(temp)
        for i, view in enumerate(all_views):
            (scratch / f"view-{i:02}.puml").write_text(plantuml(model, view), encoding="utf-8")
            (scratch / f"view-{i:02}.mmd").write_text(mermaid(model, view), encoding="utf-8")
        command(["java", "-Djava.awt.headless=true", "-jar", str(jar), "-tsvg",
                 *[str(p) for p in sorted(scratch.glob("*.puml"))]])
        markdown = "\n\n".join("```mermaid\n" + p.read_text(encoding="utf-8") + "```"
                               for p in sorted(scratch.glob("*.mmd")))
        (scratch / "batch.md").write_text(markdown, encoding="utf-8")
        config = scratch / "mermaid.json"
        config.write_text(json.dumps(mermaid_config(), sort_keys=True), encoding="utf-8")
        command([str(mmdc), "-i", str(scratch / "batch.md"), "-o", str(scratch / "out.md"),
                 "-c", str(config), "-p", str(puppeteer)])
        for i, view in enumerate(all_views):
            for renderer in RENDERERS:
                rendered = scratch / (f"view-{i:02}.svg" if renderer == "plantuml" else f"out-{i+1}.svg")
                path = output / renderer / view.path
                path.parent.mkdir(parents=True, exist_ok=True)
                payload = rendered.read_bytes()
                if renderer == "mermaid":
                    # Mermaid preserves the CURIE delimiter escape as literal
                    # text in non-HTML SVG labels; restore just that token.
                    payload = payload.replace(b"&amp;#58;", b":")
                path.write_bytes(payload)
                assert_svg(path, model, view, renderer)
                records.append({"path": path.relative_to(output).as_posix(), "renderer": renderer,
                                "size_bytes": len(payload), "sha256": sha(payload),
                                "classes": len(view.nodes), "attribute_rows": len(view.rows),
                                "relationship_labels": len(view.edges)})
                if source_dir is not None:
                    ext = ".puml" if renderer == "plantuml" else ".mmd"
                    p = source_dir / renderer / view.path.with_suffix(ext)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(scratch / f"view-{i:02}{ext}", p)
            print(f"{view.path}: {len(view.nodes)} classes / {len(view.rows)} rows / {len(view.edges)} relationship labels; both passed")
    manifest = {"manifest_schema_version": "1.0.0", "model_version": model.version,
                "reference": {"path": REFERENCE.as_posix(), "sha256": sha((root / REFERENCE).read_bytes())},
                "toolchain": tools, "generated_artifacts": sorted(records, key=lambda x: x["path"])}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                          encoding="utf-8")
    return manifest


def sync_diagrams(root: Path, *, write: bool, output: Path, jar: Path,
                  mmdc: Path, puppeteer: Path, source_dir: Path | None = None) -> None:
    with tempfile.TemporaryDirectory(prefix="healthri-diagram-sync-") as temp:
        expected = Path(temp) / "build"
        manifest = build(root, expected, jar=jar, mmdc=mmdc, puppeteer=puppeteer, source_dir=source_dir)
        targets = {Path(r["path"]) for r in manifest["generated_artifacts"]} | {Path("manifest.json")}
        actual = {p.relative_to(output) for p in output.rglob("*")
                  if p.is_file() and (p.suffix == ".svg" or p.name == "manifest.json")}
        stale = sorted(actual - targets)
        require(not stale, f"Unexpected diagram artifacts; remove explicitly: {stale}")
        if write:
            for rel in sorted(targets):
                dest = output / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(expected / rel, dest)
        drift = [str(rel) for rel in sorted(targets)
                 if not (output / rel).is_file() or (output / rel).read_bytes() != (expected / rel).read_bytes()]
        if drift:
            # Report enough of the first differing SVG to diagnose renderer
            # environment drift while retaining strict byte-for-byte checks.
            print("Regenerated toolchain: " + json.dumps(manifest["toolchain"], sort_keys=True), file=sys.stderr)
            for renderer in RENDERERS:
                sample = next((rel for rel in drift if rel.startswith(renderer + "/")
                               and (output / rel).is_file()), None)
                if sample:
                    before = (output / sample).read_bytes()
                    after = (expected / sample).read_bytes()
                    i = next((i for i, (a, b) in enumerate(zip(before, after)) if a != b), min(len(before), len(after)))
                    print(f"First difference in {sample} at byte {i}; sizes {len(before)}/{len(after)}", file=sys.stderr)
                    print(f"Committed: {before[max(0, i-60):i+180]!r}", file=sys.stderr)
                    print(f"Generated: {after[max(0, i-60):i+180]!r}", file=sys.stderr)
        require(not drift, "Diagram artifact drift: " + ", ".join(drift))
        print(f"{'Wrote and verified' if write else 'Verified'} {len(targets)-1} SVG files + manifest byte-for-byte.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, help="Override dist/diagrams; relative to root")
    parser.add_argument("--plantuml-jar", type=Path, required=True)
    parser.add_argument("--mmdc", type=Path, required=True)
    parser.add_argument("--puppeteer-config", type=Path, required=True)
    parser.add_argument("--source-dir", type=Path, help="Optional review-only renderer input sources")
    args = parser.parse_args()
    root = args.root.resolve()
    output = (root / (args.output_dir or DESTINATION)).resolve()
    try:
        sync_diagrams(root, write=args.write, output=output, jar=args.plantuml_jar.resolve(),
                      mmdc=args.mmdc.absolute(), puppeteer=args.puppeteer_config.resolve(),
                      source_dir=args.source_dir.resolve() if args.source_dir else None)
    except (ValueError, OSError, ET.ParseError) as exc:
        print(f"Diagram synchronization failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
