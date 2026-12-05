import re,json,urllib.request,html,datetime,os
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read().decode('utf8')
def full(s):
    return re.sub(r'-\d+x\d+(\.\w+)$',r'\1',s) if s else None
def panels(t,kind):
    out=[]
    for m in re.finditer(r'<div class="vc_tta-panel-body">(.*?)</table>',t,re.S):
        ms=[]
        for r in re.findall(r'<tr>\s*<td class="hb first-team">.*?</tr>',m.group(1),re.S):
            h=re.search(r'first-team">(.*?)</td>',r,re.S).group(1)
            a=re.search(r'sec-team">(.*?)</td>',r,re.S).group(1)
            im=re.findall(r'src="([^"]+)"',r)
            d=dict(home=html.unescape(h.strip()),away=html.unescape(a.strip()),hs=None,as_=None,hl=full(im[0]) if im else None,al=full(im[1]) if len(im)>1 else None)
            if kind=='res':
                s=re.findall(r'<td class="scr">(.*?)</td>',r,re.S)
                if len(s)==2 and s[0].strip().isdigit() and s[1].strip().isdigit():
                    d['hs']=int(s[0]);d['as_']=int(s[1])
            else:
                td=re.findall(r'<td>(.*?)</td>',r,re.S)
                if len(td)>=2:
                    x=re.match(r'\s*(\d\d)-(\d\d)-(\d{4})',td[0])
                    if x: d['date']='%s-%s-%s'%(x.group(3),x.group(2),x.group(1))
                    y=re.match(r'\s*(\d\d:\d\d)',td[1])
                    if y: d['time']=y.group(1)
            ms.append(d)
        out.append(ms)
    return out
def merge(res,prog):
    for i,r in enumerate(res):
        if i>=len(prog): break
        pm={(m['home'],m['away']):m for m in prog[i]}
        for m in r:
            p=pm.get((m['home'],m['away']))
            if p:
                for k in('date','time'):
                    if p.get(k): m[k]=p[k]
def official(base,rid,pid):
    r=panels(get(f'{base}/fr/{rid}/'),'res')
    try: merge(r,panels(get(f'{base}/fr/{pid}/'),'prog'))
    except Exception as e: print('prog fail',e)
    return dict(rounds=r,table=[])
def youth(y):
    t=get(f'https://cj.gestfootball.com/fr/programme-et-resultats-{y}/')
    pos=[(m.start(),m.group(1)) for m in re.finditer(r'vc_custom_heading[^>]*>(Nord|Sud)</h2>',t)]
    res={}
    for i,(a,n) in enumerate(pos):
        b=pos[i+1][0] if i+1<len(pos) else len(t)
        res[f'{y}-{n.lower()}']=dict(rounds=[r for r in panels(t[a:b],'res') if r],table=[])
    return res
def u21(g):
    t=get(f'https://cj.gestfootball.com/fr/{g}/')
    return dict(rounds=panels(t,'res'),table=[])
G={}
BP='https://botolapro.gestfootball.com'
jobs=[('d1',lambda:official(BP,'p4762','p4755')),('d2',lambda:official(BP,'p4765','p4758')),('u21-a',lambda:u21('u21-a')),('u21-nord',lambda:u21('u21-nord')),('u21-sud',lambda:u21('u21-sud'))]
for k,f in jobs:
    try:
        G[k]=f()
    except Exception as e: print('FAIL',k,e)
for y in('u15','u16','u17','u18'):
    try: G.update(youth(y))
    except Exception as e: print('FAIL',y,e)
FB='https://fufem.gestfootball.com'
def women_groups(official,panels,get):
    G={}
    for k,(rid,pid) in {'wd1':('resultats-feminin-d1','programme-feminin-d1'),'wd2':('resultats-feminin-d2','programme-feminin-d2')}.items():
        try: G[k]=official(FB,rid,pid)
        except Exception as e: print('FAIL',k,e)
    for pre,page,nm in [('wam','programmes-resultats-feminin-amateur',None),('wu19','programmes-resultats-feminin-u19',None),('wu16','programmes-resultats-feminin-u16',None),('wu17','programmes-resultats-feminin-u17',None)]:
        try:
            t=get(f'{FB}/fr/{page}/')
            pos=[(m.start(),m.group(1).strip()) for m in re.finditer(r'vc_custom_heading[^>]*>([^<]*)</h2>',t)]
            for i,(a,n) in enumerate(pos):
                b=pos[i+1][0] if i+1<len(pos) else len(t)
                r=[x for x in panels(t[a:b],'res') if x]
                key=pre+'-'+n.lower().replace('groupe ','g').replace(' ','')
                if r: G[key]=dict(rounds=r,table=[])
        except Exception as e: print('FAIL',pre,e)
    return G
G.update(women_groups(official,panels,get))
G={k:v for k,v in G.items() if v['rounds'] and any(r for r in v['rounds'])}
def annotate(groups,now=None):
    import datetime as _d
    now=now or _d.date.today()
    for k,g in groups.items():
        ds=sorted(m['date'] for r in g['rounds'] for m in r if m.get('date'))
        g['season']='2026-27';g['stale']=False
        if ds:
            y,mo=int(ds[-1][:4]),int(ds[-1][5:7])
            g['season']='%d-%02d'%((y,(y+1)%100) if mo>=7 else (y-1,y%100))
            if (now-_d.date.fromisoformat(ds[-1])).days>60 and not any(m['hs'] is None for r in g['rounds'] for m in r): g['stale']=True
    w=[g for k,g in groups.items() if k in('wd1','wd2')]
    if any(g['stale'] for g in w):
        for k,g in groups.items():
            if k[0]=='w' and k not in('wd1','wd2'):
                if not any(m.get('date') for r in g['rounds'] for m in r): g['stale']=True;g['season']='2025-26'
annotate(G)
LOGO_OVR={'UTS':'assets/logos/uts.png'}
for g in G.values():
    for rd in g['rounds']:
        for m in rd:
            if m['home'] in LOGO_OVR: m['hl']=LOGO_OVR[m['home']]
            if m['away'] in LOGO_OVR: m['al']=LOGO_OVR[m['away']]
old=json.load(open('data.json')) if os.path.exists('data.json') else {}
if old.get('groups')!=G and G:
    json.dump(dict(updated=datetime.datetime.utcnow().isoformat()+'Z',groups=G),open('data.json','w'),ensure_ascii=False,separators=(',',':'))
    print('changed',{k:len(v['rounds']) for k,v in G.items()})
else: print('no change')
