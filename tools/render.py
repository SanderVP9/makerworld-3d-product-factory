"""Studiorender van een model, rechtstreeks uit de STL. Geen Fusion, geen AI-beeldgenerator, alleen numpy.

  python tools/render.py MW-0001                       vier hoeken in de renders-map van het product
  python tools/render.py MW-0001 --view hero --color oranje
  python tools/render.py --stl model.stl --out beeld.png

De render is een berekend beeld van de vorm, geen foto van een print. Bestaande beelden worden nooit
overschreven: een tweede keer renderen geeft _r02, enzovoort.
"""
import argparse, math, os, struct, sys, time, zlib
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import factory

COLORS = {"blauw": "#2467c9", "oranje": "#f26a1b", "rood": "#c8262c", "groen": "#1f9d55",
          "geel": "#f2b705", "wit": "#e9e9e6", "grijs": "#8b9096", "zwart": "#26272a"}
# draaiing rond de verticale as en hoogte van de camera, in graden
VIEWS = {"hero": (-40, 32), "andere-kant": (140, 32), "laag": (-20, 14), "boven": (0, 82)}
BG_TOP, BG_BOTTOM = "#dfe2e6", "#f4f4f2"
LEAF = 12


# ---------- invoer en uitvoer ----------

def read_stl(path):
    raw = Path(path).read_bytes()
    if len(raw) >= 84 and 84 + 50 * struct.unpack_from("<I", raw, 80)[0] == len(raw):
        rec = np.frombuffer(raw, np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), offset=84)
        tri = rec["v"].reshape(-1, 3, 3).astype(np.float64)
    else:
        nums = [line.split()[1:4] for line in raw.decode("utf-8", "replace").splitlines()
                if line.strip().startswith("vertex")]
        tri = np.array(nums, dtype=np.float64).reshape(-1, 3, 3)
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    tri = tri[area > 1e-9]
    if not len(tri):
        factory.die(f"{path}: geen bruikbare driehoeken")
    return tri


def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "xb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def free_path(path):
    n, out = 2, path
    while out.exists():
        out = path.with_name(f"{path.stem}_r{n:02d}{path.suffix}")
        n += 1
    return out


# ---------- geometrie ----------

def rotate(tri, degrees):
    for axis, deg in enumerate(degrees):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        i, j = (axis + 1) % 3, (axis + 2) % 3
        m = np.eye(3)
        m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
        tri = tri @ m.T
    return tri


def corner_normals(tri, crease_deg=35):
    """Gladde normalen op ronde vlakken, scherpe randen blijven scherp."""
    face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    unit = face / np.linalg.norm(face, axis=1, keepdims=True)
    _, vid = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0, return_inverse=True)
    vid = vid.reshape(-1)
    order = np.argsort(vid, kind="stable")
    out = np.zeros((len(tri) * 3, 3))
    limit = math.cos(math.radians(crease_deg))
    for group in np.split(order, np.flatnonzero(np.diff(vid[order])) + 1):
        faces = group // 3
        use = (unit[faces] @ unit[faces].T) > limit
        n = use @ face[faces]
        out[group] = n / np.linalg.norm(n, axis=1, keepdims=True)
    return out.reshape(-1, 3, 3)


