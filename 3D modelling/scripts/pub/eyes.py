# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""What can be seen from inside the house. walk.py ("ways") hands over the house as triangles and a crowd of eyes: where people stand, and where the free camera can float, down to the floor. From every eye the graphics chip draws the whole room around it, each face in its own number; what shows up in no drawing is left out of the browser version.

    tools/venv/bin/python scripts/pub/eyes.py <folder of walk.py> [pixels a side, 448]
"""
import os, sys, time
import moderngl, numpy as np

out = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 448; d = np.load(os.path.join(out, "eyes.npz")); P, face, eyes, free, count = (d[q] for q in ("P", "face", "eyes", "free", "count")); t0 = time.time()
gl = moderngl.create_standalone_context(require=410); n = len(P); side = int(np.ceil(np.sqrt(n))); wide, high = 3 * N, 2 * N
draw = gl.program(vertex_shader="#version 410\nin vec3 p;uniform mat4 m;void main(){gl_Position=m*vec4(p,1.);}", fragment_shader="#version 410\nout uint id;void main(){id=uint(gl_PrimitiveID)*2u+(gl_FrontFacing?2u:3u);}")
tell = gl.program(vertex_shader="#version 410\nuniform usampler2D ids;uniform int wide,side;out vec2 c;void main(){uint v=texelFetch(ids,ivec2(gl_VertexID%wide,gl_VertexID/wide),0).r;int k=int(v>>1u)-1;c=(v&1u)==0u?vec2(1.,0.):vec2(0.,1.);gl_PointSize=1.;gl_Position=v<2u?vec4(2.,2.,2.,1.):vec4((vec2(k%side,k/side)+.5)/float(side)*2.-1.,0.,1.);}", fragment_shader="#version 410\nin vec2 c;out vec2 o;void main(){o=c;}")
peek = gl.program(vertex_shader="#version 410\nvoid main(){gl_Position=vec4(vec2(gl_VertexID%2,gl_VertexID/2)*4.-1.,0.,1.);}", fragment_shader="#version 410\nuniform usampler2D ids;uniform vec2 much;out float o;void main(){uint v=texelFetch(ids,ivec2(gl_FragCoord.xy*much),0).r;o=v<2u?0.:(v&1u)==0u?.5:1.;}")      # a quick look: does this eye sit inside a thing?
wipe = gl.program(vertex_shader="#version 410\nvoid main(){gl_Position=vec4(vec2(gl_VertexID%2,gl_VertexID/2)*4.-1.,0.,1.);}", fragment_shader="#version 410\nout uint o;void main(){o=0u;}")      # a number cannot be wiped with a colour
ids = gl.texture((wide, high), 1, dtype="u4"); ids.filter = (moderngl.NEAREST,) * 2; room = gl.framebuffer([ids], gl.depth_renderbuffer((wide, high))); seen = gl.texture((side, side), 2, dtype="f2"); book = gl.framebuffer([seen]); book.clear(); small = gl.texture((48, 32), 1, dtype="f1"); glance = gl.framebuffer([small])
house = gl.vertex_array(draw, [(gl.buffer(P.astype("f4").tobytes()), "3f", "p")]); dots, tri, blank = (gl.vertex_array(q, []) for q in (tell, peek, wipe))
tell["wide"], tell["side"] = wide, side; peek["much"] = (wide / 48, high / 32)
near, far = .012, 260.; proj = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -(far + near) / (far - near), -2 * far * near / (far - near)], [0, 0, -1, 0]], float)
LOOK = [((1, 0, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)), ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))]; turn = []
for f, u in LOOK: f, u = np.array(f, float), np.array(u, float); r = np.cross(f, u); R = np.eye(4); R[:3, :3] = np.stack([r, u, -f]); turn.append(proj @ R)
inside = 0
for i, e in enumerate(eyes):
    room.use(); room.clear(); gl.disable(moderngl.DEPTH_TEST); gl.viewport = (0, 0, wide, high); blank.render(moderngl.TRIANGLES, 3); gl.enable_only(moderngl.DEPTH_TEST); T = np.eye(4); T[:3, 3] = -e
    for q in range(6): gl.viewport = (q % 3 * N, q // 3 * N, N, N); draw["m"].write((turn[q] @ T).T.astype("f4").tobytes()); house.render(moderngl.TRIANGLES)
    ids.use(0); gl.disable(moderngl.DEPTH_TEST)
    if free[i]:
        glance.use(); gl.viewport = (0, 0, 48, 32); tri.render(moderngl.TRIANGLES, 3); v = np.frombuffer(glance.read(components=1), np.uint8)
        if (v > 200).sum() > .22 * max(1, (v > 60).sum()): inside += 1; continue
    book.use(); gl.viewport = (0, 0, side, side); gl.enable_only(moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE); gl.blend_func = moderngl.ONE, moderngl.ONE; dots.render(moderngl.POINTS, wide * high)
    if i % 200 == 199: gl.finish(); print("EYES", f"{time.time() - t0:.0f} s", i + 1, "of", len(eyes), "inside something", inside, flush=True)
c = np.frombuffer(seen.read(), np.float16).reshape(-1, 2)[:n].astype(np.float32); ok = np.zeros(int(count), np.uint8); front, back = (np.bincount(face, c[:, q], int(count)) for q in (0, 1)); ok[back > 0] = 2; ok[(front > 0) & (front >= .25 * back)] = 1
np.save(os.path.join(out, "seen.npy"), ok); print("EYES", f"{time.time() - t0:.0f} s", "seen", int((ok > 0).sum()), "of", len(ok), "only from behind", int((ok == 2).sum()), "eyes inside something", inside)
