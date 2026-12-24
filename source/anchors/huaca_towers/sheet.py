from PIL import Image,ImageDraw
a=Image.open('../../refs/anchors/huaca/v2.png').convert('RGB').resize((960,600))
ims=[a]+[Image.open(f'log/r_{v}.png').convert('RGB') for v in ('photo','street','ground')]
s=Image.new('RGB',(1920,1200))
for i,(m,n) in enumerate(zip(ims,('PHOTO v2','RENDER photo position','RENDER street','RENDER ground floor'))):
    s.paste(m,((i%2)*960,(i//2)*600)); d=ImageDraw.Draw(s); x,y=(i%2)*960,(i//2)*600+580; d.rectangle([x,y,x+200,y+20],fill=(0,0,0)); d.text((x+6,y+5),n,fill=(255,255,255))
s.save('RENDER_sheet.jpg',quality=90)
