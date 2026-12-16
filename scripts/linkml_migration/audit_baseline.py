#!/usr/bin/env python3
"""Read-only baseline audit, writing only new audit JSON/Markdown in the metadata checkout.

Usage: python scripts/linkml_migration/audit_baseline.py --automation ../automation
       --documentation ../documentation --pytest-log ../baseline-pytest.txt
       --pr-snapshot ../pr-snapshot.json
All source checkouts must be at the frozen commits. No generation or workbook saving.
"""
import argparse
import ast
import hashlib
import importlib.metadata
import json
import platform
import re
import subprocess
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

import openpyxl
import yaml
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.compare import graph_diff, isomorphic
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SH, XSD

BASE = 'a0643906a3f6f234d0fad6f39b44069b6edce91c'
AUTO = 'cb5ee7ee9d05b123215564d0728cf345905968a7'
DOC = '06c4e204623a8ffb096f3585804319017bf14097'
CORE = Path('Formalisation(shacl)/Core')
OUT = Path('Documents/linkml-migration')
DASH = Namespace('http://datashapes.org/dash#')


def git(repo, *args, binary=False):
    out = subprocess.check_output(['git', '-C', str(repo), *args])
    return out if binary else out.decode().strip()


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')


def artifact(repo, ref, path):
    sha = git(repo, 'rev-parse', f'{ref}:{path}')
    blob = git(repo, 'cat-file', 'blob', sha, binary=True)
    return {'path': str(path), 'commit_sha': git(repo, 'rev-parse', f'{ref}^{{commit}}'),
            'git_blob_sha': sha, 'size_bytes': len(blob), 'sha256': hashlib.sha256(blob).hexdigest()}


def manifest(root, automation, documentation):
    tag = 'v2.1.0'
    files = [Path('Documents') / n for n in ('Health-RI_v2.1.0.xlsx', 'Health-RI_v2.1.0-for-FDP.xlsx', 'Controlled_Vocabularies_Instructions.xlsx')]
    for d in [Path('Documents/modelling-rationale'), CORE/'PiecesShape', CORE/'FairDataPointShape', CORE/'SHACL_pipeline_templates', Path('tests')]:
        files += [Path(p) for p in git(root, 'ls-tree', '-r', '--name-only', BASE, '--', str(d)).splitlines() if p]
    files += [CORE/'ValidationShape/HRI-Datamodel-shapes.ttl', CORE/'Properties.yaml', Path('pyproject.toml'), Path('.github/workflows/ci.yml')]
    records = []
    tag_paths = set(git(root, 'ls-tree', '-r', '--name-only', tag).splitlines())
    for path in sorted(set(files)):
        a = artifact(root, BASE, path)
        t = artifact(root, tag, path) if str(path) in tag_paths else None
        a.update(tag_artifact=t, blob_matches_v2_1_0=(a['git_blob_sha'] == t['git_blob_sha']) if t else None)
        records.append(a)
    autos = {}
    for ref in (AUTO, 'v1.0.0'):
        paths = git(automation, 'ls-tree', '-r', '--name-only', ref).splitlines()
        vocab = [p for p in paths if p.endswith('/vocab_mappings.py')]
        autos[ref] = {'commit_sha': git(automation, 'rev-parse', f'{ref}^{{commit}}'),
                      'artifacts': [artifact(automation,ref,p) for p in ['action.yml', *vocab]],
                      'vocab_mapping_paths': vocab}
    return {'metadata':{'repository':'Health-RI/health-ri-metadata','develop_commit':BASE,
                        'v2.1.0_commit':git(root,'rev-parse',tag+'^{commit}'), 'artifacts':records},
            'automation':{'repository':'Health-RI/metadata-automation','main_commit':AUTO,'refs':autos},
            'documentation':{'repository':'Health-RI/metadata-documentation','main_commit':DOC,
                             'artifact':artifact(documentation,DOC,'src/excel/HealthRI_v2.1.0.xlsx')},
            'counts':{'pieces_ttl':sum(p.parent==CORE/'PiecesShape' and p.suffix=='.ttl' for p in files),
                      'fdp_ttl':sum(p.parent==CORE/'FairDataPointShape' and p.suffix=='.ttl' for p in files),
                      'combined_ttl':1,'templates_xlsx':sum(p.parent==CORE/'SHACL_pipeline_templates' and p.suffix=='.xlsx' for p in files)}}


def hyperlink(c):
    h = c.hyperlink
    return {k:getattr(h,k) for k in ('target','location','display','tooltip') if getattr(h,k) is not None} if h else None


def cell(c):
    d = {'cell':c.coordinate,'value':c.value,'data_type':c.data_type}
    if c.hyperlink: d['hyperlink']=hyperlink(c)
    if c.comment: d['comment']={'author':c.comment.author,'text':c.comment.text}
    return d


