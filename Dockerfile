FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sync.py config.yml ./
COPY sources/ sources/
RUN mkdir output

USER 1000

CMD ["python", "sync.py"]