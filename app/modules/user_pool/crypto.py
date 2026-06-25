"""
凭证加密辅助函数 — 委托给 app.core.security。
"""

from app.core.security import encrypt, decrypt

__all__ = ["encrypt_credential", "decrypt_credential"]


def encrypt_credential(plaintext: str) -> str:
    """加密凭证字符串（cookie / token）以便存储。"""
    return encrypt(plaintext)


def decrypt_credential(cipherhex: str) -> str:
    """将存储的凭证解密回明文。"""
    return decrypt(cipherhex)
