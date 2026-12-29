FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY flightrecorder ./flightrecorder
RUN pip install --no-cache-dir .
RUN useradd --create-home recorder && mkdir /data && chown recorder:recorder /data
USER recorder
ENV FLIGHT_DB=/data/flightrecorder.sqlite
EXPOSE 8000
CMD ["uvicorn","flightrecorder.api:create_app","--factory","--host","0.0.0.0","--port","8000"]
