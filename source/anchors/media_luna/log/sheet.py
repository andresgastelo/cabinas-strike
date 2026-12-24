from PIL import Image
L="E:/Cabinas Strike - San Miguel/anchors/media_luna/log/"
S=Image.new("RGB",(1920,1540),(0,0,0))
for i,v in enumerate(("entrance","plaza","south")): S.paste(Image.open(L+f"../RENDER_{v}.png").convert("RGB"),((i%2)*960,(i//2)*540))
S.paste(Image.open(L+"../RENDER_top.png").convert("RGB"),(960,540))
r=Image.open(L+"rect.png").crop((0,0,480,1040)).rotate(90,expand=True)   # north -> left, like the top render
S.paste(r.resize((960,443)),(960,1085))
t=Image.open(L+"../RENDER_top.png").convert("RGB"); S.paste(t,(0,1080-0)) if False else None
S.save(L+"sheet.png")
