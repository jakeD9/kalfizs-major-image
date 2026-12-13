FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends chromium \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir playwright==1.52.0
# Preload shared Pi packages and disable external repositories for offline installs.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    avahi-daemon curl dnsmasq-base network-manager python3-venv \
    && rm -rf /var/lib/apt/lists/* /etc/apt/sources.list.d/*.sources
WORKDIR /test
COPY api/dist/*.whl /tmp/dist/
RUN pip download --dest /wheels pip /tmp/dist/*.whl && rm -rf /tmp/dist /wheels/kalfiz_major_image-*.whl
ENV PIP_NO_INDEX=1 PIP_FIND_LINKS=/wheels PIP_QUIET=1
COPY build/release/*.tar.gz* ./
RUN sha256sum -c *.sha256 && mkdir bundle && tar -xzf *.tar.gz -C bundle
COPY nmcli systemctl hostnamectl /usr/local/bin/
COPY walkthrough.py lifecycle.sh ./
CMD ["bash", "lifecycle.sh"]
