"""
用于敏感凭据存储的 AES-256 加密/解密。

使用 CBC 模式，随机 IV 前置在密文中。
密钥从设置中读取（32 字节，十六进制编码）。
"""

import os

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from app.core.config import get_settings

settings = get_settings()
_AES_KEY = bytes.fromhex(settings.AES_SECRET_KEY)  # 32 字节 → AES-256


def encrypt(plaintext: str) -> str:
    """加密明文 → hex(IV + 密文)。"""
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(_AES_KEY), modes.CBC(iv))
    encryptor = cipher.encryptor()
    # PKCS7 填充
    padded = _pad(plaintext.encode("utf-8"), 16)
    ct = encryptor.update(padded) + encryptor.finalize()
    return (iv + ct).hex()


def decrypt(cipherhex: str) -> str:
    """解密 hex(IV + 密文) → 明文。"""
    raw = bytes.fromhex(cipherhex)
    iv, ct = raw[:16], raw[16:]
    cipher = Cipher(algorithms.AES(_AES_KEY), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded = decryptor.update(ct) + decryptor.finalize()
    return _unpad(padded).decode("utf-8")


def _pad(data: bytes, block_size: int) -> bytes:
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len] * pad_len)


def _unpad(data: bytes) -> bytes:
    pad_len = data[-1]
    if pad_len < 1 or pad_len > 16:
        raise ValueError("填充数据无效")
    return data[:-pad_len]
