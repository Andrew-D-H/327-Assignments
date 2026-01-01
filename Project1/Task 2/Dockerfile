# Use an official Python runtime as a parent image
FROM python:3.9-slim

# Set the working directory in the container
WORKDIR /usr/src/app

# Copy the current directory contents into the container
COPY server.py .

#Expose port 12345 for the TCP Server
EXPOSE 12345

# Run the Python TCP server		
CMD ["python", "-u", "server.py"]

MAINTAINER Andrew Hua <ahua4874@gmail.com>
