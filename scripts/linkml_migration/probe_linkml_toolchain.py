#!/usr/bin/env python3
"""Step 1B qualification of a synthetic LinkML model; never generates Health-RI YAML.

Run under the isolated qualified Python 3.12 environment. The script creates
all synthetic schemas/data in TemporaryDirectory and writes only the requested
JSON report (or stdout). --pytest-log and --freeze-log can supply evidence
captured before introducing this script in the baseline checkout.
"""
from __future__ import annotations

import argparse
import copy
import importlib.metadata as md
import inspect
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import tomllib
from collections import Counter

import yaml
from linkml.generators.shaclgen import ShaclGenerator
from linkml_runtime.dumpers import yaml_dumper
from linkml_runtime.linkml_model.meta import Annotation, SlotDefinition
from linkml_runtime.utils.schemaview import SchemaView
from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import RDF, RDFS, SH, XSD

PIN = "bbcf86373e4162698d6a8d4bee825c0a98921c83"
PREFIXES = {"linkml": "https://w3id.org/linkml/", "probe": "http://data.health-ri.nl/core/p2/",
            "dcat": "http://www.w3.org/ns/dcat#", "dct": "http://purl.org/dc/terms/",
            "foaf": "http://xmlns.com/foaf/0.1/", "rdfs": str(RDFS), "rdf": str(RDF),
            "xsd": str(XSD), "dash": "http://datashapes.org/dash#", "sh": str(SH),
            "ex": "https://example.org/probe/"}
EX = Namespace(PREFIXES['ex'])
DASH = Namespace(PREFIXES['dash'])
HS = Namespace(PREFIXES['probe'])
DCAT = Namespace(PREFIXES['dcat'])
FOAF = Namespace(PREFIXES['foaf'])


def slot(name, **kwargs):
    return {"slot_uri": f"ex:{name}", **kwargs}


