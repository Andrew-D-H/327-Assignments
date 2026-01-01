FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ensure storage dir exists
RUN mkdir -p /app/storage

COPY node.py .

VOLUME ["/app/storage"]

EXPOSE 5000

CMD ["python", "node.py"]