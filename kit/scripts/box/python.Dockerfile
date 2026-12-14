# Box image for Python repos (scripts/box.sh builds it once per change of this file).
# Pinned: bump the tag and the digest together, deliberately, after the release is two weeks old.
FROM python:3.12.15-slim-bookworm@sha256:6a0e06f5ba0b373d051aabd3fffb9b873f27f9a2a3a14bcbe37dee6f0e3bbc70
LABEL factory.box="python" factory.uid="1000"
RUN useradd -m -u 1000 box && mkdir -p /work/.venv /cache && chown -R box:box /work /cache
# the dependency check runs alone, without the project's own environment: its tool is part of the image
RUN pip install --no-cache-dir pip-audit==2.10.1
USER box
ENV HOME=/home/box CI=1 PIP_CACHE_DIR=/cache/pip PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_INPUT=1 \
    VIRTUAL_ENV=/work/.venv PATH=/work/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
WORKDIR /work
