from PIL import Image, ImageDraw
R="E:/Cabinas Strike - San Miguel/"
im=Image.open(R+"refs/satellite/sat_r3c2.png").convert("RGB")
P=lambda x,y:(800+.857*(x-653),500-.857*(y+1271))
site=[P(*p) for p in [[923.1,-948.3],[954.7,-965.2],[910.9,-1047.5],[879.9,-1031.2]]]
a=im.crop((940,190,1100,340)).resize((960,900),3)
b=a.copy();d=ImageDraw.Draw(b)
d.polygon([((u-940)*6,(v-190)*6) for u,v in site],outline=(255,0,0))
c=im.crop((820,100,1240,460)).resize((840,720),3)
S=Image.new("RGB",(1920,1660),(0,0,0));S.paste(a,(0,0));S.paste(b,(960,0));S.paste(c,(0,900))
S.save(R+"anchors/media_luna/log/sat_crop.png")
