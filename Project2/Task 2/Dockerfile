FROM python:3.10-slim


# Install tcpdump
RUN apt-get update && \
    apt-get install -y tcpdump && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY multicast_sender.py .
COPY multicast_receiver.py .