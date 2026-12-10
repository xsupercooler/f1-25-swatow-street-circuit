"""Clean vectorized BC6H Mode-3 decoder + full mip-chain encoder helper for r35m."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import numpy as np

ROOT = Path(r"D:\Codex\RacingGame")
LAYER_BYTES = 22_369_648


def decode_bc6h_mode3(raw_mip: bytes, size: int) -> np.ndarray:
    """Decode a square DXGI BC6H_UF16 Mode-3 mip `(size, size, 3)` float32 linear HDR."""
    b = np.frombuffer(raw_mip, dtype=np.uint8).reshape(-1, 16)
    modes5 = b[:, 0] & 0x1F
    uniq = set(np.unique(modes5).tolist())
    if not uniq.issubset({3}):
        raise RuntimeError(f"Non-mode-3 BC6H blocks found: {sorted(uniq)[:8]}")
    lo = np.frombuffer(raw_mip, dtype="<u8").reshape(-1, 2)[:, 0]
    hi = np.frombuffer(raw_mip, dtype="<u8").reshape(-1, 2)[:, 1]
    r0 = (lo >> 5) & 0x3FF
    g0 = (lo >> 15) & 0x3FF
    b0 = (lo >> 25) & 0x3FF
    r1 = (lo >> 35) & 0x3FF
    g1 = (lo >> 45) & 0x3FF
    b1 = ((lo >> 55) & 0x1FF) | ((hi & 0x1) << 9)
    w4 = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64], dtype=np.uint32)

    def unq10_raw(e):
        return np.where(e == 0, 0, np.where(e == 1023, 0xFFFF, ((e.astype(np.uint32) << 6) + 32)))

    R0, G0, B0 = unq10_raw(r0), unq10_raw(g0), unq10_raw(b0)
    R1, G1, B1 = unq10_raw(r1), unq10_raw(g1), unq10_raw(b1)
    bw = size // 4
    out = np.empty((bw, bw, 4, 4, 3), dtype=np.float32)
    for p in range(16):
        if p == 0:
            idx = ((hi >> 1) & 0x7).astype(np.uint32)
        else:
            bit_off = 4 + (p - 1) * 4
            idx = ((hi >> bit_off) & 0xF).astype(np.uint32)
        wt = w4[idx]
        rr = (((64 - wt) * R0 + wt * R1 + 32) >> 6)
        gg = (((64 - wt) * G0 + wt * G1 + 32) >> 6)
        bb = (((64 - wt) * B0 + wt * B1 + 32) >> 6)
        out[:, :, p // 4, p % 4, 0] = ((rr * 31) >> 6).astype(np.uint16).view("<f2").astype(np.float32).reshape(bw, bw)
        out[:, :, p // 4, p % 4, 1] = ((gg * 31) >> 6).astype(np.uint16).view("<f2").astype(np.float32).reshape(bw, bw)
        out[:, :, p // 4, p % 4, 2] = ((bb * 31) >> 6).astype(np.uint16).view("<f2").astype(np.float32).reshape(bw, bw)
    return out.transpose(0, 2, 1, 3, 4).reshape(size, size, 3)


def decode_layer_mip(layer_bytes: bytes, mip_level: int = 0) -> np.ndarray:
    """Decode mip `mip_level` (0=4096, 1=2048, 2=1024...) of a 4096x4096 BC6H Mode-3 layer."""
    off = 0
    w = 4096
    for _ in range(mip_level):
        bw = max(1, w // 4)
        off += bw * bw * 16
        w = max(1, w // 2)
    bw = max(1, w // 4)
    return decode_bc6h_mode3(layer_bytes[off : off + bw * bw * 16], w)


_ENC_FN = None

def encode_layer_4k_bc6h(img_4k: np.ndarray) -> bytes:
    """Encode a 4096x4096x3 float32 linear HDR array into full 13-mip BC6H layer bytes (22,369,648 B)."""
    global _ENC_FN
    if _ENC_FN is None:
        spec = importlib.util.spec_from_file_location(
            "r35g_mod_enc_io",
            str(ROOT / "maintenance/shantou-rc06-ea-polish-20261207/rc06_r35g_converged_on_r35f2.py"),
        )
        m_g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m_g)
        _ENC_FN = m_g.encode_full_mip_chain_bc6h
    assert img_4k.shape == (4096, 4096, 3)
    assert np.isfinite(img_4k).all(), "Non-finite values in 4K BC6H input!"
    out = _ENC_FN(img_4k, mips=13)
    assert len(out) == LAYER_BYTES
    return out
