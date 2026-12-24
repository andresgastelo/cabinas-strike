# Run INSIDE Blender (Scripting > Open > Run) on El-Roble/bufito/Cajon.
# Imports sanmiguel_editable174.glb (same folder) and rebuilds Outliner as:
#   WORLD_SAN_MIGUEL > STREETS_174 > ST_072_Calle_Manuel_Estacio > _ROAD/_SIDEWALKS
#                    > ASSETS > ASSET_PLaza... (each asset own collection)
# Edit ONLY Manuel: Outliner search "ST_072" -> select collection/parent.
# Move/rotate/scale parent = whole street; edit _ROAD mesh = asphalt only.
# Every street/asset gets custom props: street_id, osm_name, editable=True.
import bpy, json, os
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else r'C:\AI\roads_radius\editable174'
GLB = os.path.join(HERE, 'sanmiguel_editable174.glb')
REG = json.load(open(os.path.join(HERE, 'registry174.json')))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
bpy.ops.import_scene.gltf(filepath=GLB)
def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent and c.name not in [ch.name for ch in parent.children]:
        parent.children.link(c)
    elif not parent and c.name not in [ch.name for ch in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(c)
    return c
world = coll('WORLD_SAN_MIGUEL_OPEN_WORLD')
streets_c = coll('STREETS_174', world); assets_c = coll('ASSETS', world); terrain_c = coll('TERRAIN', world)
by_name = {o.name: o for o in bpy.data.objects}
for r in REG['streets']:
    sc = coll(r['object_name'], streets_c)          # one collection per street
    for suffix in ('', '_ROAD', '_SIDEWALKS'):
        o = by_name.get(r['object_name'] + suffix)
        if not o: continue
        for c in list(o.users_collection): c.objects.unlink(o)
        sc.objects.link(o)
        o['street_id'] = r['street_id']; o['osm_name'] = r['osm_name']
        o['editable'] = True; o['length_m'] = r['length_m']
    # editable centerline label empty at street centroid (move label alone)
    e = bpy.data.objects.new(r['object_name'] + '_LABEL', None)
    e.location = (r['centroid_m'][0], r['centroid_m'][1], 6); e.empty_display_size = 8
    e['osm_name'] = r['osm_name']; sc.objects.link(e)
for a in REG['assets']:
    ac = coll('ASSET_' + a, assets_c); o = by_name.get('ASSET_' + a)
    if o:
        for c in list(o.users_collection): c.objects.unlink(o)
        ac.objects.link(o); o['asset'] = a; o['editable'] = True
t = by_name.get('TERRAIN_RADIUS')
if t:
    for c in list(t.users_collection): c.objects.unlink(t)
    terrain_c.objects.link(t)
print('EDITABLE174_BLENDER_DONE streets', len(REG['streets']),
      'manuel', REG['manuel_estacio']['object_name'],
      'collections', len(bpy.data.collections), 'objects', len(bpy.data.objects))
