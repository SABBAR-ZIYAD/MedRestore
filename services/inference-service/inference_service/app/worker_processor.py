from io import BytesIO
import multiprocessing
import queue
import time

import httpx


class JobFailure(Exception):
    def __init__(self, code, retryable):
        self.code = code
        self.retryable = retryable
        super().__init__(code)


def _compute(root, device, checkpoint, image_size, data, output):
    try:
        import numpy as np
        from PIL import Image
        from inference_service.app.catalog import Catalog
        from medrestore.predict import restore
        with Image.open(BytesIO(data)) as source:
            if source.width * source.height > 16000000 or getattr(source, 'n_frames', 1) != 1:
                raise ValueError('Invalid image')
            source.load()
            rgba = source.convert('RGBA')
            background = Image.new('RGBA', rgba.size, (0, 0, 0, 255))
            background.alpha_composite(rgba)
            image = background.convert('L').resize((image_size, image_size), Image.Resampling.BILINEAR)
            array = np.asarray(image)
        catalog = Catalog(root, device)
        model = catalog.load(checkpoint)
        result = restore(array, model, device=device)
        if result.shape != (image_size, image_size) or not np.isfinite(result).all():
            output.put(('INVALID_MODEL_OUTPUT', None))
            return
        buffer = BytesIO()
        Image.fromarray(np.rint(result * 255).astype(np.uint8)).save(buffer, format='PNG')
        output.put((None, buffer.getvalue()))
    except (OSError, ValueError):
        output.put(('INVALID_IMAGE', None))
    except Exception:
        output.put(('INVALID_MODEL_OUTPUT', None))


def process_image(root, device, checkpoint, image_size, data, deadline, cancelled):
    context = multiprocessing.get_context('spawn')
    result_queue = context.Queue(maxsize=1)
    child = context.Process(target=_compute, args=(root, device, checkpoint, image_size, data, result_queue))
    child.start()
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or cancelled.is_set():
                raise JobFailure('PROCESSING_TIMEOUT', True)
            try:
                code, result = result_queue.get(timeout=min(remaining, 0.2))
                break
            except queue.Empty:
                if not child.is_alive():
                    raise JobFailure('INVALID_MODEL_OUTPUT', False)
        if code:
            raise JobFailure(code, False)
        return result
    finally:
        child.join(timeout=0.2)
        if child.is_alive():
            child.terminate()
            child.join(timeout=2)
        if child.is_alive():
            child.kill()
            child.join()
        result_queue.close()


class AssetClient:
    def __init__(self, base_url, token):
        self.base_url = base_url.rstrip('/')
        self.token = token

    def _timeout(self, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise JobFailure('PROCESSING_TIMEOUT', True)
        return httpx.Timeout(min(30.0, remaining), connect=min(2.0, remaining))

    def get_source(self, job, deadline):
        deadline = min(deadline, time.monotonic() + 30)
        try:
            with httpx.Client(timeout=self._timeout(deadline), headers={'X-Service-Token': self.token}, trust_env=False) as client:
                with client.stream('GET', f"{self.base_url}/internal/assets/{job['sourceAssetId']}/content", params={'jobId': job['jobId']}) as response:
                    if response.status_code in (404, 409):
                        raise JobFailure('SOURCE_DELETED', False)
                    if response.status_code != 200:
                        raise JobFailure('STORAGE_UNAVAILABLE', True)
                    data = bytearray()
                    for chunk in response.iter_bytes():
                        if time.monotonic() >= deadline:
                            raise JobFailure('PROCESSING_TIMEOUT', True)
                        data.extend(chunk)
                        if len(data) > 10 * 1024 * 1024:
                            raise JobFailure('INVALID_IMAGE', False)
                    return bytes(data)
        except httpx.TimeoutException:
            raise JobFailure('ASSET_TIMEOUT', True)
        except httpx.HTTPError:
            raise JobFailure('STORAGE_UNAVAILABLE', True)

    def register_result(self, job, image, deadline):
        deadline = min(deadline, time.monotonic() + 30)
        try:
            with httpx.Client(timeout=self._timeout(deadline), headers={'X-Service-Token': self.token}, trust_env=False) as client:
                with client.stream('POST', f'{self.base_url}/internal/assets/results', data={'sourceAssetId': job['sourceAssetId'], 'jobId': job['jobId'], 'attemptNumber': str(job['attemptNumber'])}, files={'file': ('result.png', image, 'image/png')}) as response:
                    if response.status_code in (404, 409):
                        raise JobFailure('SOURCE_DELETED', False)
                    if response.status_code not in (200, 201):
                        raise JobFailure('STORAGE_UNAVAILABLE', True)
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        if time.monotonic() >= deadline:
                            raise JobFailure('PROCESSING_TIMEOUT', True)
                        body.extend(chunk)
                        if len(body) > 1048576:
                            raise JobFailure('STORAGE_UNAVAILABLE', True)
            import json
            result = json.loads(body)
            if any(result.get(key) != job[key] for key in ('sourceAssetId', 'jobId', 'attemptNumber')):
                raise JobFailure('STORAGE_UNAVAILABLE', True)
            from uuid import UUID
            UUID(result['resultAssetId'])
            return result['resultAssetId']
        except httpx.TimeoutException:
            raise JobFailure('ASSET_TIMEOUT', True)
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise JobFailure('STORAGE_UNAVAILABLE', True)
