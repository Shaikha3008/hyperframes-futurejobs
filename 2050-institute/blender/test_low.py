import sys, time
sys.path.insert(0, '.')
import world as W
import bpy
sc = W.reset()
W.build_campus()
W.build_sky(5, 140, 0.45); W.add_sun(5, 140, 2.4)
cam = W.add_camera(lens=30)
cam.location = (-2, -120, 3.0)
W.look_at(cam, (0, -30, 22))
sc.render.resolution_x = 960; sc.render.resolution_y = 540
sc.cycles.samples = 24
sc.render.filepath = '/tmp/claude-0/s/516520113390/scratchpad/still_low.png'
t0 = time.time(); bpy.ops.render.render(write_still=True); print('render', time.time() - t0)
