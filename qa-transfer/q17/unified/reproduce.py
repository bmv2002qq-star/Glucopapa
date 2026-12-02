"""Reproduce locally verified unified QA tree from exact pinned source artifacts."""
from pathlib import Path
import hashlib,json,zipfile,io,re,sys
sha=lambda b: hashlib.sha256(b).hexdigest()
def canonical(data):
    return sha(json.dumps(data,sort_keys=True,separators=(',',':')).encode())
def source(root, inner, manifest, count):
    raw=(root/'android-source.zip').read_bytes()
    m=(root/'source-manifest.json').read_bytes()
    assert sha(raw)==inner and sha(m)==manifest
    rows=json.loads(m)['files']
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None and len(rows)==len(z.namelist())==count
        assert set(z.namelist())=={r['path'] for r in rows}
        result={}
        for row in rows:
            name=row['path'];p=Path(name)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in name
            data=z.read(name)
            assert len(data)==row['bytes'] and sha(data)==row['sha256']
            result[name]=data
    return result
def rep(s,a,b,n=1):
    assert s.count(a)==n,(a,s.count(a),n)
    return s.replace(a,b)
def schema10(s):
    s,n=re.subn(r'assertEquals\(18,(?=[^\n;]{0,120}\.(?:dbVersion|version)\b)','assertEquals(GfDbHelper.SCHEMA_VERSION,',s)
    assert n
    s=rep(s,'it!="v3_q16_permission_generation"','it!="v3_q16_permission_generation" && it!="v3_q17_fact_links"',3)
    s=rep(s,'assertEquals(27,upgraded.size-old.size)','assertEquals(29,upgraded.size-old.size)')
    s=rep(s,'"q16_generation_registry_delete"),added)','"q16_generation_registry_delete")+setOf("v3_q17_fact_links","ix_v3_q17_fact_links_current"),added)')
    return rep(s,'assertEquals(0L,GfV3Q16PermissionGeneration.read(db))','assertEquals(0L,GfV3Q16PermissionGeneration.read(db));assertEquals(0L,db.rawQuery("SELECT COUNT(*) FROM v3_q17_fact_links",null).use{c->check(c.moveToFirst());c.getLong(0)})')
if sys.argv[1]=='prepare':
    latest=source(Path('inputs/q16/q16-v043-exact-source'),'96dac5fc10a4ecf01c72c81eee03cb281bffdbe42898a1c0c07382e8448a9933','233726d45bc67cb3fccd0d16ec55298dd792f6734e7856f5aa88a10b17ed8743',259)
    donor=source(Path('inputs/donor'),'2aa743f81d095e9c6d30566f7928fb07d0df35015f9c61980b80c72db773b136','d2571513350a7bca0e4743985528494c78ca6abebae7cef6deba690469ba34e3',240)
    recipe=json.loads(Path(__file__).with_name('recipe.json').read_text())
    out=dict(latest);changed=[]
    for name,ops in recipe.items():
        paths={p for p in latest.keys()|donor.keys() if Path(p).name==name}
        assert len(paths)==1,(name,paths)
        p=paths.pop()
        if ops=='D': data=donor[p]
        elif ops=='SCHEMA10': data=schema10(latest[p].decode()).encode()
        else:
            lines=latest[p].decode().splitlines(keepends=True)
            dl=donor.get(p,b'').decode().splitlines(keepends=True)
            for i,j,parts in reversed(ops):
                lines[i:j]=[''.join(''.join(dl[x[0]:x[1]]) if isinstance(x,list) else x for x in parts)]
            data=''.join(lines).encode()
        assert data!=latest.get(p),p
        out[p]=data;changed.append(p)
    manifest={p:sha(b) for p,b in out.items()}
    assert len(changed)==28 and len(out)==266
    assert canonical(manifest)=='b3580e7a1fd8b32750c42b93127b1050485a335259c9562ae0694e7f5877372d'
    raw=Path('inputs/donor/tests.json').read_bytes()
    assert sha(raw)=='c858f8d6de1b58938085222afab7c675b78a13d4ec53c792d3aea6d2b7712824'
    tests={k:set(v) for k,v in json.loads(raw).items()}
    prefix='org.glukopapa.v3.m00.'
    folder='app/src/androidTest/java/org/glukopapa/v3/m00/'
    def ids(path):return set(re.findall(r'@Test\s+fun\s+(\w+)\s*\(',out[path].decode()))
    for p in changed:
        if p.startswith(folder) and p.endswith('.kt') and not Path(p).stem.startswith('Q17'):
            tests.setdefault(prefix+Path(p).stem,set()).update(ids(p))
    for name in ['Q16HistoryReadInstrumentedTest','Q16ResearchLinkWriterInstrumentedTest','Q16CalculatedPublicationInstrumentedTest','Q16ReadAdapterInstrumentedTest']:
        tests.setdefault(prefix+name,set()).update(ids(folder+name+'.kt'))
    for k,v in tests.items(): assert v<=ids(folder+k.removeprefix(prefix)+'.kt')
    tests={k:sorted(v) for k,v in sorted(tests.items())}
    assert sum(map(len,tests.values()))==153
    assert canonical(tests)=='1d536ab49663119eb8ea205a0d27aecb357849dd66ca434f446603ee44b79d31'
    bundle=Path('unified');bundle.mkdir()
    with zipfile.ZipFile(bundle/'android.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p,b in sorted(out.items()):z.writestr(p,b)
    (bundle/'source-manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    (bundle/'tests.json').write_text(json.dumps(tests,indent=2)+'\n')
    print('Exact verified unified tree: 266 files; 153 test IDs')
elif sys.argv[1]=='unpack':
    bundle=Path('unified')
    manifest=json.loads((bundle/'source-manifest.json').read_text())
    tests=json.loads((bundle/'tests.json').read_text())
    assert canonical(manifest)=='b3580e7a1fd8b32750c42b93127b1050485a335259c9562ae0694e7f5877372d'
    assert canonical(tests)=='1d536ab49663119eb8ea205a0d27aecb357849dd66ca434f446603ee44b79d31'
    with zipfile.ZipFile(bundle/'android.zip') as z:
        assert len(z.namelist())==len(manifest)==266 and set(z.namelist())==set(manifest)
        for p,h in manifest.items():
            b=z.read(p);assert sha(b)==h and not Path(p).is_absolute() and '..' not in Path(p).parts
            f=Path('qa-android')/p;assert not f.exists();f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
    print(','.join(k+'#'+m for k,v in tests.items() for m in v))
elif sys.argv[1]=='verify':
    import xml.etree.ElementTree as ET
    tests=json.loads(Path('unified/tests.json').read_text())
    expected={(k,m) for k,v in tests.items() for m in v}
    actual=[];bad=[]
    for p in Path('qa-android/app/build/outputs/androidTest-results').rglob('*.xml'):
        for c in ET.parse(p).iter('testcase'):
            k=(c.get('classname'),c.get('name'));actual.append(k)
            if any(c.find(s) is not None for s in ('failure','error','skipped')):bad.append(k)
    assert len(actual)==len(set(actual))==len(expected)==153 and set(actual)==expected and not bad,(len(actual),expected-set(actual),set(actual)-expected,bad)
    print(json.dumps({'passed':153,'errors':0,'skipped':0,'duplicates':0}))
else:raise SystemExit('invalid command')
