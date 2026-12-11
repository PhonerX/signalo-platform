ARG PYTHON_BASE
FROM ${PYTHON_BASE}

LABEL org.opencontainers.image.title="Signalo"
LABEL org.opencontainers.image.version="1.0.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOME=/home/signalo

WORKDIR /app

RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid 10001 signalo \
    && useradd --uid 10001 \
       --gid 10001 \
       --create-home \
       --shell /usr/sbin/nologin \
       signalo

COPY requirements.lock /app/requirements.lock

RUN python -m pip install \
      --only-binary=:all: \
      -r /app/requirements.lock \
    && python -m pip check

COPY signalo/ /app/signalo/

USER 10001:10001

EXPOSE 8000 9101

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "4", "signalo.web:create_app()"]
