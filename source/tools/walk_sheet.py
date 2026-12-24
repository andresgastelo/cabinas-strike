import os,sys
from PIL import Image
R='E:/Cabinas Strike - San Miguel/refs/';N=sys.argv[1].split(',');S=Image.new('RGB',(1920,540*((len(N)+1)//2)))
for i,n in enumerate(N):
    f=R+f'walk_{n}.png'
    if os.path.exists(f): S.paste(Image.open(f).convert('RGB').resize((960,540)),(i%2*960,i//2*540))
S.save(R+'walk_sheet.png')