class BVH:
    def __init__(self, tri, normals):
        self.nodes, order = [], []
        self._build(tri, np.arange(len(tri)), tri.mean(axis=1), order)
        t = tri[order].astype(np.float32)
        self.v0, self.e1, self.e2 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        self.n = normals[order].astype(np.float32)

    def _build(self, tri, idx, centers, order):
        lo, hi = tri[idx].min(axis=(0, 1)), tri[idx].max(axis=(0, 1))
        node = [lo.astype(np.float32) - 1e-4, hi.astype(np.float32) + 1e-4, None, None]
        self.nodes.append(node)
        me = len(self.nodes) - 1
        if len(idx) <= LEAF:
            node[2], node[3] = -1, (len(order), len(order) + len(idx))
            order.extend(idx.tolist())
            return me
        axis = int(np.argmax(np.ptp(centers[idx], axis=0)))
        idx = idx[np.argsort(centers[idx, axis], kind="stable")]
        half = len(idx) // 2
        node[2] = self._build(tri, idx[:half], centers, order)
        node[3] = self._build(tri, idx[half:], centers, order)
        return me

    def trace(self, origin, direction, any_hit=False):
        """Dichtstbijzijnde treffer per straal: afstand, driehoek, u, v."""
        count = len(origin)
        best = np.full(count, np.inf, np.float32)
        hit = np.full(count, -1, np.int32)
        bu, bv = np.zeros(count, np.float32), np.zeros(count, np.float32)
        safe = np.where(np.abs(direction) < 1e-9, 1e-9, direction)
        inv = 1.0 / safe
        stack = [(0, np.arange(count))]
        while stack:
            ni, rays = stack.pop()
            lo, hi, left, right = self.nodes[ni]
            if any_hit:
                rays = rays[hit[rays] < 0]
            o, i = origin[rays], inv[rays]
            t1, t2 = (lo - o) * i, (hi - o) * i
            near = np.minimum(t1, t2).max(axis=1)
            far = np.maximum(t1, t2).min(axis=1)
            rays = rays[(far >= np.maximum(near, 0)) & (near < best[rays])]
            if not len(rays):
                continue
            if left >= 0:
                stack.append((right, rays))
                stack.append((left, rays))
                continue
            a, b = right
            d, o = direction[rays][:, None, :], origin[rays][:, None, :]
            e1, e2 = self.e1[a:b][None], self.e2[a:b][None]
            p = cross(d, e2)
            det = (e1 * p).sum(-1)
            idet = 1.0 / np.where(np.abs(det) < 1e-12, 1e-12, det)
            s = o - self.v0[a:b][None]
            u = (s * p).sum(-1) * idet
            q = cross(s, e1)
            v = (d * q).sum(-1) * idet
            t = (e2 * q).sum(-1) * idet
            ok = (np.abs(det) > 1e-12) & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-3)
            t = np.where(ok, t, np.inf)
            k = np.argmin(t, axis=1)
            row = np.arange(len(rays))
            closer = t[row, k] < best[rays]
            r, row, k = rays[closer], row[closer], k[closer]
            best[r], hit[r], bu[r], bv[r] = t[row, k], a + k, u[row, k], v[row, k]
        return best, hit, bu, bv

    def occluded(self, origin, direction):
        return self.trace(origin, direction, any_hit=True)[1] >= 0


def cross(a, b):
    return np.stack((a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1],
                     a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2],
                     a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]), axis=-1)


# ---------- licht en camera ----------

