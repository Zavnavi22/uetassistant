FROM python:3.12-slim

RUN pip install uv

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN apt-get update && apt-get install -y && uv sync --frozen

COPY ./app ./app

