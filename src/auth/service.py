from schemas import UserCreate
import models
from src.auth.models import UserEntity
from


def create_user(user:UserCreate) -> UserEntity:
    new_user = models.UserEntity(
        username=user.username,
        email=user.email,
    )
    return new_user

def _hash_pwd() -> str:
    ...
def _verify_pwd() -> str:
    ...