#!/usr/bin/python
# -*- coding: utf-8 -*-

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from application.settings import SECRET_KEY


def _fernet() -> Fernet:
    digest = hashlib.sha256(SECRET_KEY.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    return _fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return _fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return None


def hash_secret(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def secret_prefix(value: str | None) -> str | None:
    if not value:
        return None
    return value[:8]


def mask_secret(prefix: str | None) -> str | None:
    if not prefix:
        return None
    return f"{prefix}***"
