FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini .
COPY backend backend
COPY fixtures fixtures
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0"]
