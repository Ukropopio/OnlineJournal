from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(self, hashed_password: str) -> bool:
    return password_hash.verify(self.password_hash, hashed_password)