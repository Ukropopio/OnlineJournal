import os
import uuid
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path

import aiosmtplib
import boto3
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps
from starlette.concurrency import run_in_threadpool

from src.config import settings
from src.user.config import settings as user_settings

TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"

templates = Jinja2Templates(directory=TEMPLATES_DIR)


async def send_email(
    to_email: str,
    subject: str,
    plain_text: str,
    html_content: str | None = None,
) -> None:
    message = EmailMessage()
    message["From"] = user_settings.mail_from
    message["To"] = to_email
    message["Subject"] = subject

    message.set_content(plain_text)

    if html_content:
        message.add_alternative(html_content, subtype="html")

    await aiosmtplib.send(
        message,
        hostname=user_settings.mail_server,
        port=user_settings.mail_port,
        username=user_settings.mail_username or None,
        password=user_settings.mail_password.get_secret_value() or None,
        start_tls=user_settings.mail_use_tls,
    )


async def send_password_reset_email(to_email: str, username: str, token: str) -> None:

    reset_url = f"{user_settings.frontend_url}/reset-password?token={token}"

    template = templates.env.get_template("email/password_reset.html")
    html_content = template.render(reset_url=reset_url, username=username)

    plain_text = f"""Вечер в хату {username},

    You requested to reset your password. Click the link below to set a new password:

    {reset_url}

    If you didn't request this, you can safely ignore this email.

    Best regards,
    The Korobka Team
    From Golozhopiki Entertainment© (all rights negligible)
    """

    await send_email(
        to_email=to_email,
        subject="Reset Your Password - Korobka",
        plain_text=plain_text,
        html_content=html_content,
    )


def process_profile_image(content: bytes) -> tuple[bytes, str]:
    with Image.open(BytesIO(content)) as og:
        img = ImageOps.exif_transpose(og)

        img = ImageOps.fit(img, (300, 300), method=Image.Resampling.LANCZOS)

        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGB")

        filename = f"{uuid.uuid4().hex}.jpg"

        output = BytesIO()

        img.save(output, "JPEG", quality=85, optimize=True)
        output.seek(0)

    return output.read(), filename


def _get_s3_client():
    access_key = (
        settings.s3_access_key.get_secret_value()
        if settings.s3_access_key
        else os.getenv("AWS_ACCESS_KEY_ID")
    )

    secret_key = (
        settings.s3_secret_access_key.get_secret_value()
        if settings.s3_secret_access_key
        else os.getenv("AWS_SECRET_ACCESS_KEY")
    )

    return boto3.client(
        "s3",
        region_name=settings.s3_region,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        endpoint_url=settings.s3_endpoint_url,
    )


def _upload_to_s3(file_bytes: bytes, key: str) -> None:
    s3 = _get_s3_client()
    s3.upload_fileobj(
        BytesIO(file_bytes),
        settings.s3_bucket_name,
        key,
        ExtraArgs={"ContentType": "image/jpeg"},
    )


def _delete_from_s3(key: str) -> None:
    s3 = _get_s3_client()
    s3.delete_object(Bucket=settings.s3_bucket_name, Key=key)


async def upload_profile_image(file_bytes: bytes, filename: str) -> None:
    key = f"profile_pics/{filename}"
    await run_in_threadpool(_upload_to_s3, file_bytes, key)


async def delete_profile_image(filename: str | None) -> None:
    if filename is None:
        return
    key = f"profile_pics/{filename}"
    await run_in_threadpool(_delete_from_s3, key)