def ooxml(path):
    """Preserve XML text and links from drawing parts, including shapes openpyxl cannot read."""
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        parts={}
        for n in names:
            if ('drawing' in n.lower() or 'comment' in n.lower() or n.startswith('xl/media/') or
                n.startswith('xl/worksheets/_rels/') or n in ('xl/workbook.xml','xl/_rels/workbook.xml.rels')):
                b=z.read(n); rec={'size_bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
                if n.endswith(('.xml','.rels','.vml')):
                    rec['xml']=b.decode('utf-8-sig')
                    tree=ET.fromstring(b)
                    rec['text_runs']=[e.text for e in tree.iter() if e.tag.rsplit('}',1)[-1] in ('t','text') and e.text]
                    rec['relationships']=[dict(e.attrib) for e in tree if e.tag.rsplit('}',1)[-1]=='Relationship']
                parts[n]=rec
        # map worksheet files to sheet names and drawing references through workbook relationships
        ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
        rels={r['Id']:r['Target'] for r in parts['xl/_rels/workbook.xml.rels']['relationships']}
        sheets={}
        for s in ET.fromstring(z.read('xl/workbook.xml')).findall('m:sheets/m:sheet',ns):
            target=rels[s.attrib['{'+ns['r']+'}id']]; target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            tree=ET.fromstring(z.read(target))
            refs=[{'element':e.tag.rsplit('}',1)[-1],**e.attrib} for e in tree if e.tag.rsplit('}',1)[-1] in ('drawing','legacyDrawing','legacyDrawingHF')]
            sheets[s.attrib['name']]={'worksheet_part':target,'drawing_refs':refs,'relationship_part':str(Path(target).parent/'_rels'/(Path(target).name+'.rels'))}
        return {'parts':parts,'sheet_drawing_references':sheets}


def inventory(path):
    w=openpyxl.load_workbook(path)
    classes=[r[0] for r in list(w['classes'].values)[1:]] if 'classes' in w else []
    sheets={}
    for s in w:
        headers=[c.value for c in s[1]]
        cells=[cell(c) for row in s for c in row if c.value is not None or c.hyperlink or c.comment]
        property_rows=[i for i in range(2,s.max_row+1) if s.cell(i,3).value is not None] if s.title in classes else []
        example_cols=[i for i,h in enumerate(headers,1) if isinstance(h,str) and (h.startswith('Value') or h.startswith('Add more columns'))]
        sheets[s.title]={'max_row':s.max_row,'max_column':s.max_column,'nonempty_rows_including_header':sum(any(c.value is not None for c in r) for r in s),
                         'columns':[{'index':i,'header':h,'nonempty_including_header':sum(s.cell(r,i).value is not None for r in range(1,s.max_row+1)),
                                     'nonempty_data':sum(s.cell(r,i).value is not None for r in range(2,s.max_row+1))} for i,h in enumerate(headers,1)],
                         'merged_ranges':[str(r) for r in s.merged_cells.ranges], 'property_rows':property_rows,
                         'non_property_content_rows':[i for i in range(2,s.max_row+1) if i not in property_rows and any(c.value is not None or c.hyperlink for c in s[i])] if s.title in classes else [],
                         'example_instance_columns':example_cols,
                         'example_instance_cells':[c for c in cells if s.title in classes and s[c['cell']].column in example_cols and s[c['cell']].row>1],
                         'hyperlink_count':sum('hyperlink' in c for c in cells),'comment_count':sum('comment' in c for c in cells),'nonempty_cells':cells}
    expected=[c['header'] for c in sheets['Resource']['columns'] if c['header'] and not c['header'].startswith('Value')] if classes else []
    header_audit={}
    for s in classes:
        h=[c['header'] for c in sheets[s]['columns'] if c['header'] is not None]
        header_audit[s]={'missing_common_headers':[x for x in expected if x not in h],
                         'additional_headers':[x for x in h if x not in expected], 'trailing_or_leading_whitespace':[x for x in h if isinstance(x,str) and x!=x.strip()],
                         'unnamed_columns':[c['index'] for c in sheets[s]['columns'] if c['header'] is None],
                         'duplicate_headers':[x for x,n in Counter(h).items() if n>1]}
    return w, {'sheet_names':w.sheetnames,'classes':classes,'sheets':sheets,'header_audit':header_audit,'ooxml':ooxml(path)}


def workbook_diff(ref, fdp):
    diffs=[]
    for s in dict.fromkeys(ref.sheetnames+fdp.sheetnames):
        if s not in ref or s not in fdp:
            diffs.append({'sheet':s,'kind':'sheet_presence','reference':s in ref,'fdp':s in fdp}); continue
        a,b=ref[s],fdp[s]
        for i in range(1,max(a.max_row,b.max_row)+1):
            for j in range(1,max(a.max_column,b.max_column)+1):
                x,y=a.cell(i,j),b.cell(i,j)
                for kind,old,new in [('value',x.value,y.value),('hyperlink',hyperlink(x),hyperlink(y))]:
                    if old!=new or (kind=='value' and type(old)!=type(new)):
                        diffs.append({'sheet':s,'cell':x.coordinate,'row':i,'column':j,'header':a.cell(1,j).value,'property':a.cell(i,3).value if i>1 else None,'kind':kind,'reference':old,'fdp':new})
    return diffs


def md(v):
    if v is None or v==[]: return '—'
    if isinstance(v,(dict,list)): v=json.dumps(v,ensure_ascii=False,default=str)
    return str(v).replace('\\','\\\\').replace('|','\\|').replace('\n','<br>').replace('\r','')


def table(headers, rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |',*['| '+' | '.join(md(v) for v in row)+' |' for row in rows]])


def read_mappings(path):
    # Parse the pinned Python source without executing it or importing automation.
    tree=ast.parse(path.read_text())
    for n in tree.body:
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='VOCAB_MAPPINGS' for t in n.targets):
            def val(x):
                if isinstance(x,ast.BinOp) and isinstance(x.op,ast.Add): return val(x.left)+val(x.right)
                if isinstance(x,ast.Dict): return {val(k):val(v) for k,v in zip(x.keys,x.values)}
                return ast.literal_eval(x)
            return val(n.value)
    raise ValueError('VOCAB_MAPPINGS not found')


def mapped(vocab, link, mappings):
    normal=lambda v:re.sub(r'^https?://','',v.strip()).rstrip('/')
    lookup={normal(k):k for k in mappings}
    for source in (link,vocab):
        if isinstance(source,str):
            for url in [source,*[u.rstrip('.,;:)]}') for u in re.findall(r'https?://[^\s<>\"\']+',source)]]:
                if normal(url) in lookup:
                    k=lookup[normal(url)];return {'url':k,**mappings[k]}
    return None


def strip_headers(g):
    result=Graph(); result+=g
    for h in list(result.subjects(RDF.type,OWL.Ontology)):
        result.remove((h,RDF.type,OWL.Ontology))
        for p in (RDFS.label,RDFS.comment,DCTERMS.description,OWL.versionInfo):result.remove((h,p,None))
    return result


def union(graphs):
    g=Graph()
    for x in graphs:g+=x
    return g


def graph_comparison(a,b):
    ok=isomorphic(a,b)
    if ok:return {'isomorphic':True,'expected_triples':len(a),'actual_triples':len(b),'missing_triples':[],'unexpected_triples':[]}
    _,missing,extra=graph_diff(a,b)
    fmt=lambda g:sorted(' '.join(t.n3() for t in triple) for triple in g)
    return {'isomorphic':False,'expected_triples':len(a),'actual_triples':len(b),'missing_triples':fmt(missing),'unexpected_triples':fmt(extra)}


def audit(root, fdp, instructions, automation, pytest_log):
    prefixes={p:ns for p,ns in list(fdp['prefixes'].values)[1:] if p and ns}
    def expand(v):
        if isinstance(v,str) and v.startswith(('http://','https://')): return URIRef(v)
        p,_,local=str(v).partition(':')
        if p not in prefixes:raise ValueError(f'Unknown prefix in {v!r}')
        return URIRef(prefixes[p]+local)
    def compact(t):
        if isinstance(t,URIRef):
            for p,ns in sorted(prefixes.items(),key=lambda x:-len(x[1])):
                if str(t).startswith(ns):return p+':'+str(t)[len(ns):]
            return str(t)
        if isinstance(t,Literal):
            if t.language:return t.n3()
            if t.datatype in (XSD.integer,XSD.boolean):return t.toPython()
            if t.datatype not in (None,XSD.string):return t.n3()
            return str(t)
        return t.n3()
    piece_paths=sorted((root/CORE/'PiecesShape').glob('*.ttl'))
    pieces={p.name:Graph().parse(p,format='turtle') for p in piece_paths}
    g=union(pieces.values())
    nodes=set(g.subjects(RDF.type,SH.NodeShape)); props=set(g.subjects(SH.path,None))|set(g.subjects(RDF.type,SH.PropertyShape))|set(g.objects(None,SH.property))
    def obj_value(p,o):
        if p in (SH['in'],SH['or'],SH.languageIn,SH.ignoredProperties) and isinstance(o,BNode):
            return [compact(x) for x in g.items(o)]
        return compact(o)
    def actual(s,p):return sorted([obj_value(p,o) for o in g.objects(s,p)],key=lambda x:json.dumps(x,default=str))
    def expected_value(t):return [compact(t)] if t is not None else []
    inv=[]
    for p in sorted({p for s in nodes|props for p,o in g.predicate_objects(s)},key=str):
        nt=[(s,o) for s in nodes for o in g.objects(s,p)]; pt=[(s,o) for s in props for o in g.objects(s,p)]
        samples=sorted({json.dumps(obj_value(p,o),ensure_ascii=False,default=str) for s,o in nt+pt})[:4]
        inv.append({'predicate':compact(p),'predicate_uri':str(p),'node_shape_occurrences':len(nt),'property_shape_occurrences':len(pt),'total':len(nt)+len(pt),'samples':[json.loads(v) for v in samples]})
    combined=graph_comparison(g,Graph().parse(root/CORE/'ValidationShape/HRI-Datamodel-shapes.ttl'))
    config=yaml.safe_load((root/CORE/'Properties.yaml').read_text())
    test_tree=ast.parse((root/'tests/test_shape_composition.py').read_text())
    test_map=next(ast.literal_eval(n.value) for n in test_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BUNDLE_PIECES' for t in n.targets))
    bundles=[]
    for name,members in config['schemas'].items():
        bundle=name.replace(' ',''); bg=Graph().parse(root/CORE/'FairDataPointShape'/f'{bundle}.ttl')
        actual_nodes=set(bg.subjects(RDF.type,SH.NodeShape))
        inferred=[pn for pn,pg in pieces.items() if set(pg.subjects(RDF.type,SH.NodeShape))<=actual_nodes]
        bundles.append({'name':bundle,'properties_yaml_members':members,'test_members':list(test_map[bundle]),'actual_node_shape_members':sorted(inferred),
                        'membership_matches':set(members)==set(test_map[bundle])==set(inferred),
                        'comparison_strict':graph_comparison(union(pieces[p] for p in members),bg),
                        'comparison_excluding_ontology_header_fields':graph_comparison(strip_headers(union(pieces[p] for p in members)),strip_headers(bg))})
    mappings=read_mappings(automation/'metadata_automation/shaclplay/vocab_mappings.py')
    tagpath='metadata_automation/shaclplay/vocab_mappings.py'
    try:
        tag_src=git(automation,'show',f'v1.0.0:{tagpath}')
    except subprocess.CalledProcessError:tag_src=None
    # Instructions class names differ from source sheet names in three cases.
    aliases={'Catalog':'Catalogue','Dataset Series':'DatasetSeries','Data Service':'DataService'}
    instr=defaultdict(list)
    for i,r in enumerate(list(instructions.active.values)[1:],2):
        if r[0] and r[2]: instr[(aliases.get(r[0],r[0]),r[2])].append({'row':i,'class':r[0],'vocabulary':r[3],'description':r[4],'example':r[5]})
    # Deliberately separate direct workbook discrepancy from generator-derived expectation.
    checks=[SH.path,SH.minCount,SH.maxCount,SH.datatype,SH['class'],SH.node,SH.nodeKind,SH.pattern,SH.defaultValue,SH.uniqueLang,SH['in'],SH.hasValue,SH['or'],SH.severity,SH.message,SH.order,DASH.viewer,DASH.editor,SH.name,SH.description,RDFS.label,RDFS.comment]
    discrepancies=[]; all_rows=[]; class_rows=[]; vocab_rows=[]; matched_shapes=set(); matched_nodes=set(); template_entries=[]; template_diffs=[]
    template_by_node={}
    for p in sorted((root/CORE/'SHACL_pipeline_templates').glob('*.xlsx')):
        t=openpyxl.load_workbook(p)
        ns=t['NodeShapes (classes)']; ps=t['PropertyShapes (properties)']
        node_uri=ps['B1'].value
        templaterows={}
        for rn,r in enumerate(list(ps.values)[8:],9):
            if r[0] and r[2]:templaterows[r[2]]=(rn,r)
        template_by_node[node_uri]=(p.name,templaterows)
        template_entries.append({'file':p.name,'node_shape_uri':node_uri,'node_shape_row':list(ns.values)[13], 'property_count':len(templaterows),'property_row_numbers':{k:v[0] for k,v in templaterows.items()},'sheets':{s.title:{'rows':s.max_row,'columns':s.max_column} for s in t}})
    def diff(cls,prop,field,exp,obs,kind='unexplained',row=None,detail=None):
        discrepancies.append({'class':cls,'property':prop,'excel_row':row,'field':field,'excel_or_derived':exp,'shacl':obs,'classification':kind,'detail':detail})
    for c in list(fdp['classes'].values)[1:]:
        cls,_,curi,target,*_=c; sheet=fdp[cls]; n=URIRef(str(expand(curi))+'Shape'); matched_nodes.add(n)
        target_actual=actual(n,SH.targetClass); target_expected=[compact(expand(target))]
        if n not in nodes:diff(cls,None,'NodeShape URI',str(n),None)
        if target_expected!=target_actual:diff(cls,None,'sh:targetClass',target_expected,target_actual)
        ns_props=set(g.objects(n,SH.property)); by_path=defaultdict(list)
        for p in ns_props:
            for path in g.objects(p,SH.path):by_path[path].append(p)
        hdr={c.value:c.column for c in sheet[1] if c.value is not None}
        excel_rows=[i for i in range(2,sheet.max_row+1) if sheet.cell(i,3).value is not None]
        expected_paths={expand(sheet.cell(i,3).value) for i in excel_rows}
        class_rows.append({'class':cls,'expected_node_shape':str(n),'exists':n in nodes,'targetClass':target_actual,'expected_targetClass':target_expected,'excel_pairs':len(excel_rows),'shacl_pairs':len(ns_props),'sh_closed':actual(n,SH.closed),'rdfs_label':actual(n,RDFS.label),'piece_files':[pn for pn,pg in pieces.items() if (n,RDF.type,SH.NodeShape) in pg]})
        for p in sorted(ns_props,key=str):
            if not set(g.objects(p,SH.path))&expected_paths: diff(cls,None,'SHACL-only property shape',None,str(p))
        for i in excel_rows:
            v=lambda k:sheet.cell(i,hdr[k]).value if k in hdr else None
            prop=v('Property URI');path=expand(prop);shape=URIRef(str(n)+'#'+prop)
            candidates=by_path[path];
            if len(candidates)!=1:
                diff(cls,prop,'property shape count',1,len(candidates),row=i)
                if not candidates:continue
            p=candidates[0];matched_shapes.update(candidates)
            if p!=shape:diff(cls,prop,'PropertyShape URI',str(shape),str(p),row=i)
            card=str(v('Cardinality'));lo,hi=card.split('..') if '..' in card else (card,card)
            r=v('Range'); node=v('SHACL_sh:node'); exp={k:[] for k in checks}
            exp[SH.path]=[compact(path)]; exp[SH.minCount]=[int(lo)] if lo!='0' else []; exp[SH.maxCount]=[int(hi)] if hi!='n' else []
            if r.endswith('(IRI)'):exp[SH.nodeKind]=['sh:IRI']
            elif r=='rdfs:Literal':exp[SH.nodeKind]=['sh:Literal']
            elif node:exp[SH.node]=[compact(expand(node))]
            elif r.startswith('xsd:'):exp[SH.nodeKind]=['sh:Literal']; exp[SH.datatype]=[compact(expand(r))]
            else:diff(cls,prop,'Range mapping unsupported',r,None,row=i)
            for pred,col in [(SH.pattern,'SHACL_pattern'),(SH.uniqueLang,'SHACL_sh:uniqueLang'),(SH.defaultValue,'SHACL_default_value'),(DASH.viewer,'SHACL_dash:viewer'),(DASH.editor,'SHACL_dash:editor')]:
                x=v(col)
                if x is not None:
                    if pred in (SH.defaultValue,DASH.viewer,DASH.editor):exp[pred]=[compact(expand(x))]
                    else:exp[pred]=[x]
            exp[SH.name]=expected_value(Literal(v('Property label'),lang='en'))
            exp[SH.description]=expected_value(Literal(v('Definition') or v('Usage note'),lang='en'))
            vocab=v('Controlled vocabulary (if applicable)');vc=sheet.cell(i,hdr['Controlled vocabulary (if applicable)']);link=hyperlink(vc); link_target=link.get('target') if link else None
            vm=mapped(vocab,link_target,mappings)
            mapping_in=[re.findall(r'<([^>]+)>',vm['sh_in'])] if vm else []
            obs={pred:actual(p,pred) for pred in checks}
            # Keep list contents exact, including order; mapping uses expanded URIs converted identically.
            mapping_in=[[compact(URIRef(x)) for x in z] for z in mapping_in]
            for pred in checks:
                ev,av=exp[pred],obs[pred]
                if ev!=av:
                    kind='unexplained'; detail=None
                    if pred in (DASH.editor,SH['in']) and vm:
                        gen=[vm['editor']] if pred==DASH.editor else mapping_in
                        if av==gen:kind='generator vocabulary override';detail=f'Generated from {vm["url"]}'
                        else:kind='generator vocabulary mismatch';detail=f'Main mapping expects {gen!r}'
                    diff(cls,prop,compact(pred),ev,av,kind,i,detail)
            if vm:
                for pred,ev in ((SH['in'],mapping_in),(DASH.editor,[vm['editor']])):
                    if obs[pred]!=ev and exp[pred]==obs[pred]:diff(cls,prop,compact(pred),ev,obs[pred],'generator vocabulary mismatch',i,'Direct workbook comparison agrees; current pinned generator mapping would differ.')
            # An Excel class range ending in (IRI) intentionally maps to nodeKind rather than sh:class.
            # For other ranges, record explicit sh:node and datatype comparison above.
            min_req=1 if str(v('Requirement level')).strip().lower()=='mandatory' else 0
            if int(lo)!=min_req:diff(cls,prop,'Requirement level vs cardinality',v('Requirement level'),card,'workbook internal discrepancy',i)
            # Check every committed template property constraint against committed SHACL.
            template_name,tr=template_by_node[str(n)];tentry=tr.get(prop)
            if not tentry:template_diffs.append({'class':cls,'property':prop,'field':'missing template row','template':None,'shacl':str(p)})
            else:
                trn,t=tentry
                texpected={SH.path:[compact(expand(t[2]))],SH.name:expected_value(Literal(t[3],lang='en')),SH.description:expected_value(Literal(t[4],lang='en'))}
                for pred,ix in [(SH.minCount,6),(SH.maxCount,7),(SH.nodeKind,8),(SH.datatype,9),(SH.node,10),(SH.pattern,15),(SH.defaultValue,20),(DASH.viewer,22),(DASH.editor,23)]:
                    tv=t[ix];texpected[pred]=[] if tv is None else [compact(expand(tv)) if pred in (SH.nodeKind,SH.datatype,SH.node,SH.defaultValue,DASH.viewer,DASH.editor) else tv]
                texpected[SH.uniqueLang]=[x for x in (t[16],t[19]) if x is not None];texpected[SH['in']]=[[compact(URIRef(x)) for x in re.findall(r'<([^>]+)>',t[17])]] if t[17] else []
                for pred,ev in texpected.items():
                    if ev!=obs[pred]:template_diffs.append({'class':cls,'property':prop,'field':compact(pred),'template_file':template_name,'template_row':trn,'template':ev,'shacl':obs[pred]})
            row={'class':cls,'excel_row':i,'property':prop,'property_shape_uri':str(p),'range':r,'cardinality':v('Cardinality'),'requirement':v('Requirement level'),
                 'expected_direct':{compact(k):val for k,val in exp.items()},'actual':{compact(k):val for k,val in obs.items()},'mapping':vm}
            all_rows.append(row)
            ins=instr.get((cls,prop),[])
            pat=obs[SH.pattern]; is_vocab_pattern=bool(pat and not re.search(r'datetime|mailto',str(pat),re.I) and not str(r).startswith('xsd:'))
            # Explicit direct value-list/controlled-term references outside the dedicated vocabulary field.
            note=(v('Usage note') or '')+' '+(v('Definition') or '')
            note_vocab=bool(re.search(r'Wikidata|predefined value list|SNOMED|ICD-10|ICD-11|ORPHAcode|controlled vocabular|thesaurus|code list|codelist|authority table|taxonomy|standard vocabular|EDAM|measurement-technique\.tsv',note,re.I))
            if (vocab not in (None,'NA','N/A','na','-') or link or ins or vm or obs[SH['in']] or is_vocab_pattern or note_vocab):
                flags=[]
                if vocab in (None,'NA','N/A','na','-') and (ins or is_vocab_pattern or note_vocab): flags.append('Vocabulary field empty/NA despite instructions, pattern or usage/definition reference')
                if not ins:flags.append('No matching instruction row')
                if vm and obs[SH['in']]!=mapping_in:flags.append('Current mapping sh:in differs from committed shape')
                if vm and obs[DASH.editor]!=[vm['editor']]:flags.append('Current mapping editor differs from committed shape')
                if obs[DASH.editor]!=exp[DASH.editor]:flags.append('Excel editor differs from committed shape')
                if not vm and not obs[SH['in']] and not is_vocab_pattern:flags.append('No enum/pattern enforcement; guidance only (not necessarily an error)')
                evurls=set(re.findall(r'https?://[^\s<>\"\']+',str(vocab)))|({link_target+('#'+link['location'] if link.get('location') else '')} if link_target else set())
                # Preserve merged/continuation vocabulary cells for geographical coverage.
                continuation=[]
                for rr in range(i+1,sheet.max_row+1):
                    if sheet.cell(rr,3).value:break
                    cv=sheet.cell(rr,4)
                    if cv.value or cv.hyperlink:
                        continuation.append(cell(cv));evurls|=set(re.findall(r'https?://[^\s<>\"\']+',str(cv.value)))
                        if cv.hyperlink and cv.hyperlink.target:evurls.add(cv.hyperlink.target)
                insurls=set(re.findall(r'https?://[^\s<>\"\']+','\n'.join(str(x['vocabulary']) for x in ins)))
                norm=lambda u:re.sub(r'^https?://','',u).rstrip('/')
                # Both raw values and normalized URL comparison are reported; anchors aren't silently stripped.
                if insurls and evurls and {norm(u) for u in insurls}!={norm(u) for u in evurls}:flags.append('Instruction vs workbook URL sets differ (inspect exact text/hyperlinks)')
                if ins and not evurls and vocab in (None,'NA','N/A','na','-'):flags.append('Instruction vocabulary absent from Excel controlled-vocabulary field')
                vocab_rows.append({'class':cls,'property':prop,'excel_row':i,'excel_vocabulary':vocab,'excel_hyperlink':link,'excel_continuation_cells':continuation,'excel_editor':v('SHACL_dash:editor'),'excel_pattern':v('SHACL_pattern'),'usage_note':v('Usage note'),'instructions':ins,'mapping':vm,'committed_sh_in':obs[SH['in']],'committed_pattern':pat,'committed_editor':obs[DASH.editor],'flags':flags})
    for n in sorted(nodes-matched_nodes,key=str):diff(None,None,'SHACL-only NodeShape',None,str(n))
    for p in sorted(props-matched_shapes,key=str):diff(None,None,'unmatched SHACL PropertyShape',None,str(p))
    keys={(r['class'],r['property']) for r in vocab_rows}
    for key,ins in instr.items():
        if key not in keys:vocab_rows.append({'class':key[0],'property':key[1],'instructions':ins,'flags':['Instructions-only pair; no Excel/SHACL match']})
    # Explicit human review of the prose constraints and independently authored instructions.
    # These are not inferred from free text by a general-purpose NLP rule.
    guidance = {
        ('Dataset', 'dct:accessRights'): 'Workbook usage note and instruction row 2 require exactly the three listed alternatives; the main and tag dictionaries and committed sh:in agree on PUBLIC, RESTRICTED, NON_PUBLIC. Excel URIEditor is overridden by EnumSelectEditor.',
        ('DataService', 'dct:accessRights'): 'Workbook usage note and instruction row 30 refer to the full Access Rights NAL, not Dataset-only three values. Main URL-based mapping and template would incorrectly apply the Dataset enumeration; committed sh:in absent and URIEditor agrees with the direct Excel editor. Open automation PR #48 addresses class scope.',
        ('Distribution', 'adms:status'): 'Workbook usage note requires Completed, Deprecated, Under Development or Withdrawn; tag v1.0.0 dictionary has these four (COMPLETED, DEPRECATED, DEVELOP, WITHDRAWN). Main and committed sh:in contain five additional values: PLANNED, ARCHIVE, ONGOING, REQUIRED, OP_DATPRO. Instructions row 27 refers to whole EU table. Resolve intended four vs nine; editor override is separately recorded.',
        ('Dataset', 'hri:anatomicalLocationCovered'): 'Instructions require descendants of SNOMED CT 91723000; identifier-format regex cannot enforce descendant membership. Workbook vocabulary cell is NA.',
        ('Dataset', 'hri:healthConditionOfInterest'): 'Usage note limits to disease/disorder/clinical condition concepts in the specified terminologies; regex validates URI format, not concept membership or semantic category; instructions missing.',
        ('Dataset', 'edam:has_topic'): 'Usage note directs users to Core/ValueLists/edam-has-topic.tsv; no explicit vocabulary field, instruction row, mapping, enum or regex.',
        ('Dataset', 'schema:measurementTechnique'): 'Usage note directs users to Core/ValueLists/schema-measurement-technique.tsv; no explicit vocabulary field, instruction row, mapping, enum or regex.',
        ('Catalogue', 'dcat:themeTaxonomy'): 'Usage note requires at least NAL:data-theme; no sh:hasValue or other membership constraint. Vocabulary cell NA and instruction row absent.',
        ('Dataset', 'dcat:theme'): 'Usage note and instructions say HEAL is required in the Health Data Catalogue; sh:defaultValue HEAL is not sh:hasValue and does not enforce inclusion. Other themes allowed.',
        ('DataService', 'dcat:theme'): 'Usage note says most data services use HEAL; default agrees, not a mandatory value.',
        ('Agent', 'dct:spatial'): 'Instruction row 16 says country of Catalogue despite the Agent class/property; workbook note says this property will be deprecated.',
        ('Agent', 'healthdcatap:publishertype'): 'Usage note lists eleven ADMS publisher types and indicates deprecation in next major release; no sh:in or pattern in committed shape; instructions refer to the ADMS list.',
        ('Agent', 'dct:identifier'): 'Workbook recommends ORCID/ROR and allows other identifiers, instructions mention ORCID/ROR/ISNI/TOOI/Wikidata; workbook and committed shape use a literal/text-field editor, not enforceable URI membership. Not a schema error by itself.',
        ('Distribution', 'dct:license'): 'Instruction row 24 says not-open or CC0; workbook says Creative Commons for public and not-open for most non-public distributions. Committed shape has neither enum nor pattern. Clarify narrower instruction vs workbook guidance.',
        ('Distribution', 'dcat:mediaType'): 'Workbook prioritizes IANA but permits other ontologies such as ZonMw when unavailable; instructions row 25 only mentions IANA. No SHACL vocabulary membership restriction.',
        ('Column', 'csvw:datatype'): 'Dedicated CSVW datatype vocabulary and example labels (string/integer/boolean), but absent from instructions and no enum or regex. Literal TextFieldEditor is consistent with workbook.',
        ('Dataset', 'prov:qualifiedAttribution'): 'Indirect controlled vocabulary reference belongs to Attribution/dcat:hadRole, not a direct enum on this property.',
        ('Dataset', 'dcat:qualifiedRelation'): 'Indirect vocabulary reference belongs to Relationship/dcat:hadRole, not a direct enum on this property.',
        ('Column', 'csvw:propertyUrl'): 'Open reference to a semantic property in arbitrary vocabularies, not a specified closed value list.',
    }
    for v in vocab_rows:
        v['review_note']=guidance.get((v['class'],v['property']))
    # Class and pair coverage, RDF shape typing and constraints on any subject.
    versions={k:importlib.metadata.version(k) for k in ('rdflib','pyshacl','pytest','openpyxl','pyyaml')}
    return {'counts':{'classes_excel':len(class_rows),'classes_shacl':len(nodes),'pairs_excel':sum(x['excel_pairs'] for x in class_rows),'pairs_shacl':len(props),'pairs_compared':len(all_rows),'property_shapes_explicitly_typed':len(set(g.subjects(RDF.type,SH.PropertyShape))),'closed_declarations':[(str(s),compact(o)) for s,o in g.subject_objects(SH.closed)]},
            'class_inventory':class_rows,'rdf_predicates':inv,'combined_graph':combined,'bundles':bundles,'properties_yaml':config,'pair_comparisons':all_rows,'discrepancies':discrepancies,
            'vocabulary_reconciliation':vocab_rows,'vocabulary_review_notes':[{ 'class':c,'property':p,'finding':n} for (c,p),n in guidance.items()], 'main_vocab_mappings':mappings,'tag_vocab_mappings_source':tag_src,'template_inventory':template_entries,'template_discrepancies':template_diffs,
            'test':{'python':platform.python_version(),'package_versions':versions,'output':pytest_log.read_text()}}


def report(a, wb):
    lines=['# Phase 1A — Excel-vs-committed-SHACL discrepancy audit', '',
           f'Pinned upstream develop commit: `{BASE}`. Automation main: `{AUTO}`. No schema, workbook, tests or configuration were edited.',
           '', '## Method and coverage', '',
           'All 19 class rows and all 165 property rows are matched by the expanded `sh:targetClass`/NodeShape URI and `sh:path`; compare the property URI naming pattern separately. The comparison uses the pinned generator range/cardinality conventions (zero minimum omitted; unbounded maximum omitted; `(IRI)` maps to `sh:IRI`, `rdfs:Literal` to `sh:Literal`, XSD ranges to datatype + literal kind, explicit `SHACL_sh:node` to a node reference). No `sh:class` is inferred from IRI ranges. Property label and definition (usage note fallback) are compared as English-tagged literals. Direct workbook expectations for `sh:in` are empty because there is no explicit column; compare mapped values and editor overrides separately using the pinned automation main mapping. `—` means absent; it does not mean a value of zero or false. RDF lists are expanded in their exact order. The backing JSON records all compared fields for all pairs, including agreements and absent constraints.',
           '', '### Counts', '', table(['Measure','Observed'],a['counts'].items()), '',
           '### Class-by-class inventory', '',table(['Class sheet','Exact NodeShape URI','Target class','Excel pairs','SHACL pairs','sh:closed','Piece'],[(x['class'],x['expected_node_shape'],x['targetClass'],x['excel_pairs'],x['shacl_pairs'],x['sh_closed'],x['piece_files']) for x in a['class_inventory']]),'',
           '## RDF predicate inventory', '', 'Counts are direct subject-predicate-object triples on the 19 explicitly typed NodeShapes and all property shapes (linked from `sh:property` and/or having `sh:path`). List-support triples are not predicates on shape subjects; the backing JSON retains list values. Property shapes need not be explicitly `rdf:type sh:PropertyShape` to be property shapes. Samples are up to four distinct values per predicate.', '',
           table(['Predicate','Full URI','NodeShape','PropertyShape','Total','Samples'],[(x['predicate'],x['predicate_uri'],x['node_shape_occurrences'],x['property_shape_occurrences'],x['total'],x['samples']) for x in a['rdf_predicates']]),'',
           '## Graph and bundle composition', '',
           f"Combined graph isomorphic to union: **{a['combined_graph']['isomorphic']}** ({a['combined_graph']['expected_triples']} union triples, {a['combined_graph']['actual_triples']} combined triples).",'',
           'Bundle membership is compared with both `Properties.yaml` and the literal `BUNDLE_PIECES` table in `tests/test_shape_composition.py`. Strict graph isomorphism is reported separately from the composition-test convention, which removes only ontology header type and label/comment/description/versionInfo.', '',
           table(['Bundle','Exact configured pieces (YAML and tests if matched)','Actual members (NodeShape detection)','Membership matches','Strict isomorphic','Header-normalized isomorphic'],[(b['name'],b['properties_yaml_members'],b['actual_node_shape_members'],b['membership_matches'],b['comparison_strict']['isomorphic'],b['comparison_excluding_ontology_header_fields']['isomorphic']) for b in a['bundles']]),'',
           '## Exhaustive discrepancies (one row per differing field)', '',
           f"{len(a['discrepancies'])} discrepancies/overrides across {len({(d['class'],d['property']) for d in a['discrepancies']})} class/property keys. A generator override is a direct Excel-vs-SHACL difference explained by automation, not an unexplained error. A generator mismatch is a difference relative to pinned main automation, even if direct Excel agrees. Workbook-internal discrepancies are distinguished from SHACL discrepancies.",'',
           table(['Class','Property','Excel row','Field','Excel / derived expected','Committed SHACL / observed','Classification','Details'],[(d['class'],d['property'],d['excel_row'],d['field'],d['excel_or_derived'],d['shacl'],d['classification'],d['detail']) for d in a['discrepancies']]),'',
           '## Pipeline template inventory and comparison', '',
           table(['Template','NodeShape URI','Property rows'],[(t['file'],t['node_shape_uri'],t['property_count']) for t in a['template_inventory']]), '',
           f"Template-versus-piece differences for checked property fields: {len(a['template_discrepancies'])}.", '',
           table(['Class','Property','Field','Template','SHACL'],[(d['class'],d['property'],d['field'],d['template'],d['shacl']) for d in a['template_discrepancies']]),'',
           '## Controlled vocabulary reconciliation', '',
           'Includes every non-NA vocabulary field/link, every instruction pair, any `sh:in`, vocabulary regex, and additional usage-note/definition references to controlled terms. General references and unenforced guidance are not automatically errors. Geographic continuation rows are included. Exact list IRIs are available in full in JSON and below; displayed prefixes are expanded according to the workbook. URL-set flags ignore protocol and trailing slash only for comparison, not for recorded source evidence. Instructions examples and descriptions are preserved in JSON. No external vocabularies were dereferenced.', '',
           table(['Class','Property','Excel row','Excel vocabulary / hyperlink / continuation','Excel editor / pattern','Instructions (row and vocabulary)','Automation main mapping','Committed sh:in / pattern / editor','Flags'],[(v['class'],v['property'],v.get('excel_row'),{'value':v.get('excel_vocabulary'),'hyperlink':v.get('excel_hyperlink'),'continuation':v.get('excel_continuation_cells')},{'editor':v.get('excel_editor'),'pattern':v.get('excel_pattern')},[{k:i[k] for k in ('row','vocabulary')} for i in v['instructions']],v.get('mapping'),{'sh:in':v.get('committed_sh_in'),'sh:pattern':v.get('committed_pattern'),'dash:editor':v.get('committed_editor')},v['flags']+([v['review_note']] if v.get('review_note') else [])) for v in a['vocabulary_reconciliation']]),'',
           'The tag v1.0.0 mapping uses prefixed values and exact URL lookup (and the old converter references the misspelled header `Controlled vocabluary (if applicable)`). The pinned main dictionary uses full URIs and hyperlink/text normalization. The tag is evidence of dictionary evolution, not proof that the old converter can regenerate the current workbook.', '',
           '## Workbook Reference vs FDP', '',
           f"{len(wb['reference_vs_fdp_differences'])} value/hyperlink differences; the workbook inventory JSON contains the exact values, types, and links, as well as all nonempty cells and OOXML drawing parts.", '',
           table(['Sheet','Cell','Header','Property','Kind','Reference','FDP'],[(d['sheet'],d.get('cell'),d.get('header'),d.get('property'),d['kind'],d['reference'],d['fdp']) for d in wb['reference_vs_fdp_differences']]),'',
           '## Baseline pytest', '',f"Python {a['test']['python']}; packages: {json.dumps(a['test']['package_versions'])}. Isolated environment with baseline-declared requirements only. No project dependency declarations changed.",'','```text',a['test']['output'].rstrip(),'```','']
    # Full workbook-header inventory in the human-readable report as well as JSON.
    lines += ['## Workbook structure and preservation inventory', '', 'Both model workbooks have identical sheet order and headers. Row counts include allocated/styled rows; nonempty counts exclude blanks. All cells, including examples, hyperlink metadata and comments, are recorded in the JSON. The `Info` and `User Guide` sheets have no cell content, but drawings carry the actual content.', '']
    for name,b in wb['workbooks'].items():
        lines += ['### '+name, '', table(['Sheet','Allocated rows','Nonempty rows','Allocated columns','Hyperlinks','Comments','Instance cells'],[(n,t['max_row'],t['nonempty_rows_including_header'],t['max_column'],t['hyperlink_count'],t['comment_count'],len(t['example_instance_cells'])) for n,t in b['sheets'].items()]), '']
        lines += [table(['Sheet','Indexed exact headers (null = blank)'],[(n,', '.join(f"{c['index']}={c['header']!r}" for c in t['columns'])) for n,t in b['sheets'].items()]), '']
    lines += ['No missing common technical columns, duplicate headers, or leading/trailing whitespace in headers. Sheet-specific instance headers and their instructions shift the positions of technical columns. Dataset has FDP_resources in column 21, Distribution in column 20; other sheets lack that column. Dataset has 28 unnamed trailing columns (25–52). Column sheet instruction at column 14 names csvw:Table rather than csvw:Column (preserve as-is).', '',
              'Each model workbook contains 79 cell hyperlinks and 65 nonempty instance-input cells, no cell comments; `Info` contains four drawing shapes and one JPEG, `User Guide` four drawing shapes. Drawing texts, XML and relationship targets are preserved in JSON. The two drawing XML parts and embedded image are byte-identical between versions. OOXML relationship bytes differ but drawing and cell hyperlink targets agree. Vocabulary instructions contain 37 data rows, 52 cell hyperlinks and two comments (G15, D18).', '',
              '### Required decisions before Step 1B/1C','',
              '- Preserve the pinned SHACL graph behavior separately from workbook prose; decide whether the two whitespace-only descriptions should be kept verbatim or normalized.',
              '- Preserve Dataset prov:wasGeneratedBy sh:BlankNodeOrIRI in the FDP profile; it is absent from workbook technical columns but present in template and SHACL.',
              '- Resolve class-scoped access rights and Distribution four-versus-nine statuses, in coordination with automation PR #48. Decide explicitly whether wider vocabulary constraints are guidance or validation; avoid silently converting guidance to enums.',
              '- Distribution title is mandatory in FDP and SHACL but optional in the committed template and Reference; do not make a silent change to either profile.',
              '- Keep all example-input columns, text boxes, hyperlink and comment content through migration; resolve the workbook header issues without silently deleting content.',
              '- Freeze/track the two referenced value list TSVs (outside the mandatory manifest path list) when specifying vocabulary sources; no external vocabulary membership was validated here.',
              '- Coordinate stacked PRs before future generation; Step 1A is not authorization to change schemas, merge PRs, or install LinkML.', '']
    return '\n'.join(lines)


def pr_report(snapshot):
    lines=['# Phase 1A — upstream PR coordination status','', 'Read-only live GitHub snapshot, 2026-12-16 UTC. All explicitly requested PRs and all currently open PRs returned for both repositories are listed, including adjacent/dependency-only work so scope is transparent. Latest head commit date is GitHub commit creation date (UTC); update timestamps are distinct. Never merge upstream PRs as part of this migration.','']
    for r in snapshot:
        lines += ['## '+r['repo'],'',table(['PR','Title','Status','Base ← head','Head commit SHA','Head commit date','Updated','Latest commit subject / coordination'],[(f"[#{p['number']}]({p['url']})",p['title'],'merged' if p['merged'] else ('draft open' if p['draft'] and p['state']=='open' else p['state']),f"{p['base']} ← {p['head']}",p['head_sha'],p.get('head_commit_date'),p['updated_at'],p.get('head_commit_message')) for p in r['prs']]),'','### Changed paths (scope evidence)','']
        for p in r['prs']:
            lines += [f"- #{p['number']} ({'explicitly tracked' if p['tracked'] else 'additional open'}): "+', '.join('`'+f+'`' for f in p['files'])]
        lines.append('')
    lines += ['## Coordination findings','',
              '- Metadata #283 → #286 → #287 form a stacked workflow change chain; graph-based comparison and Excel preparation may overlap migration automation. #285 proposes SeMPyRO enrichment with workbook/shape changes. #309 affects release artifacts and CI; #320 changes build dependency floor.',
              '- Automation #39 is merged; #44 and #45 are stacked on Excel preparation work. #40, #42, #43 concern Excel prep; #36, #37, #47 concern SeMPyRO and Excel-derived model generation; #21/#22 involve LinkML/technical columns, #20 changes LinkML dependency. #48 directly affects access-rights vocabulary scoping. #3 is documentation-generation adjacent; #49–#51 are dependency-only but may affect automation qualification. Keep separately pinned until explicit migration decisions.','']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--automation',type=Path,required=True);parser.add_argument('--documentation',type=Path,required=True)
    parser.add_argument('--pytest-log',type=Path,required=True);parser.add_argument('--pr-snapshot',type=Path,required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parents[2]
    for p,sha in ((root,BASE),(args.automation,AUTO),(args.documentation,DOC)):
        head=git(p,'rev-parse','HEAD')
        # Allow rerunning against the metadata audit commit, provided no existing artifact changed.
        if p==root and head!=sha:
            changes=git(p,'diff','--name-only',sha,head).splitlines()
            if any(not x.startswith(('Documents/linkml-migration/','scripts/linkml_migration/')) for x in changes):raise RuntimeError('Metadata baseline changed')
        elif head!=sha: raise RuntimeError(f'{p} HEAD {head} differs from pinned {sha}')
    if git(root,'branch','--show-current')!='linkml/phase-1-baseline':raise RuntimeError('Unexpected branch')
    if git(root,'remote','get-url','origin')!='https://github.com/pedropaulofb/health-ri-metadata.git':raise RuntimeError('Unexpected origin')
    out=root/OUT;out.mkdir(exist_ok=True)
    names=['Health-RI_v2.1.0.xlsx','Health-RI_v2.1.0-for-FDP.xlsx','Controlled_Vocabularies_Instructions.xlsx']
    results=[inventory(root/'Documents'/n) for n in names]
    wb={'workbooks':{n:r[1] for n,r in zip(names,results)},'reference_vs_fdp_differences':workbook_diff(results[0][0],results[1][0])}
    # Compare embedded OOXML parts separately from the cell-level diff.
    a,b=results[0][1]['ooxml']['parts'],results[1][1]['ooxml']['parts']
    wb['ooxml_part_differences']=[{'part':p,'reference_sha256':a.get(p,{}).get('sha256'),'fdp_sha256':b.get(p,{}).get('sha256')} for p in sorted(set(a)|set(b)) if a.get(p,{}).get('sha256')!=b.get(p,{}).get('sha256')]
    m=manifest(root,args.automation,args.documentation)
    a=audit(root,results[1][0],results[2][0],args.automation,args.pytest_log)
    assert a['counts']['classes_excel']==a['counts']['classes_shacl']==19
    assert a['counts']['pairs_excel']==a['counts']['pairs_shacl']==a['counts']['pairs_compared']==165
    assert m['counts']=={'pieces_ttl':19,'fdp_ttl':7,'combined_ttl':1,'templates_xlsx':19}
    save_json(out/'phase-1-baseline-manifest.json',m)
    save_json(out/'phase-1-workbook-inventory.json',wb)
    save_json(out/'phase-1-shacl-discrepancy-audit.json',a)
    (out/'phase-1-shacl-discrepancy-audit.md').write_text(report(a,wb),encoding='utf-8')
    snapshot=json.loads(args.pr_snapshot.read_text())
    save_json(out/'phase-1-pr-coordination-status.json',snapshot)
    (out/'phase-1-pr-coordination-status.md').write_text(pr_report(snapshot),encoding='utf-8')
    print(json.dumps({'manifest_counts':m['counts'],'audit_counts':a['counts'],'workbook_diffs':len(wb['reference_vs_fdp_differences']),'shape_diffs':len(a['discrepancies']),'vocab_rows':len(a['vocabulary_reconciliation']),'template_diffs':len(a['template_discrepancies'])},indent=2))


if __name__=='__main__':main()
