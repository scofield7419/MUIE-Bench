"""Minimal reader for MUIE-Bench.

    from muie_bench import MUIEBench
    data = MUIEBench("MUIE-Bench", split="test")
    x = data[0]
    image = data.image(x)                       # PIL.Image or None
    masks = data.masks(x, x["entities"][0])     # image: list of H x W bool arrays
                                                # video: {frame index: H x W bool array}

Requires numpy and Pillow. The media archives may be zipped or unzipped.
"""
import io
import json
import os
import zipfile

import numpy as np
from PIL import Image


def decode_rle(rle):
    """Decode a compressed COCO RLE into an H x W bool array."""
    h, w = rle["size"]
    s, counts, p = rle["counts"], [], 0
    while p < len(s):
        x, k, more = 0, 0, True
        while more:
            c = ord(s[p]) - 48
            x |= (c & 0x1F) << (5 * k)
            more = bool(c & 0x20)
            p, k = p + 1, k + 1
            if not more and c & 0x10:
                x |= -1 << (5 * k)
        if len(counts) > 2:
            x += counts[-2]
        counts.append(x)
    values = np.arange(len(counts)) % 2 == 1
    return np.repeat(values, counts).reshape((w, h)).T


class MUIEBench:
    def __init__(self, root, split="test"):
        self.root, self._zips = root, {}
        self.path = os.path.join(root, "annotations", split + ".jsonl")
        self._offsets, pos = [], 0
        with open(self.path, "rb") as f:
            for line in f:
                self._offsets.append(pos)
                pos += len(line)

    def __len__(self):
        return len(self._offsets)

    def __getitem__(self, i):
        with open(self.path, "rb") as f:
            f.seek(self._offsets[i])
            return json.loads(f.readline())

    def __iter__(self):
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                yield json.loads(line)

    def read(self, path):
        """Bytes of a media file, given a path from the annotations."""
        full = os.path.join(self.root, path)
        if os.path.isfile(full):
            with open(full, "rb") as f:
                return f.read()
        top, member = path.split("/", 1)
        if top not in self._zips:
            self._zips[top] = zipfile.ZipFile(os.path.join(self.root, top + ".zip"))
        return self._zips[top].read(member)

    def image(self, x):
        return Image.open(io.BytesIO(self.read(x["image"]["path"]))) if x["image"] else None

    def frames(self, x):
        v = x["video"]
        return [Image.open(io.BytesIO(self.read(f"{v['path']}/{i:02d}.jpg"))) for i in range(v["frames"])] if v else []

    def audio(self, x):
        """FLAC bytes, e.g. soundfile.read(io.BytesIO(data.audio(x)))."""
        return self.read(x["audio"]["path"]) if x["audio"] else None

    @staticmethod
    def masks(x, entity):
        if x["video"]:
            return {int(k): decode_rle(m) for k, m in entity["video_masks"].items()}
        return [decode_rle(m) for m in entity["image_masks"]]
