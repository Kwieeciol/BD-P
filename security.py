from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

DUMMY = password_hash.hash('DUMMY')


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    return password_hash.verify(password, hashed or DUMMY) and hashed is not None
