from PIL import Image
import os
H = os.path.dirname(os.path.abspath(__file__)); S = Image.new('RGB', (1400, 788), 'white')
for i, n in enumerate(('cine', 'west', 'garden', 'ripley')):
    S.paste(Image.open(H+'/RENDER_'+n+'.png').convert('RGB').resize((700, 394)), (i % 2*700, i//2*394))
S.save(H+'/log/sheet3.jpg', quality=90)
