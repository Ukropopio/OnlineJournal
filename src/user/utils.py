import uuid
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path
from pickletools import optimize

from PIL import Image, ImageOps
import aiosmtplib
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from src.user.config import settings as user_settings


TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"

templates = Jinja2Templates(directory=TEMPLATES_DIR)

PROFILE_PICS_DIR = Path("media/profile_pics")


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


def process_profile_image(content: bytes) -> str:
    with Image.open(BytesIO(content)) as og:
        img = ImageOps.exif_transpose(og)

        img = ImageOps.fit(img, (300,300), method=Image.Resampling.LANCZOS)

        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGB")

        filename = f"{uuid.uuid4().hex}.jpg"
        filepath = PROFILE_PICS_DIR / filename

        PROFILE_PICS_DIR.mkdir(parents=True, exist_ok=True)

        img.save(filepath, "JPEG", quality=85, optimize=True)

    return filename


async def delete_profile_image(filename: str | None) -> None:
    if filename is None:
        return
    key = f"profile_pics/{filename}"
    await run_in_threadpool(_delete_from_s3, key)