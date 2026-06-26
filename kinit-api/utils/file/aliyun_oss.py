#!/usr/bin/python
# -*- coding: utf-8 -*-
"""Backward-compatible import path for the previous Aliyun OSS adapter."""

from utils.file.minio_storage import AliyunOSS, BucketConf, MinioConf, MinioOSS

__all__ = ["AliyunOSS", "BucketConf", "MinioConf", "MinioOSS"]
