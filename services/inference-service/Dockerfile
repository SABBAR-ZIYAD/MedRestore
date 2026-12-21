FROM python:3.12-slim
WORKDIR /app
COPY inference_service/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu 'torch>=2.0,<3' \
    && pip install --no-cache-dir -r requirements.txt
COPY medrestore /app/medrestore
COPY inference_service /app/inference_service
ENV MEDRESTORE_MODEL_ROOT=/models
EXPOSE 8000
CMD ["uvicorn", "inference_service.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