def synthetic_schema():
    """One invented subject class and two synthetic nested test classes."""
    attrs = {
        'required_single': slot('requiredSingle', range='string', required=True),
        'optional_single': slot('optionalSingle', range='string', required=False),
        'recommended_single': slot('recommendedSingle', range='string', recommended=True),
        'optional_many': slot('optionalMany', range='string', multivalued=True, required=False),
        'required_many': slot('requiredMany', range='string', multivalued=True, required=True),
        'bounded_many': slot('boundedMany', range='string', multivalued=True, minimum_cardinality=2, maximum_cardinality=4),
        'zero_min': slot('zeroMin', range='string', multivalued=True, minimum_cardinality=0, maximum_cardinality=1),
        'exact_one': slot('exactOne', range='string', exact_cardinality=1),
        'nested_true': slot('nestedTrue', range='ProbeChild', inlined=True),
        'nested_false': slot('nestedFalse', range='ProbeChild', inlined=False),
        'nested_list': slot('nestedList', range='ProbeChild', multivalued=True, inlined=True, inlined_as_list=True),
        'anonymous_nested': slot('anonymousNested', range='AnonymousChild', inlined=True),
        'uri_value': slot('uriValue', range='uri'),
        'curie_value': slot('curieValue', range='uriorcurie'),
        'plain_literal': slot('plainLiteral', range='string', title='Plain text', description='Synthetic plain text description.'),
        'rdf_literal': slot('rdfLiteral', range='rdf_literal'),
        'language_literal': slot('languageLiteral', range='rdf_literal', multivalued=True, list_elements_unique=True, in_language='en', title='Language text'),
        'vocab_enum': slot('vocabEnum', range='AccessRights'),
        'string_enum': slot('stringEnum', range='StringChoices'),
        'regex_value': slot('regexValue', range='uri', pattern=r'^https://example\.org/[0-9]+$'),
        'default_ifabsent': slot('defaultIfabsent', range='uri', ifabsent='uri(https://example.org/probe/default)'),
        'equals_value': slot('equalsValue', range='string', equals_string='fixed'),
        'annotation_value': slot('annotationValue', range='rdf_literal', multivalued=True,
                                 annotations={'dash:viewer':'dash:LabelViewer','dash:editor':'dash:URIEditor',
                                              'sh:uniqueLang':True,'sh:defaultValue':'ex:default'}),
        'default_annotation': slot('defaultAnnotation', range='uri', annotations={'sh:defaultValue':'ex:default'}),
        'datetime_value': slot('datetimeValue', range='datetime'),
        'nonnegative_value': slot('nonnegativeValue', range='nonnegative_integer'),
        'duration_value': slot('durationValue', range='xml_duration'),
        'hexbinary_value': slot('hexbinaryValue', range='hex_binary'),
    }
    return {'id':'https://example.org/probe/schema','name':'synthetic_probe',
            'description':'Synthetic schema only, not a Health-RI schema.',
            'prefixes':PREFIXES,'default_prefix':'probe','default_range':'string','imports':['linkml:types'],
            'types':{'rdf_literal':{'uri':'rdfs:Literal','base':'str','description':'Synthetic literal range'},
                     'nonnegative_integer':{'uri':'xsd:nonNegativeInteger','base':'int'},
                     'xml_duration':{'uri':'xsd:duration','base':'str'},
                     'hex_binary':{'uri':'xsd:hexBinary','base':'str'}},
            'enums':{'AccessRights':{'permissible_values':{x:{'meaning':f'http://publications.europa.eu/resource/authority/access-right/{x}'} for x in ('PUBLIC','RESTRICTED','NON_PUBLIC')}},
                     'StringChoices':{'permissible_values':{'alpha':{},'beta':{}}}},
            'classes':{'Dataset':{'class_uri':'dcat:Dataset','title':'Synthetic dataset','description':'Synthetic class for probe.','attributes':attrs},
                       'ProbeChild':{'class_uri':'foaf:Agent','attributes':{'id':slot('id',range='uri',identifier=True),'label':slot('childLabel',range='string')}},
                       'AnonymousChild':{'class_uri':'ex:AnonymousChild','attributes':{'text':slot('anonText',range='string')}}}}


def version(package):
    try:
        return md.version(package)
    except md.PackageNotFoundError:
        return None


