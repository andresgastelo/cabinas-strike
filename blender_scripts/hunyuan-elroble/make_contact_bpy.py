import bpy
from pathlib import Path
def sheet(src,out,cols=5,cell=360):
    files=sorted(Path(src).glob('*.png')); rows=(len(files)+cols-1)//cols
    W,H=cols*cell,rows*cell
    img=bpy.data.images.new(out,W,H,alpha=False)
    px=[0.12,0.13,0.15,1.0]*(W*H)
    for i,p in enumerate(files):
        im=bpy.data.images.load(str(p),check_existing=False); im.scale(cell,cell)
        src_px=list(im.pixels); cx=(i%cols)*cell; cy=H-((i//cols)+1)*cell
        for y in range(cell):
            base=((cy+y)*W+cx)*4; sbase=y*cell*4
            px[base:base+cell*4]=src_px[sbase:sbase+cell*4]
        bpy.data.images.remove(im)
    img.pixels=px; img.filepath_raw=str(out); img.file_format='JPEG'; img.save()
    print('CONTACT',out,len(files),W,H)
Path(r'C:\AI\audit').mkdir(exist_ok=True)
sheet(r'C:\AI\final_v5\proof',r'C:\AI\audit\contact_v5.jpg',5)
sheet(r'C:\AI\final_batch2\proof',r'C:\AI\audit\contact_batch2.jpg',6)
print('CONTACTS_DONE')
