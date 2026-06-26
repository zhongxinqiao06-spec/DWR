#!/usr/bin/python
# -*- coding: utf-8 -*-
import asyncio
import io
import json
from urllib.parse import urljoin

from fastapi import UploadFile
from minio import Minio
from minio.error import S3Error
from pydantic import BaseModel

from core.exception import CustomException
from core.logger import logger
from utils import status
from utils.file.file_base import FileBase


class MinioConf(BaseModel):
    accessKeyId: str
    accessKeySecret: str
    endpoint: str
    bucket: str
    baseUrl: str
    secure: bool = False
    region: str | None = None
    autoCreateBucket: bool = True
    publicRead: bool = True


class MinioOSS(FileBase):
    """S3-compatible object storage client backed by MinIO."""

    def __init__(self, bucket: MinioConf):
        self.conf = bucket
        self.client = Minio(
            bucket.endpoint,
            access_key=bucket.accessKeyId,
            secret_key=bucket.accessKeySecret,
            secure=bucket.secure,
            region=bucket.region
        )

    async def upload_image(self, path: str, file: UploadFile, max_size: int = 10) -> str:
        await self.validate_file(file, max_size, self.IMAGE_ACCEPT)
        object_name = self.generate_relative_path(path, file.filename)
        file_data = await file.read()
        return await self.__upload_file(object_name, file_data, file.content_type)

    async def upload_video(self, path: str, file: UploadFile, max_size: int = 100) -> str:
        await self.validate_file(file, max_size, self.VIDEO_ACCEPT)
        object_name = self.generate_relative_path(path, file.filename)
        file_data = await file.read()
        return await self.__upload_file(object_name, file_data, file.content_type)

    async def upload_file(self, path: str, file: UploadFile) -> str:
        object_name = self.generate_relative_path(path, file.filename)
        file_data = await file.read()
        return await self.__upload_file(object_name, file_data, file.content_type)

    async def __upload_file(self, object_name: str, file_data: bytes, content_type: str | None = None) -> str:
        try:
            await asyncio.to_thread(self.__ensure_bucket)
            await asyncio.to_thread(
                self.client.put_object,
                self.conf.bucket,
                object_name,
                io.BytesIO(file_data),
                len(file_data),
                content_type=content_type or "application/octet-stream"
            )
        except S3Error as exc:
            logger.error(f"MinIO upload failed: {exc}")
            raise CustomException("上传文件失败", code=status.HTTP_ERROR)
        return urljoin(self.conf.baseUrl.rstrip("/") + "/", object_name)

    def __ensure_bucket(self) -> None:
        if not self.conf.autoCreateBucket:
            return
        if not self.client.bucket_exists(self.conf.bucket):
            if self.conf.region:
                self.client.make_bucket(self.conf.bucket, location=self.conf.region)
            else:
                self.client.make_bucket(self.conf.bucket)
        if self.conf.publicRead:
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": ["*"]},
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{self.conf.bucket}/*"]
                    }
                ]
            }
            self.client.set_bucket_policy(self.conf.bucket, json.dumps(policy))


# Backward-compatible aliases for old imports.
BucketConf = MinioConf
AliyunOSS = MinioOSS
