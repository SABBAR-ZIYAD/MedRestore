from io import BytesIO
import logging
import os

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError

from inference_service.app.catalog import from_environment
from medrestore.predict import restore

app = FastAPI(title='MedRestore inference service', version='1.0.0')
catalog = from_environment()
logger = logging.getLogger(__name__)
MAX_UPLOAD_BYTES = int(os.getenv('MEDRESTORE_MAX_UPLOAD_BYTES', str(10 * 1024 * 1024)))
MAX_IMAGE_PIXELS = int(os.getenv('MEDRESTORE_MAX_IMAGE_PIXELS', str(2048 * 2048)))


@app.get('/health/live')
def liveness():
    return {'status': 'ok'}


@app.get('/health/ready')
def readiness():
    if not catalog.root.is_dir():
        raise HTTPException(503, 'Model directory is unavailable')
    if not catalog.list():
        raise HTTPException(503, 'No checkpoints found')
    return {'status': 'ready'}


@app.get('/models')
def list_models():
    return {'models': catalog.list()}


@app.post('/restore', responses={200: {'content': {'image/png': {}}}}, response_class=Response)
def restore_image(model_id: str = Form(...), image: UploadFile = File(...)):
    try:
        catalog.resolve(model_id)
    except FileNotFoundError:
        raise HTTPException(404, 'Model not found')
    contents = image.file.read(MAX_UPLOAD_BYTES + 1)
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, 'Image exceeds the upload size limit')
    try:
        with Image.open(BytesIO(contents)) as source:
            width, height = source.size
            if width * height > MAX_IMAGE_PIXELS:
                raise HTTPException(413, 'Image exceeds the pixel limit')
            if source.mode not in ('L', '1'):
                raise HTTPException(422, 'Image must be 8-bit grayscale')
            grayscale = source.convert('L')
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(422, 'Invalid or unsupported image')
    try:
        with catalog.lock:
            model = catalog.load(model_id)
            size = catalog.image_sizes[model_id]
            array = np.asarray(grayscale.resize((size, size), Image.Resampling.BILINEAR))
            output = restore(array, model, device=catalog.device)
    except Exception:
        logger.exception('Model inference failed for %s', model_id)
        raise HTTPException(500, 'Model could not be loaded or inference failed')
    buffer = BytesIO()
    Image.fromarray(np.rint(output * 255).astype(np.uint8), mode='L').save(buffer, format='PNG')
    return Response(buffer.getvalue(), media_type='image/png')
