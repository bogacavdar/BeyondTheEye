import sys; sys.path.insert(0, 'D:/Oyunlarım/Beyond The Eye/Fix13/Godot/art/pipeline/grup3')
import hyb, bpy, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
hyb.lib.reset()
o = hyb.load(a[0], float(a[1]))
hyb.cut_below(o, float(a[2]))
co = np.array([v.co[:] for v in o.data.vertices])
np.save(a[3], co)
print('F', len(o.data.polygons), co.min(0).round(2), co.max(0).round(2))