def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def linear(hex_color):
    text = COLORS.get(hex_color.lower(), hex_color).lstrip("#")
    if len(text) != 6:
        factory.die(f"onbekende kleur '{hex_color}'; kies {', '.join(COLORS)} of #rrggbb")
    c = np.array([int(text[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def sphere_sample(u1, u2):
    z = 1 - 2 * u1
    r = np.sqrt(np.maximum(0, 1 - z * z))
    return np.stack((r * np.cos(2 * np.pi * u2), r * np.sin(2 * np.pi * u2), z), axis=1)


def make_camera(tri, azimuth, elevation, width, height, fov_deg=24, margin=1.22):
    az, el = math.radians(azimuth), math.radians(elevation)
    back = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    right = np.array([math.cos(az), math.sin(az), 0.0])
    up = np.cross(back, right)
    pts = tri.reshape(-1, 3)
    target = (pts.min(axis=0) + pts.max(axis=0)) / 2
    tan_y = math.tan(math.radians(fov_deg) / 2)
    tan_x = tan_y * width / height
    for _ in range(3):  # kleinste afstand waarbij alles in beeld is, dan het beeld centreren
        rel = pts - target
        x, y, z = rel @ right, rel @ up, rel @ back
        dist = max((z + np.abs(x) * margin / tan_x).max(), (z + np.abs(y) * margin / tan_y).max())
        sx, sy = x / (dist - z), y / (dist - z)
        target = target + right * (sx.max() + sx.min()) / 2 * dist + up * (sy.max() + sy.min()) / 2 * dist
    return tuple(a.astype(np.float32) for a in (target + back * dist, -back, right, up)) + (tan_x, tan_y)


# ---------- renderen ----------

SCENE = None


def init_worker(scene):
    global SCENE
    SCENE = scene


def render_rows(rows):
    """Rendert een band van rijen. Elk monster: een kijkstraal, een schaduwstraal en een omgevingsstraal."""
    s = SCENE
    y0, y1 = rows
    width, height, samples = s["width"], s["height"], s["samples"]
    bvh, albedo, cam = s["bvh"], s["albedo"], s["camera"]
    eye, forward, right, up, tan_x, tan_y = cam
    rng = np.random.default_rng(1000 + y0)
    px, py = np.meshgrid(np.arange(width), np.arange(y0, y1))
    px, py = px.reshape(-1).astype(np.float32), py.reshape(-1).astype(np.float32)
    count = len(px)
    total = np.zeros((count, 3), np.float32)        # licht van het model
    shade_sum = np.zeros(count, np.float32)         # schaduw op de vloer en achtergrond (1 = vrij)
    open_count = np.zeros(count, np.float32)        # aantal monsters naast het model
    shift = rng.random((count, 6), np.float32)
    steps = np.array([0.7548777, 0.5698403, 0.8191725, 0.6710436, 0.5497005, 0.4302598], np.float32)
    # lichten staan vast ten opzichte van de camera, zodat elke hoek even goed belicht is
    back = -forward
    flat = unit(np.array([back[0], back[1], 0], np.float32) if abs(forward[2]) < 0.99 else -up)
    key = unit(flat * 0.35 - right * 0.75 + np.array([0, 0, 1.05], np.float32))
    fill = unit(flat * 0.65 + right * 0.85 + np.array([0, 0, 0.35], np.float32))
    rim = unit(-flat * 0.8 + right * 0.45 + np.array([0, 0, 0.6], np.float32))

    for i in range(samples):
        u = (shift + steps * i) % 1.0
        sx = ((px + u[:, 0]) / width * 2 - 1) * tan_x
        sy = (1 - (py + u[:, 1]) / height * 2) * tan_y
        d = unit(forward + right * sx[:, None] + up * sy[:, None]).astype(np.float32)
        origin = np.broadcast_to(eye, d.shape)
        dist, tri, bu, bv = bvh.trace(origin, d)
        shade_full = np.ones(count, np.float32)

        floor = np.flatnonzero((tri < 0) & (d[:, 2] < -1e-4))
        obj = np.flatnonzero(tri >= 0)
        active = np.concatenate((obj, floor))
        if len(active):
            n_obj = len(obj)
            t = np.concatenate((dist[obj], -eye[2] / d[floor, 2]))
            point = eye + d[active] * t[:, None]
            normal = np.zeros_like(point)
            normal[n_obj:, 2] = 1
            if n_obj:
                f = bvh.n[tri[obj]]
                a, b = bu[obj][:, None], bv[obj][:, None]
                normal[:n_obj] = unit(f[:, 0] * (1 - a - b) + f[:, 1] * a + f[:, 2] * b)
                flip = (normal[:n_obj] * d[obj]).sum(1) > 0
                normal[:n_obj][flip] *= -1
            start = point + normal * 2e-2
            # schaduw van een zachte, grote lamp
            jitter = sphere_sample(u[active, 2], u[active, 3]).astype(np.float32)
            to_key = unit(key + jitter * 0.38)
            lit = np.maximum((normal * to_key).sum(1), 0)
            lit[lit > 0] *= ~bvh.occluded(start[lit > 0], to_key[lit > 0])
            # omgevingslicht en indirect licht
            amb = unit(normal + sphere_sample(u[active, 4], u[active, 5]) * 0.999).astype(np.float32)
            a_dist, a_tri, _, _ = bvh.trace(start, amb)
            open_sky = a_tri < 0

            if len(floor):
                reach = max(s["size"] * 0.9, 1.0)
                near = np.where(open_sky[n_obj:], 1.0, np.clip(a_dist[n_obj:] / reach, 0, 1))
                sun = lit[n_obj:] / max(key[2], 0.2)
                shade = 0.42 * near + 0.58 * np.clip(sun, 0, 1.15)
                shade_full[floor] = np.minimum(shade, 1.0)
            if n_obj:
                nn, view = normal[:n_obj], -d[obj]
                sky = np.where(amb[:n_obj, 2] > 0, 0.55 + 0.45 * amb[:n_obj, 2], 0.5 + 0.15 * amb[:n_obj, 2])
                ambient = np.where(open_sky[:n_obj], sky, 0.18)
                diffuse = 0.50 * ambient + 0.78 * lit[:n_obj]
                diffuse += 0.20 * np.maximum(nn @ fill, 0) + 0.12 * np.maximum(nn @ rim, 0)
                half = unit(to_key[:n_obj] + view)
                spec = 0.16 * np.maximum((nn * half).sum(1), 0) ** 28 * (lit[:n_obj] > 0)
                fresnel = 0.04 + 0.96 * (1 - np.clip((nn * view).sum(1), 0, 1)) ** 5
                mirror = d[obj] - 2 * (d[obj] * nn).sum(1, keepdims=True) * nn
                env = np.clip(0.45 + 0.55 * mirror[:, 2], 0.15, 1.0)
                sheen = fresnel * env * 0.35 * open_sky[:n_obj]
                # hoge waarden per monster zacht afvlakken, anders kartelen lichte randen
                total[obj] += soft(albedo * diffuse[:, None] + (spec + sheen)[:, None])
        miss = tri < 0
        shade_sum[miss] += shade_full[miss]
        open_count += miss
    shape = (y1 - y0, width)
    return y0, total.reshape(*shape, 3), shade_sum.reshape(shape), open_count.reshape(shape)


def soft(c):
    return np.where(c > 0.8, 0.8 + 0.2 * np.tanh((c - 0.8) / 0.2), c)


def blur(a, sigma):
    r = int(3 * sigma) + 1
    g = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    for axis in (0, 1):
        pad = np.pad(a, [(r, r) if i == axis else (0, 0) for i in (0, 1)], mode="edge")
        a = sum(w * np.take(pad, range(j, j + a.shape[axis]), axis=axis) for j, w in enumerate(g))
    return a


def compose(total, shade_sum, open_count, samples):
    """Voegt model en achtergrond samen. Alleen de schaduw krijgt ruisonderdrukking, het model blijft scherp."""
    height, width = open_count.shape
    weight = blur(open_count, width / 700)
    shade = blur(shade_sum, width / 700) / np.maximum(weight, 1e-6)
    top, bottom = linear(BG_TOP), linear(BG_BOTTOM)
    k = np.clip((np.arange(height) + 0.5) / height * 1.25, 0, 1)[:, None]
    backdrop = (top + (bottom - top) * k)[:, None, :] * np.minimum(shade, 1)[..., None]
    color = (total + soft(backdrop) * open_count[..., None]) / samples
    noise = np.random.default_rng(1).random((height, width, 1))  # tegen banden in het verloop
    return np.clip(srgb(color) * 255 + noise, 0, 255).astype(np.uint8)


def render(tri, view, color, width, height, samples, jobs):
    azimuth, elevation = VIEWS[view]
    tri = tri - np.array([*((tri.min(axis=(0, 1)) + tri.max(axis=(0, 1)))[:2] / 2), tri[..., 2].min()])
    scene = {"bvh": BVH(tri, corner_normals(tri)), "albedo": linear(color), "width": width, "height": height,
             "samples": samples, "size": float(np.ptp(tri.reshape(-1, 3), axis=0).max()) / 3,
             "camera": make_camera(tri, azimuth, elevation, width, height)}
    bands = [(y, min(y + 16, height)) for y in range(0, height, 16)]
    total = np.zeros((height, width, 3), np.float32)
    shade_sum, open_count = np.zeros((height, width), np.float32), np.zeros((height, width), np.float32)

    def place(done):
        for y, t, sh, n in done:
            total[y:y + len(t)], shade_sum[y:y + len(t)], open_count[y:y + len(t)] = t, sh, n

    if jobs == 1:
        init_worker(scene)
        place(map(render_rows, bands))
    else:
        with Pool(jobs, init_worker, (scene,)) as pool:
            place(pool.imap_unordered(render_rows, bands))
    return compose(total, shade_sum, open_count, samples)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("id", nargs="?", help="productnummer, zoals MW-0001")
    p.add_argument("--stl", type=Path, help="los STL-bestand in plaats van een product")
    p.add_argument("--out", type=Path, help="doelbestand (alleen met --stl)")
    p.add_argument("--view", choices=[*VIEWS, "alle"], help="standaard: alle (product) of hero (--stl)")
    p.add_argument("--color", default="blauw", help=f"{', '.join(COLORS)} of #rrggbb")
    p.add_argument("--size", default="1600x1200", help="breedte x hoogte in pixels")
    p.add_argument("--samples", type=int, default=64, help="meer is minder ruis en langzamer")
    p.add_argument("--rotate", default="0,0,0", help="model eerst draaien, graden om x,y,z")
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    a = p.parse_args()
    if bool(a.id) == bool(a.stl):
        factory.die("geef precies een van beide: een productnummer of --stl")
    try:
        width, height = (int(v) for v in a.size.lower().split("x"))
        angles = [float(v) for v in a.rotate.split(",")]
        assert width > 0 and height > 0 and len(angles) == 3 and a.samples > 0 and a.jobs > 0
    except (ValueError, AssertionError):
        factory.die("--size is bijvoorbeeld 1600x1200, --rotate bijvoorbeeld 90,0,0; samples en jobs minstens 1")
    linear(a.color)

    view = a.view or ("alle" if a.id else "hero")
    views = list(VIEWS) if view == "alle" else [view]
    if a.id:
        if a.out:
            factory.die("--out werkt alleen met --stl")
        _, folder, data = factory.find(a.id)
        base = factory.doc_base(data)
        stl = folder / "STL" / f"{base}.stl"
        targets = {v: folder / "renders" / f"{base}_studio_{v}_{a.color.lstrip('#').lower()}.png" for v in views}
    else:
        stl = a.stl
        out = a.out or stl.with_name(stl.stem + "_studio.png")
        targets = {v: out if len(views) == 1 else out.with_name(f"{out.stem}_{v}.png") for v in views}
    if not stl.is_file():
        factory.die(f"{stl} bestaat niet")

    tri = rotate(read_stl(stl), angles)
    for v in views:
        start = time.time()
        image = render(tri, v, a.color, width, height, a.samples, a.jobs)
        path = free_path(targets[v])
        write_png(path, image)
        print(f"{path}  ({time.time() - start:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
