# Use official Python 3.13 slim image as base
FROM python:3.13-slim

# Set working directory (this will be where your project files are mounted, see devcontainer.json)
WORKDIR /workspace

# Install system dependencies required for PySpark
RUN apt-get update && apt-get install -y \
    openjdk-17-jre-headless \
    gcc \
    python3-dev \
    make \
    procps \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install uv (for manual uv sync workflow)
RUN pip install --no-cache-dir uv

# Set JAVA_HOME environment variable for Spark
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-arm64

# Optional: Create a volume for persistent workspace (mounted by devcontainer)
VOLUME /workspace

# Set default command
CMD ["bash"]
