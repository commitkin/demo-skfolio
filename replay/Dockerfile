FROM python:3.13.18-bookworm@sha256:24350ce1cdf71fde4eb3d42047cb2e822b461d9ec32308138e0fec7d450c4135
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements.txt replay/build-tools.lock /opt/replay/
RUN python -m pip download --only-binary=:all: --require-hashes -d /opt/commitkin/wheels -r /opt/replay/requirements.txt && \
    python -m pip download --only-binary=:all: --require-hashes -d /opt/commitkin/wheels -r /opt/replay/build-tools.lock && \
    python -m pip install --no-index --find-links=/opt/commitkin/wheels ninja==1.13.2 patchelf==0.17.2.4
COPY replay/packagecache/ /opt/replay/packagecache/
COPY replay/build-setup.py /opt/replay/build-setup.py
