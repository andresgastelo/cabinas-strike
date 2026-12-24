# pixel (1600x1000, vfov 90, pitch 6, cam 2.5 m) -> (u,z) on the plane Y=D of the local frame. Facade heading 206.5.
import math
FH = 206.5
def uz(view, px, py, Y):
    head = {'front':183,'left':128,'right':238,'across':3}[view]
    h = math.radians(90 - (head - FH)); p = math.radians(6)
    x = (px-800)/500; v = (500-py)/500; f = math.cos(p)-v*math.sin(p); up = math.sin(p)+v*math.cos(p)
    dx = math.cos(h)*f + math.sin(h)*x; dy = math.sin(h)*f - math.cos(h)*x
    t = Y/dy
    return (round(t*dx,2), round(2.5+t*up,2)) if t > 0 else None
