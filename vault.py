import ctypes as ct
from ctypes import wintypes as w
import hashlib


class Credential(ct.Structure):
    _fields_ = [
        ("Flags", w.DWORD),
        ("Type", w.DWORD),
        ("TargetName", w.LPWSTR),
        ("Comment", w.LPWSTR),
        ("LastWritten", w.FILETIME),
        ("CredentialBlobSize", w.DWORD),
        ("CredentialBlob", ct.c_void_p),
        ("Persist", w.DWORD),
        ("AttributeCount", w.DWORD),
        ("Attributes", ct.c_void_p),
        ("TargetAlias", w.LPWSTR),
        ("UserName", w.LPWSTR),
    ]


api = ct.WinDLL("advapi32", use_last_error=True)
ptr = ct.POINTER(Credential)
api.CredReadW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ct.POINTER(ptr)]
api.CredFree.argtypes = [ct.c_void_p]
api.CredFree.restype = None
api.CredWriteW.argtypes = [ptr, w.DWORD]
api.CredDeleteW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD]


def target(url):
    return "AnimaPromptDesk/" + hashlib.sha256(url.encode()).hexdigest()


def read(url):
    obj = ptr()
    if not api.CredReadW(target(url), 1, 0, ct.byref(obj)):
        if ct.get_last_error() == 1168:
            return ""
        raise ct.WinError(ct.get_last_error())
    try:
        c = obj.contents
        return ct.string_at(c.CredentialBlob, c.CredentialBlobSize).decode("utf-16-le")
    finally:
        api.CredFree(obj)


def save(url, key):
    raw = key.encode("utf-16-le")
    if not raw or len(raw) > 2560:
        raise ValueError("密钥为空或超出 Windows 凭据长度限制")
    buf = ct.create_string_buffer(raw)
    obj = Credential(
        Type=1,
        TargetName=target(url),
        UserName="AnimaPromptDesk",
        Persist=2,
        CredentialBlobSize=len(raw),
        CredentialBlob=ct.addressof(buf),
    )
    if not api.CredWriteW(ct.byref(obj), 0):
        raise ct.WinError(ct.get_last_error())


def forget(url):
    if not api.CredDeleteW(target(url), 1, 0) and ct.get_last_error() != 1168:
        raise ct.WinError(ct.get_last_error())
