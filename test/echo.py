import binascii
import os


def generate_key():
    return binascii.hexlify(os.urandom(20)).decode()

# to commit models:     alembic revision --autogenerate -m "initial schema"
# to push models to db:       alembic upgrade head
# rollback on db:        alembic downgrade -{any integer}
# commit history:        alembic current  /  alembic history