#!/usr/bin/env python3
"""A flat picture becomes a solid 3D shape, on this machine, free and without an account: TripoSG (MIT) guesses the sides you cannot see.

  tools/triposg/venv/bin/python scripts/picture_to_shape.py <picture> <out.obj> [--seed 1] [--box x0,y0,x1,y1] [--shapes 4] [--fine 8]

It sees the picture at 224 pixels, so a face in a full figure comes out blank: give the head its own run with --box and join the
two in Blender. What comes out is a rough casting without materials; edges, letters, windows and rays are built cleanly on top of it.
The picture needs one thing on a plain background, or a clear background (alpha).
"""
import argparse, sys, time, types
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent / "tools" / "triposg"
sys.path.insert(0, str(HOME / "code"))
sys.modules["diso"] = types.SimpleNamespace(DiffDMC=None)          # needs an NVIDIA card; the surface is pulled out below instead

import cv2, numpy as np, torch                                     # noqa: E402
from PIL import Image                                              # noqa: E402
from skimage import measure                                        # noqa: E402


def cut_out(path, box):
    """The thing on white, with a tenth of air round it: what the model was trained on."""
    im = Image.open(path)
    if im.mode == "RGBA" and np.asarray(im)[..., 3].min() < 250:
        rgb, a = np.asarray(im)[..., :3], np.asarray(im)[..., 3] / 255.
    else:
        rgb = np.asarray(im.convert("RGB")); a = not_background(rgb)
    if box:
        x0, y0, x1, y1 = box; rgb, a = rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]
    ys, xs = np.where(a > .5); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    out = (rgb * a[..., None] + 255 * (1 - a[..., None]))[y0:y1, x0:x1].astype(np.uint8); h, w = out.shape[:2]; side = round(max(h, w) * 1.2)
    sheet = np.full((side, side, 3), 255, np.uint8); sheet[(side - h) // 2:(side - h) // 2 + h, (side - w) // 2:(side - w) // 2 + w] = out
    return Image.fromarray(sheet)


def not_background(rgb):
    """A plain background still has a soft gradient: fit it, and what lies on it is the thing. Dark folds inside stay in, real gaps stay open."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32); h, w = lab.shape[:2]; y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype(np.float32)
    terms = np.stack([x ** i * y ** j for i in range(5) for j in range(5 - i)], -1).reshape(h * w, -1); flat = lab.reshape(-1, 3)
    edge = np.zeros((h, w), bool); edge[:h // 12] = edge[:, :w // 12] = edge[:, -w // 12:] = True; use = edge.ravel()
    for _ in range(8):
        pick = np.flatnonzero(use)[::7]; k = np.linalg.lstsq(terms[pick].astype(float), flat[pick].astype(float), rcond=None)[0]
        far = np.linalg.norm(flat - np.einsum("pt,tc->pc", terms, k), axis=1); use = far < 5
    far = cv2.GaussianBlur(far.reshape(h, w), (0, 0), .8); empty = (far < 11).astype(np.uint8)
    n, spot, st, _ = cv2.connectedComponentsWithStats(empty, connectivity=4); edges = set(np.unique(np.concatenate([spot[0], spot[-1], spot[:, 0], spot[:, -1]]))) - {0}
    open_ = [k for k in range(1, n) if k in edges or st[k, 4] > 60 and far[spot == k].mean() < 6]
    a = (~np.isin(spot, open_)).astype(np.uint8); a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, spot, st, _ = cv2.connectedComponentsWithStats(a, connectivity=8)
    return cv2.GaussianBlur((spot == 1 + int(np.argmax(st[1:, 4]))).astype(np.float32), (0, 0), .6)


def surface(vae, latents, fine=9, first=8, bound=1.005):
    """Ask 'inside or outside' on a coarse grid, then only near the surface on finer ones."""
    dev = latents.device
    def ask(points):
        return torch.cat([vae.decode(latents, sampled_points=points[None, k:k + 400_000].to(dev, latents.dtype), num_chunks=50_000).sample[0, :, 0].float().cpu() for k in range(0, len(points), 400_000)])
    n = 2 ** first; ax = torch.linspace(-bound, bound, n + 1)
    grid = ask(torch.stack(torch.meshgrid(ax, ax, ax, indexing="ij"), -1).view(-1, 3)).view(n + 1, n + 1, n + 1)
    for depth in range(first + 1, fine + 1):
        s = (grid > 0).float()[None, None]; near = torch.nn.functional.max_pool3d(s, 5, 1, 2) - (-torch.nn.functional.max_pool3d(-s, 5, 1, 2)) > 0
        n = 2 ** depth; grid = torch.nn.functional.interpolate(grid[None, None], size=(n + 1,) * 3, mode="trilinear", align_corners=True)[0, 0]
        idx = torch.nonzero(torch.nn.functional.interpolate(near.float(), size=(n + 1,) * 3, mode="nearest")[0, 0] > 0)
        grid[idx[:, 0], idx[:, 1], idx[:, 2]] = ask(idx.float() / n * 2 * bound - bound)
    v, f, _, _ = measure.marching_cubes(grid.numpy(), 0, method="lewiner")
    return v / n * 2 * bound - bound, f


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("picture"); p.add_argument("out"); p.add_argument("--seed", type=int, default=1); p.add_argument("--steps", type=int, default=50); p.add_argument("--guidance", type=float, default=7.0)
    p.add_argument("--box", type=lambda s: tuple(int(x) for x in s.split(","))); p.add_argument("--shapes", type=int, default=1, help="how many tries, each with the next seed"); p.add_argument("--only-cut", action="store_true")
    p.add_argument("--fine", type=int, default=9, help="8 = quick look (30 s less), 9 = full detail")
    a = p.parse_args(); out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    im = cut_out(a.picture, a.box); im.save(out.with_suffix(".seen.png"))
    if a.only_cut:
        return
    from triposg.pipelines.pipeline_triposg import TripoSGPipeline
    import trimesh
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"; t = time.time()
    pipe = TripoSGPipeline.from_pretrained(str(HOME / "weights")).to(dev, torch.float16 if dev == "cuda" else torch.float32); print(f"loaded in {time.time() - t:.0f} s on {dev}", flush=True)
    for k in range(a.shapes):
        t = time.time(); seed = a.seed + k; keep = {}
        def last(pipe_, i, _, kw):
            keep["latents"] = kw["latents"]; return kw
        real, pipe.vae.set_flash_decoder = pipe.vae.set_flash_decoder, lambda: (_ for _ in ()).throw(StopIteration)      # we only want the latents
        try:
            pipe(image=im, generator=torch.Generator("cpu" if dev == "mps" else dev).manual_seed(seed), num_inference_steps=a.steps, guidance_scale=a.guidance, callback_on_step_end=last)
        except (StopIteration, RuntimeError):
            if "latents" not in keep:
                raise
        pipe.vae.set_flash_decoder = real; t1 = time.time()
        with torch.no_grad():
            v, f = surface(pipe.vae, keep["latents"], a.fine, min(8, a.fine))
        m = trimesh.Trimesh(v, f[:, ::-1], process=True); parts = m.split(only_watertight=False)
        m = trimesh.util.concatenate([x for x in parts if len(x.faces) > .002 * len(m.faces)]) if len(parts) > 1 else m
        to = out if a.shapes == 1 else out.with_name(f"{out.stem}-{seed}{out.suffix}"); m.export(to)
        print(f"{to.name}: {len(m.vertices)} points, {len(m.faces)} faces, solid: {m.is_watertight}, {t1 - t:.0f} s to dream it up, {time.time() - t1:.0f} s to pull out the surface", flush=True)


if __name__ == "__main__":
    main()
