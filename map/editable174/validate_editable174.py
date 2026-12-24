#!/usr/bin/env python3
"""Proof: parse GLB, assert 174 individually editable streets + assets."""
import json, struct, os, sys
BASE=os.path.dirname(os.path.abspath(__file__))
data=open(os.path.join(BASE,'sanmiguel_editable174.glb'),'rb').read()
assert data[:4]==b'glTF'
ln=struct.unpack('<I',data[12:16])[0]
g=json.loads(data[20:20+ln])
nodes=g['nodes']; names=[n['name'] for n in nodes]
streets=[n for n in nodes if n.get('extras',{}).get('street_id')]
assets=[n for n in nodes if n['name'].startswith('ASSET_')]
manuel=[n for n in streets if n['extras']['osm_name']=='Calle Manuel Estacio']
assert len(streets)==174, len(streets)
assert len({n['name'] for n in streets})==174
assert len(manuel)==1 and manuel[0]['name']=='ST_072_Calle_Manuel_Estacio'
kids=[nodes[i]['name'] for i in manuel[0]['children']]
assert kids==['ST_072_Calle_Manuel_Estacio_SIDEWALKS','ST_072_Calle_Manuel_Estacio_ROAD'], kids
for n in streets:
    assert len(n['children'])==2 and n['extras']['editable'] is True
reg=json.load(open(os.path.join(BASE,'registry174.json')))
assert len(reg['streets'])==174 and reg['manuel_estacio']['object_name']==manuel[0]['name']
print(f"VALIDATE_OK streets=174 assets={len(assets)} nodes={len(nodes)} meshes={len(g['meshes'])} "
      f"manuel={manuel[0]['name']} children={kids} glb_bytes={len(data)}")
