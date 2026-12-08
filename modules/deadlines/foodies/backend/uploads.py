"""Consent-based inspection image intake. Only candidate codes and dates leave OCR."""
import re
import subprocess
import threading
import time
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Depends, HTTPException

from .models import Upload
from .store import Conflict

FIXTURE_TYPE = "application/x-scout-fixture"


def extract_fields(lines):
    # Select only labeled fields. The operator can transcribe everything else manually.
    text = "\n".join(lines)
    code = re.search(r"\b(?:violation(?:\s+code)?|code)\s*[:#-]?\s*(\d{1,2}[A-Z]|O\d[A-Z])\b", text, re.I)
    date = re.search(r"\b(?:inspection\s+date|date)\s*[:#-]?\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b", text, re.I)
    suggested_code = code.group(1).upper() if code else ""
    if suggested_code.startswith("O"):
        suggested_code = "0" + suggested_code[1:]
    return {"code": suggested_code, "date": date.group(1) if date else "",
            "text": "", "requires_confirmation": True}


def mount_uploads(app, store, identity, mode, bucket, s3, budget):
    ocr_slots = threading.BoundedSemaphore(2)

    def record(pk, upload_id):
        rev, entry = store.get(pk, "upload#" + upload_id)
        if not entry or entry["expires"] <= time.time():
            raise HTTPException(404, "Upload not found")
        return rev, entry

    @app.post("/v1/uploads", status_code=201)
    def authorize(upload: Upload, pk: str = Depends(identity)):
        if (mode == "fixture") != (upload.content_type == FIXTURE_TYPE):
            raise HTTPException(422, "Fixture mode accepts the synthetic notice. Live mode accepts JPEG or PNG.")
        if mode == "live" and not s3:
            raise HTTPException(503, "Document processing is disabled. Enter the notice code manually.")
        budget(pk, "uploads", 20)
        upload_id = uuid4().hex
        key = f"uploads/{pk}/{upload_id}"
        post = {}
        if mode == "live":
            try:
                post = s3.generate_presigned_post(
                    Bucket=bucket, Key=key, Fields={"Content-Type": upload.content_type},
                    Conditions=[{"Content-Type": upload.content_type}, ["content-length-range", upload.size_bytes, upload.size_bytes]],
                    ExpiresIn=180,
                )
            except (BotoCoreError, ClientError):
                raise HTTPException(503, "Storage unavailable") from None
        store.put(pk, "upload#" + upload_id, {
            "key": key, "type": upload.content_type, "size": upload.size_bytes,
            "expires": int(time.time()) + 86400,
        }, 0)
        return {"id": upload_id, **post}

    @app.post("/v1/uploads/{upload_id}/extract")
    def extract(upload_id: str, pk: str = Depends(identity)):
        rev, entry = record(pk, upload_id)
        if "fields" in entry:
            return entry["fields"]
        if mode == "fixture":
            fields = extract_fields(["Violation code: 05D", "Inspection date: 2026-12-04"])
            fields["text"] = "Synthetic notice: handwashing facilities unavailable."
        else:
            if not s3:
                raise HTTPException(503, "Document processing is disabled. Enter the notice code manually.")
            try:
                obj = s3.get_object(Bucket=bucket, Key=entry["key"])
            except ClientError as exc:
                if exc.response["Error"]["Code"] in {"NoSuchKey", "404", "AccessDenied"}:
                    raise HTTPException(409, "Upload the image before extracting fields") from None
                raise HTTPException(503, "Storage unavailable") from None
            try:
                body = obj["Body"]
                try:
                    if obj["ContentLength"] != entry["size"] or obj.get("ContentType") != entry["type"]:
                        raise HTTPException(422, "Image size or type differs from authorization")
                    data = body.read(entry["size"] + 1)
                finally:
                    body.close()
                signature = b"\xff\xd8\xff" if entry["type"] == "image/jpeg" else b"\x89PNG\r\n\x1a\n"
                if len(data) != entry["size"] or not data.startswith(signature):
                    raise HTTPException(422, "Invalid image")
                budget(pk, "ocr", 20)
                with ocr_slots:
                    result = subprocess.run(
                        ["prlimit", "--as=402653184", "--cpu=8", "--",
                         "tesseract", "stdin", "stdout", "-l", "eng", "--psm", "11"],
                        input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                        check=True, timeout=10, env={"OMP_THREAD_LIMIT": "1"},
                    )
                fields = extract_fields(result.stdout.decode("utf-8", "replace").splitlines())
            except (BotoCoreError, ClientError, OSError, subprocess.SubprocessError):
                raise HTTPException(422, "OCR unavailable. Enter the finding manually.") from None
            finally:
                s3.delete_object(Bucket=bucket, Key=entry["key"])
        entry["fields"] = fields
        try:
            store.put(pk, "upload#" + upload_id, entry, rev)
        except Conflict:
            _, current = record(pk, upload_id)
            if "fields" in current:
                return current["fields"]
            raise HTTPException(409, "Upload changed during processing") from None
        return fields

    @app.delete("/v1/uploads/{upload_id}", status_code=204)
    def delete(upload_id: str, pk: str = Depends(identity)):
        _, entry = record(pk, upload_id)
        if mode == "live" and s3:
            s3.delete_object(Bucket=bucket, Key=entry["key"])
        store.delete(pk, "upload#" + upload_id)
