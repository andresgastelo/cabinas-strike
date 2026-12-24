import json,sys,collections
d=json.load(open(sys.argv[1],encoding='utf-8'))['elements']
k=collections.Counter()
for e in d:
    t=e.get('tags',{})
    for x in ('building','highway','natural','leisure','landuse','barrier','shop','amenity'):
        if x in t: k[(e['type'],x)]+=1; break
print(len(d)); [print(a,b) for a,b in k.most_common()]
B=[e for e in d if 'building' in e.get('tags',{})]
print('levels',sum('building:levels' in e['tags'] for e in B),'height',sum('height' in e['tags'] for e in B),'named',sum('name' in e['tags'] for e in B))
print('coast',sum(e['tags'].get('natural')=='coastline' for e in d if 'tags' in e))
def near(la,lo,r=0.0012): return sum(1 for e in B if 'bounds' in e and abs(e['bounds']['minlat']-la)<r and abs(e['bounds']['minlon']-lo)<r)
for n,la,lo in [('Estacio117',-12.0862,-77.0865),('Brigida312',-12.0805,-77.0880),('Libreria887',-12.0875,-77.0805),('Tottus',-12.0792,-77.0886),('MercadoLaPaz',-12.0862,-77.0905)]: print(n,'buildings within ~130m:',near(la,lo))
for e in d:
    n=e.get('tags',{}).get('name','')
    if 'Estacio' in n: g=e['geometry']; print(n,g[0],g[-1],len(g))
