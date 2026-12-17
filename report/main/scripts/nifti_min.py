"""Minimal NIfTI-1 reader (numpy only) for report figures."""
import gzip
import struct

import numpy as np

_DTYPES = {2: np.uint8, 4: np.int16, 8: np.int32, 16: np.float32, 64: np.float64, 256: np.int8, 512: np.uint16}


def load(path):
    raw = gzip.open(path).read() if str(path).endswith('.gz') else open(path, 'rb').read()
    end = '<' if struct.unpack('<i', raw[:4])[0] == 348 else '>'
    dim = struct.unpack(end + '8h', raw[40:56])
    dtype = struct.unpack(end + 'h', raw[70:72])[0]
    vox_offset = int(struct.unpack(end + 'f', raw[108:112])[0])
    slope, inter = struct.unpack(end + '2f', raw[112:120])
    srow = np.array(struct.unpack(end + '12f', raw[280:328])).reshape(3, 4)
    shape = tuple(dim[1:1 + dim[0]])
    data = np.frombuffer(raw, dtype=np.dtype(_DTYPES[dtype]).newbyteorder(end),
                         count=int(np.prod(shape)), offset=vox_offset).reshape(shape, order='F')
    data = data.astype(np.float64)
    if slope not in (0.0, 1.0):
        data = data * slope + inter
    affine = np.vstack([srow, [0, 0, 0, 1]])
    return data, affine