def run(cwd, executable, *args):
    path = Path(sys.executable).parent / executable
    cmd = [str(path), *map(str,args)]
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=180, check=False)
    return {'command': [executable,*map(str,args)],'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}


def write_yaml(path, obj):
    path.write_text(yaml.safe_dump(obj, sort_keys=False, allow_unicode=True), encoding='utf-8')


def term(t, g):
    if isinstance(t, URIRef):
        return {'kind':'IRI','value':str(t),'n3':t.n3()}
    if isinstance(t, Literal):
        return {'kind':'literal','value':str(t),'datatype':str(t.datatype) if t.datatype else None,'language':t.language,'n3':t.n3()}
    if isinstance(t, BNode):
        # Never use parser-generated blank node identifiers as comparison keys.
        if g.value(t, RDF.first) is not None:
            return {'kind':'RDF list','members':[term(x,g) for x in g.items(t)]}
        return {'kind':'blank node'}
    return {'kind':type(t).__name__,'value':str(t)}


def props(g):
    result = []
    for node in sorted(set(g.subjects(RDF.type,SH.NodeShape)),key=str):
        for p in g.objects(node,SH.property):
            paths=list(g.objects(p,SH.path))
            result.append({'parent':str(node),'shape_kind':'blank node' if isinstance(p,BNode) else 'IRI',
                           'property_uri':str(p) if isinstance(p,URIRef) else None,
                           'path':[term(x,g) for x in paths],
                           'predicates':{str(k):sorted([term(o,g) for o in g.objects(p,k)],key=lambda x:json.dumps(x,sort_keys=True)) for k in sorted(set(g.predicates(p,None)),key=str)}})
    return sorted(result,key=lambda r:(r['parent'],str(r['path'])))


def graph_info(g):
    node_shapes=set(g.subjects(RDF.type,SH.NodeShape))
    property_shapes={p for n in node_shapes for p in g.objects(n,SH.property)}|set(g.subjects(RDF.type,SH.PropertyShape))
    shape_subjects=node_shapes|property_shapes
    def summarize(subjects):
        return dict(sorted(Counter(str(p) for s,p,o in g if s in subjects).items()))
    nodes=[]
    for n in sorted(node_shapes,key=str):
        d={str(p):sorted([term(o,g) for o in g.objects(n,p)],key=lambda x:json.dumps(x,sort_keys=True)) for p in sorted(set(g.predicates(n,None)),key=str) if p!=SH.property}
        nodes.append({'uri':str(n),'predicates':d,'property_count':len(list(g.objects(n,SH.property)))})
    return {'triple_count':len(g),'nodes':nodes,'properties':props(g),
            'shape_predicates':summarize(shape_subjects),
            'all_predicates':dict(sorted(Counter(str(p) for s,p,o in g).items())),
            'rdf_type_objects':sorted({str(o) for o in g.objects(None,RDF.type)}),
            'propertyshape_explicit_type_count':len(set(g.subjects(RDF.type,SH.PropertyShape))),
            'non_iri_predicates':sorted({p.n3() for s,p,o in g if not isinstance(p,URIRef)})}


def gen(cwd, filename, args):
    r=run(cwd,'gen-shacl',*args,filename)
    if r['exit_code']!=0:
        return r,None
    try:
        g=Graph().parse(data=r['stdout'],format='turtle')
        r['graph']=graph_info(g)
        return r,g
    except Exception as e:
        r['parse_error']=f'{type(e).__name__}: {e}'
        return r,None


def result_value(g,path,predicate):
    p=next(g.subjects(SH.path,path))
    return [term(o,g) for o in g.objects(p,predicate)]


def validate_graph(data,shape_graph):
    try:
        ok,report_graph,report_text=validate(data,shacl_graph=shape_graph,advanced=False,inference='none')
        return {'conforms':bool(ok),'report_text':report_text,
                'results':[{'component':str(report_graph.value(r,SH.sourceConstraintComponent)),
                            'path':str(report_graph.value(r,SH.resultPath)),
                            'severity':str(report_graph.value(r,SH.resultSeverity)),
                            'message':[str(m) for m in report_graph.objects(r,SH.resultMessage)]}
                           for r in report_graph.subjects(RDF.type,SH.ValidationResult)]}
    except Exception as exc:
        return {'conforms':None,'error':f'{type(exc).__name__}: {exc}'}


def isolate_property(g,path):
    """Preserve the exact emitted property constraints and list-support triples.
    Remove unrelated property constraints so a value test isolates this one field.
    """
    ps=next(g.subjects(SH.path,path)); sg=Graph(); node=HS.IsolatedShape
    sg.add((node,RDF.type,SH.NodeShape));sg.add((node,SH.targetClass,DCAT.Dataset));sg.add((node,SH.property,ps))
    def add_subject(s,seen):
        if s in seen:return
        seen.add(s)
        for p,o in g.predicate_objects(s):
            sg.add((s,p,o))
            if isinstance(o,BNode):add_subject(o,seen)
    add_subject(ps,set());return sg


def check_values(g,path,values):
    data=Graph();data.add((EX.instance,RDF.type,DCAT.Dataset))
    for o in values:data.add((EX.instance,path,o))
    return {'values':[term(v,data) for v in values],**validate_graph(data,isolate_property(g,path))}


def composition(cwd):
    """Five local, acyclic, synthetic modules plus the standard linkml:types import."""
    def module(name, imports=(), **kw):
        return {'id':f'https://example.org/probe/modules/{name}','name':name,
                'description':f'Synthetic qualification module {name}.','prefixes':PREFIXES,
                'default_prefix':'probe','default_range':'string','imports':list(imports),**kw}
    modules={
        'types':module('probe_types',['linkml:types'],types={'sample_text':{'typeof':'string','description':'Synthetic text type.'}}),
        'vocab':module('probe_vocab',enums={'SampleEnum':{'description':'Sample controlled values.','permissible_values':{'alpha':{'description':'Alpha.'},'beta':{'description':'Beta.'}}}}),
        'slots':module('probe_slots',['./types','./vocab'],slots={
            'relaxed':slot('relaxed',range='sample_text',required=True,description='Slot to relax.',title='Relaxed'),
            'strengthened':slot('strengthened',range='string',required=False,description='Slot to strengthen.',title='Strengthened'),
            'updated':slot('updated',range='sample_text',description='Slot to change range and annotation.',title='Updated',annotations={'dash:editor':'dash:TextFieldEditor'})}),
        'classes':module('probe_classes',['./slots'],classes={'SampleRecord':{'class_uri':'ex:SampleRecord','description':'Synthetic sample record.','title':'Sample record','tree_root':True,'slots':['relaxed','strengthened','updated']}}),
        'root':module('probe_root',['./classes','./vocab']),
    }
    for k,m in modules.items():write_yaml(cwd/f'{k}.yaml',m)
    def view_snapshot(v):
        return {name: {key: yaml.safe_load(yaml_dumper.dumps(v.induced_slot(name, 'SampleRecord'))).get(key)
                       for key in ('required', 'range', 'annotations')}
                for name in ('relaxed', 'strengthened', 'updated')}
    v=SchemaView(str(cwd/'root.yaml'))
    before=view_snapshot(v);closure=v.imports_closure();
    v.merge_imports()
    v.get_slot('relaxed').required=False
    v.get_slot('strengthened').required=True
    v.get_slot('updated').range='uri'
    v.get_slot('updated').annotations={'dash:editor':Annotation(tag='dash:editor',value='dash:URIEditor')}
    v.set_modified()
    after=view_snapshot(v)
    consolidated=yaml_dumper.dumps(v.schema)
    (cwd/'consolidated.yaml').write_text(consolidated,encoding='utf-8')
    reloaded=SchemaView(str(cwd/'consolidated.yaml'));roundtrip=view_snapshot(reloaded)
    # CLI validate without -s is metamodel validation; with -s is instance validation.
    write_yaml(cwd/'valid.yaml',{'strengthened':'present','updated':'https://example.org/probe/resource'})
    write_yaml(cwd/'invalid.yaml',{'relaxed':'optional now'})
    result={'modules':{k:yaml.safe_dump(m,sort_keys=False) for k,m in modules.items()},'imports_closure':closure,
            'before':before,'after':after,'roundtrip':roundtrip,'roundtrip_matches':after==roundtrip,
            'consolidated_imports':list(reloaded.schema.imports),'consolidated_yaml':consolidated,
            'metamodel_validation_original':run(cwd,'linkml','validate','root.yaml'),
            'metamodel_validation_consolidated':run(cwd,'linkml','validate','consolidated.yaml'),
            'lint_consolidated':run(cwd,'linkml','lint','--format','json','consolidated.yaml'),
            'valid_instance':run(cwd,'linkml','validate','--schema','consolidated.yaml','--target-class','SampleRecord','valid.yaml'),
            'invalid_instance':run(cwd,'linkml','validate','--schema','consolidated.yaml','--target-class','SampleRecord','invalid.yaml')}
    # Preserve the initial lint warning as evidence, then normalize two prefix
    # aliases only. The namespace IRIs and all constraints remain unchanged.
    lint_ready = re.sub(r'(?<![A-Za-z0-9_])ex:', 'sample:', consolidated)
    lint_ready = re.sub(r'(?<![A-Za-z0-9_])dct:', 'dcterms:', lint_ready)
    lint_ready = re.sub(r'(?m)^([ \t]*prefix_prefix: )ex$', r'\1sample', lint_ready)
    lint_ready = re.sub(r'(?m)^([ \t]*prefix_prefix: )dct$', r'\1dcterms', lint_ready)
    (cwd/'lint_ready.yaml').write_text(lint_ready, encoding='utf-8')
    result['lint_ready_yaml']=lint_ready
    result['lint_normalized']=run(cwd,'linkml','lint','--format','json','lint_ready.yaml')
    result['metamodel_validation_normalized']=run(cwd,'linkml','validate','lint_ready.yaml')
    opts=['--non-closed','--use-native-names','--suffix','Shape','--default-language','en','--include-annotations','--no-emit-rules']
    result['gen_consolidated'],original_graph=gen(cwd,'consolidated.yaml',opts)
    result['gen_normalized'],normalized_graph=gen(cwd,'lint_ready.yaml',opts)
    result['normalized_graph_isomorphic']=bool(original_graph is not None and normalized_graph is not None and isomorphic(original_graph, normalized_graph))
    result['gen_imports'],_=gen(cwd,'root.yaml',['--non-closed','--use-native-names','--suffix','Shape'])
    result['gen_exclude_imports'],_=gen(cwd,'root.yaml',['--non-closed','--use-native-names','--suffix','Shape','--exclude-imports'])
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);parser.add_argument('--output',type=Path)
    parser.add_argument('--pytest-log',type=Path);parser.add_argument('--freeze-log',type=Path);parser.add_argument('--install-log',type=Path)
    parser.add_argument('--hatch-version',default=None);parser.add_argument('--hatchling-version',default=None)
    args=parser.parse_args();repo=args.repo.resolve()
    # Read actual committed predicates, not a hand-maintained estimate.
    baseline=Graph()
    for p in sorted((repo/'Formalisation(shacl)/Core/PiecesShape').glob('*.ttl')):baseline.parse(p,format='turtle')
    b=graph_info(baseline);baseline_pred=set(b['shape_predicates'])
    assert len(baseline_pred)==18 and len(b['nodes'])==19 and len(b['properties'])==165
    results={'baseline_commit':PIN,'repository_requirements':tomllib.loads((repo/'pyproject.toml').read_text())['project'],
             'ci_yaml':(repo/'.github/workflows/ci.yml').read_text(),'python':platform.python_version(),
             'python_full':sys.version,'bundled_linkml_model_import':SlotDefinition.__module__,'versions':{n:version(n) for n in ('linkml','linkml-runtime','linkml-model','rdflib','pyshacl','pytest','pyyaml','click','openpyxl','hatch','hatchling')},
             'hatch_bootstrap':{'hatch':args.hatch_version,'hatchling':args.hatchling_version},
             'baseline_shape_predicate_counts':b['shape_predicates'],'baseline_all_predicate_counts':b['all_predicates'],
             'baseline_counts':{'nodes':len(b['nodes']),'properties':len(b['properties'])},
             'pytest_log':args.pytest_log.read_text() if args.pytest_log else None,'freeze':args.freeze_log.read_text() if args.freeze_log else None,'install_log':args.install_log.read_text() if args.install_log else None,
             'probe_1':{'ShaclGenerator_signature':str(inspect.signature(ShaclGenerator)),
                        'constructor_parameters':list(inspect.signature(ShaclGenerator).parameters),
                        'native_language_related_slot_fields':[x for x in SlotDefinition.__dataclass_fields__ if 'language' in x or 'unique' in x]}}
    assert results['versions']['linkml']==results['versions']['linkml-runtime']=='1.12.1',results['versions']
    with tempfile.TemporaryDirectory(prefix='healthri-linkml-probe-') as temp:
        cwd=Path(temp);s=synthetic_schema();write_yaml(cwd/'probe.yaml',s)
        bad=copy.deepcopy(s);bad['classes']['Dataset']['attributes']['default_annotation']['annotations']['default']='ex:default';write_yaml(cwd/'bad_annotation.yaml',bad)
        results['synthetic_yaml']=(cwd/'probe.yaml').read_text();results['bad_annotation_yaml']=(cwd/'bad_annotation.yaml').read_text()
        for n,cmd in {'gen_shacl_help':('gen-shacl','--help'),'gen_shacl_version':('gen-shacl','--version'),
                      'validate_help':('linkml','validate','--help'),'lint_help':('linkml','lint','--help'),
                      'diff_stable_attempt':('gen-shacl','--diff-stable','probe.yaml'),'pip_check':('python','-m','pip','check')}.items():
            results['probe_1'][n]=run(cwd,*cmd)
        common=['--non-closed','--suffix','Shape','--no-emit-rules'];native=[*common,'--use-native-names'];lang=['--default-language','en']
        cases={'native_open_plain':('probe.yaml',native), 'native_open_en':('probe.yaml',native+lang),
               'class_uri_open_en':('probe.yaml',common+['--use-class-uri-names']+lang),
               'native_closed_en':('probe.yaml',['--closed','--suffix','Shape','--use-native-names','--no-emit-rules']+lang),
               'native_annotations_en':('probe.yaml',native+lang+['--include-annotations']),
               'native_annotations_plain':('probe.yaml',native+['--include-annotations']),
               'unqualified_annotation':('bad_annotation.yaml',native+lang+['--include-annotations']),
               'default_run':('probe.yaml',[])}
        runs={};graphs={}
        for k,(f,opts) in cases.items():
            runs[k],graphs[k]=gen(cwd,f,opts)
            if graphs[k] is None and k!='unqualified_annotation':raise RuntimeError(f'{k}: {runs[k]}')
        results['cli_runs']=runs
        repeat,rg=gen(cwd,'probe.yaml',native+lang)
        results['probe_1']['repeat_same_bytes']=repeat['stdout']==runs['native_open_en']['stdout']
        results['probe_1']['repeat_graph_isomorphic']=isomorphic(rg,graphs['native_open_en'])
        # Python API parity on same options; raw RDF API and serialized Turtle both recorded.
        generator=ShaclGenerator(str(cwd/'probe.yaml'),closed=False,suffix='Shape',use_class_uri_names=False,default_language='en',emit_rules=False,format='ttl')
        api_ttl=generator.serialize();api_g=Graph().parse(data=api_ttl,format='turtle')
        results['probe_1']['python_api']={'turtle':api_ttl,'graph_isomorphic_cli':isomorphic(api_g,graphs['native_open_en'])}
        open_g=graphs['native_open_en'];closed_g=graphs['native_closed_en'];annot_g=graphs['native_annotations_en']
        data=Graph();data.add((EX.instance,RDF.type,DCAT.Dataset));
        for path,val in [(EX.requiredSingle,'one'),(EX.requiredMany,'one'),(EX.boundedMany,'one'),(EX.boundedMany,'two'),(EX.exactOne,'one')]:data.add((EX.instance,path,Literal(val)))
        known=validate_graph(data,open_g);data.add((EX.instance,EX.unknown,Literal('extra')))
        results['probe_2']={'known_only_open':known,'extra_predicate_data_turtle':data.serialize(format='turtle'),
                            'extra_open':validate_graph(data,open_g),'extra_closed':validate_graph(data,closed_g)}
        # All exact term records for requested slot groups are included per CLI run.
        group_names={
            'probe_4':['requiredSingle','optionalSingle','recommendedSingle','optionalMany','requiredMany','boundedMany','zeroMin','exactOne'],
            'probe_5':['nestedTrue','nestedFalse','nestedList','anonymousNested','uriValue','curieValue'],
            'probe_6':['plainLiteral','rdfLiteral','languageLiteral','datetimeValue','nonnegativeValue','durationValue','hexbinaryValue'],
            'probe_7':['vocabEnum','stringEnum','regexValue','defaultIfabsent','equalsValue','defaultAnnotation'],
            'probe_8':['annotationValue','defaultAnnotation']}
        results['probe_3']={k:runs[k]['graph']['nodes'] for k in ['native_open_plain','native_open_en','class_uri_open_en']}
        for k,names in group_names.items():
            relevant=['native_open_plain','native_open_en','class_uri_open_en','native_annotations_en','native_annotations_plain'] if k in ('probe_3','probe_5','probe_6','probe_7','probe_8') else ['native_open_en']
            results[k]={case:[p for p in runs[case]['graph']['properties'] if p['path'] and p['path'][0]['value'] in [str(EX[n]) for n in names]] for case in relevant}
        results['probe_6']['literal_validation']={
            'plain_string_with_string':check_values(open_g,EX.plainLiteral,[Literal('hello')]),
            'lang_string_with_string':check_values(open_g,EX.plainLiteral,[Literal('hello',lang='en')]),
            'plain_string_with_rdfs_literal':check_values(open_g,EX.rdfLiteral,[Literal('hello')]),
            'lang_string_with_rdfs_literal':check_values(open_g,EX.rdfLiteral,[Literal('hello',lang='en')]),
            'integer_with_rdfs_literal':check_values(open_g,EX.rdfLiteral,[Literal(3)]),
            'duplicate_language_no_annotation':check_values(open_g,EX.languageLiteral,[Literal('one',lang='en'),Literal('two',lang='en')]),
            'duplicate_language_annotation':check_values(annot_g,EX.annotationValue,[Literal('one',lang='en'),Literal('two',lang='en')])}
        results['probe_7']['enum_value_validation']={
            'enum_iri':check_values(open_g,EX.vocabEnum,[URIRef('http://publications.europa.eu/resource/authority/access-right/PUBLIC')]),
            'enum_literal':check_values(open_g,EX.vocabEnum,[Literal('PUBLIC')]),
            'enum_iri_string_literal':check_values(open_g,EX.vocabEnum,[Literal('http://publications.europa.eu/resource/authority/access-right/PUBLIC')])}
        results['probe_8']['predicate_diff']={}
        for k,r in runs.items():
            if 'graph' not in r:continue
            p=set(r['graph']['shape_predicates']);results['probe_8']['predicate_diff'][k]={'absent_from_baseline':sorted(p-baseline_pred),'missing_from_generated_shape_subjects':sorted(baseline_pred-p),'non_iri_predicates':r['graph']['non_iri_predicates'],'all_graph_predicates_not_in_baseline_graph':sorted(set(r['graph']['all_predicates'])-set(b['all_predicates']))}
        results['probe_9']=composition(cwd)
        # Add composition outputs to the observed predicate comparison as well.
        for k in ('gen_consolidated','gen_normalized','gen_imports','gen_exclude_imports'):
            r=results['probe_9'][k]
            if 'graph' in r:
                p=set(r['graph']['shape_predicates']);results['probe_8']['predicate_diff'][k]={'absent_from_baseline':sorted(p-baseline_pred),'missing_from_generated_shape_subjects':sorted(baseline_pred-p),'non_iri_predicates':r['graph']['non_iri_predicates'],'all_graph_predicates_not_in_baseline_graph':sorted(set(r['graph']['all_predicates'])-set(b['all_predicates']))}
    # Exact machine-readable evidence; raw Turtle stdout is unchanged, and graph term
    # records avoid reliance on random parser-assigned blank node identifiers.
    serialized=json.dumps(results,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n'
    if args.output:args.output.write_text(serialized,encoding='utf-8')
    else:print(serialized,end='')


if __name__=='__main__':main()
