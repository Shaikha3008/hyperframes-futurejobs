import sys, time, math
sys.path.insert(0, '.')
import world as W
import bpy
dusk = len(sys.argv) > 1 and sys.argv[-1] == 'dusk'
sc = W.reset()
t0 = time.time()
W.build_campus(dusk=dusk)
if dusk:
    W.build_sky(-3.5, 200, 0.6, dusk=True)
else:
    W.build_sky(5, 140, 0.45)
    W.add_sun(5, 140, 2.4)
cam = W.add_camera(lens=28)
cam.location = (22, -250, 9)
W.look_at(cam, (0, 0, 62))
print('build', time.time() - t0)
sc.render.resolution_x = 960; sc.render.resolution_y = 540
sc.cycles.samples = 32
sc.render.filepath = f'/tmp/claude-0/s/516520113390/scratchpad/still_{"dusk" if dusk else "day"}.png'
t0 = time.time(); bpy.ops.render.render(write_still=True); print('render', time.time() - t0)
