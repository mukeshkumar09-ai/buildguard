FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 TZ=UTC PGTZ=UTC
WORKDIR /analyzer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
USER nobody
CMD ["python", "watch.py"]
