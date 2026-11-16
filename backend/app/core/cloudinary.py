import os
import time
from typing import cast

import cloudinary
import cloudinary.utils
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


class SignedUploadUrl(BaseModel):
    url: str
    api_key: str    
    timestamp: int
    upload_preset: str
    signature: str


cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)


def create_signed_upload_url(resource_type: str = "auto") -> SignedUploadUrl:
    try:
        config = cloudinary.config()
        upload_preset = os.getenv("CLOUDINARY_UPLOAD_PRESET")

        missing_config = [
            name
            for name, value in (
                ("CLOUDINARY_CLOUD_NAME", config.cloud_name),
                ("CLOUDINARY_API_KEY", config.api_key),
                ("CLOUDINARY_API_SECRET", config.api_secret),
                ("CLOUDINARY_UPLOAD_PRESET", upload_preset),
            )
            if not value
        ]
        if missing_config:
            raise RuntimeError(
                "Missing Cloudinary configuration: " + ", ".join(missing_config)
            )

        timestamp = int(time.time())
        signature = cloudinary.utils.api_sign_request(
            {"timestamp": timestamp, "upload_preset": upload_preset},
            config.api_secret,
        )

        return SignedUploadUrl(
            url=cloudinary.utils.cloudinary_api_url(
                "upload",
                cloud_name=config.cloud_name,
                resource_type=resource_type,
            ),
            api_key=cast(str, config.api_key),
            timestamp=timestamp,
            upload_preset=cast(str, upload_preset),
            signature=signature,
        )
    except RuntimeError:
        raise
    except Exception as error:
        raise RuntimeError("Failed to create Cloudinary signed upload URL") from error