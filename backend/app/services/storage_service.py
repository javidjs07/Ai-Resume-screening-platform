import os
import uuid
from pathlib import Path
from typing import Optional

import structlog

from app.core.config import settings
from app.core.exceptions import StorageException

logger = structlog.get_logger()


class StorageService:
    def __init__(self):
        self.use_s3 = settings.USE_S3
        self._s3_client = None

    @property
    def s3_client(self):
        if self._s3_client is None and self.use_s3:
            try:
                import boto3
                self._s3_client = boto3.client(
                    "s3",
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                    region_name=settings.AWS_REGION,
                )
            except Exception as e:
                logger.error("Failed to initialize S3 client", error=str(e))
                raise StorageException("Failed to initialize S3 client")
        return self._s3_client

    async def save_file(self, file_content: bytes, filename: str, content_type: str = "application/octet-stream") -> str:
        unique_name = f"{uuid.uuid4()}_{filename}"
        if self.use_s3:
            return await self._save_to_s3(file_content, unique_name, content_type)
        return await self._save_to_local(file_content, unique_name)

    async def _save_to_local(self, file_content: bytes, filename: str) -> str:
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / filename
        try:
            with open(file_path, "wb") as f:
                f.write(file_content)
            logger.info("File saved locally", path=str(file_path))
            return str(file_path)
        except Exception as e:
            logger.error("Local file save failed", error=str(e))
            raise StorageException(f"Failed to save file locally: {str(e)}")

    async def _save_to_s3(self, file_content: bytes, filename: str, content_type: str) -> str:
        try:
            key = f"resumes/{filename}"
            self.s3_client.put_object(
                Bucket=settings.AWS_S3_BUCKET,
                Key=key,
                Body=file_content,
                ContentType=content_type,
            )
            url = f"https://{settings.AWS_S3_BUCKET}.s3.{settings.AWS_REGION}.amazonaws.com/{key}"
            logger.info("File saved to S3", key=key)
            return url
        except Exception as e:
            logger.error("S3 upload failed", error=str(e))
            raise StorageException(f"Failed to upload to S3: {str(e)}")

    async def delete_file(self, file_path: str) -> bool:
        if self.use_s3 and file_path.startswith("https://"):
            return await self._delete_from_s3(file_path)
        return await self._delete_from_local(file_path)

    async def _delete_from_local(self, file_path: str) -> bool:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info("File deleted locally", path=file_path)
            return True
        except Exception as e:
            logger.error("Local file deletion failed", error=str(e))
            return False

    async def _delete_from_s3(self, file_url: str) -> bool:
        try:
            key = file_url.split(f"{settings.AWS_S3_BUCKET}.s3.{settings.AWS_REGION}.amazonaws.com/")[1]
            self.s3_client.delete_object(Bucket=settings.AWS_S3_BUCKET, Key=key)
            logger.info("File deleted from S3", key=key)
            return True
        except Exception as e:
            logger.error("S3 deletion failed", error=str(e))
            return False

    async def read_file(self, file_path: str) -> bytes:
        if self.use_s3 and file_path.startswith("https://"):
            return await self._read_from_s3(file_path)
        return await self._read_from_local(file_path)

    async def _read_from_local(self, file_path: str) -> bytes:
        try:
            with open(file_path, "rb") as f:
                return f.read()
        except FileNotFoundError:
            raise StorageException(f"File not found: {file_path}")
        except Exception as e:
            raise StorageException(f"Failed to read file: {str(e)}")

    async def _read_from_s3(self, file_url: str) -> bytes:
        try:
            key = file_url.split(f"{settings.AWS_S3_BUCKET}.s3.{settings.AWS_REGION}.amazonaws.com/")[1]
            response = self.s3_client.get_object(Bucket=settings.AWS_S3_BUCKET, Key=key)
            return response["Body"].read()
        except Exception as e:
            raise StorageException(f"Failed to read from S3: {str(e)}")


storage_service = StorageService()
