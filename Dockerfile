FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV KNOWN_FACES_DIR=/app/known_faces

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY known_faces ./known_faces

RUN pip install --no-cache-dir .

EXPOSE 8000

CMD ["uvicorn", "face_recognition_app.main:app", "--host", "0.0.0.0", "--port", "8000"]
