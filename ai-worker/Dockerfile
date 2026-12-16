FROM python:3.12-slim AS builder

WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim AS runtime

COPY --from=builder /install /usr/local
RUN groupadd -g 10001 muse && useradd -m -u 10001 -g muse muse

WORKDIR /app
COPY --chown=muse:muse . .
RUN mkdir -p /app/uploads && chown muse:muse /app/uploads

USER muse
EXPOSE 8080

CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--timeout", "300", "worker:app"]
