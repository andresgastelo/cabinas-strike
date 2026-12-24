import bpy
from pathlib import Path
def sheet(files,out,cols=6,cell=340):
    rows=(len(files)+cols-1)//cols; W,H=cols*cell,rows*cell
    img=bpy.data.images.new(Path(out).stem,W,H,alpha=False)
    px=[0.227,0.255,0.29,1.0]*(W*H)
    for i,p in enumerate(files):
        im=bpy.data.images.load(str(p),check_existing=False); im.scale(cell,cell)
        sp=list(im.pixels); cx=(i%cols)*cell; cy=H-((i//cols)+1)*cell
        for y in range(cell):
            b=((cy+y)*W+cx)*4; px[b:b+cell*4]=sp[y*cell*4:y*cell*4+cell*4]
        bpy.data.images.remove(im)
    img.pixels=px; img.filepath_raw=str(out); img.file_format='JPEG'; img.save()
    print('CONTACT',out,len(files),W,H)
proof=Path(r'C:\AI\final_v6\proof'); Path(r'C:\AI\audit').mkdir(exist_ok=True)
allf=sorted(proof.glob('*.png'))
sheet(allf,r'C:\AI\audit\contact_v6.jpg',6)
sheet([p for p in allf if p.name.startswith(('npc_','veh_','prop_'))],r'C:\AI\audit\contact_v6_batch2.jpg',6)
sheet([p for p in allf if p.name.startswith(('char_','wpn_'))],r'C:\AI\audit\contact_v6_core.jpg',5)
print('CONTACT_V6_DONE')
