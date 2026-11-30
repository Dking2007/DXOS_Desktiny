# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Provision the private buckets (files, data lake) before Core readiness checks.

Buckets in S3_LOCKED_BUCKETS (the data lake) are write-once: versioning and S3 Object Lock with a default retention
(S3_LOCK_MODE, S3_LOCK_DAYS). Every Parquet file and manifest, with the audit-chain heads it carries, can then be
neither deleted nor overwritten until it expires, not even with the storage keys; a new write only adds a version.
COMPLIANCE cannot be shortened by anyone; GOVERNANCE can by a holder of the bypass permission. S3_LOCK_DAYS=0 skips it.
"""

from __future__ import annotations

import os
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, ConnectionClosedError, EndpointConnectionError

client = boto3.client(
    "s3",
    endpoint_url=os.environ["S3_ENDPOINT"],
    aws_access_key_id=os.environ["S3_ACCESS_KEY"],
    aws_secret_access_key=os.environ["S3_SECRET_KEY"],
    region_name="us-east-1",
    config=Config(signature_version="s3v4", connect_timeout=3, read_timeout=5, retries={"max_attempts": 1}),
)
buckets = os.environ.get("S3_BUCKETS", os.environ.get("S3_BUCKET", "dx-files")).split(",")
for attempt in range(60):
    try:
        for bucket in buckets:
            try:
                client.head_bucket(Bucket=bucket)
            except ClientError as exc:
                if exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 404:
                    raise
                client.create_bucket(Bucket=bucket)
            # A new S3 bucket is private. No public policy or anonymous ACL is installed.
            print(f"Private bucket {bucket} ready")
        for bucket in [b for b in os.environ.get("S3_LOCKED_BUCKETS", "").split(",") if b]:
            days, mode = int(os.environ.get("S3_LOCK_DAYS", "365")), os.environ.get("S3_LOCK_MODE", "COMPLIANCE")
            if days <= 0:
                continue
            client.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={"Status": "Enabled"})
            client.put_object_lock_configuration(
                Bucket=bucket,
                ObjectLockConfiguration={
                    "ObjectLockEnabled": "Enabled",
                    "Rule": {"DefaultRetention": {"Mode": mode, "Days": days}},
                },
            )
            print(f"Bucket {bucket} is write-once: Object Lock {mode}, {days} days")
        break
    except (EndpointConnectionError, ConnectionClosedError):
        if attempt == 59:
            raise
        time.sleep(2)
else:
    raise RuntimeError("Object storage did not become ready")
