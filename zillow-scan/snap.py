import json,os,sys
since,outdir=sys.argv[1],sys.argv[2]
T='/root/.claude/projects/-home-user/e1323331-2f8e-5266-980e-77c947d25201.jsonl'
calls={};results={}
for line in open(T):
    try: e=json.loads(line)
    except: continue
    if e.get('timestamp','')<since: continue
    c=e.get('message',{}).get('content')
    if not isinstance(c,list): continue
    for b in c:
        if b.get('type')=='tool_use' and b.get('name')=='mcp__Zillow__zillow_property_search': calls[b['id']]=b['input']['request']
        if b.get('type')=='tool_result':
            cc=b.get('content'); results[b.get('tool_use_id')]=cc if isinstance(cc,str) else ''.join(x.get('text','') for x in (cc or []) if isinstance(x,dict))
out={'fsbo':[],'preforeclosure':[],'stale':[]}
for k,req in calls.items():
    hs=req['propertyFiltersRequest'].get('homeStatuses',[])
    if 'recentlySold' in hs or ('fsbo' not in hs and 'preforeclosure' not in hs and 'priceReduction' not in req['propertyFiltersRequest'].get('saleShowOnly',[])): continue
    txt=results.get(k,'')
    data=json.load(open(txt.split('saved to ')[1].split('.txt')[0]+'.txt')) if txt.startswith('Error: result') else json.loads(txt)
    key='fsbo' if 'fsbo' in hs else 'preforeclosure' if 'preforeclosure' in hs else 'stale'
    out[key]+=data['results']
os.makedirs(outdir,exist_ok=True)
for k,f in [('fsbo','fsbo.json'),('preforeclosure','preforeclosure.json'),('stale','stale-price-cut-120d.json')]:
    json.dump({'results':out[k]},open(os.path.join(outdir,f),'w')); print(k,len(out[k]))
