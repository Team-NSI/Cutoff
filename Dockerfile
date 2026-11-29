# Conda-forge supplies the GDAL/PROJ native libraries used by this backend.
# Versioned micromamba avoids solving against the unrelated defaults channel.
FROM mambaorg/micromamba:2.10.0
USER root
WORKDIR /app
COPY environment.render.yml /tmp/cutoff-environment.yml
RUN micromamba install --yes --name base --file /tmp/cutoff-environment.yml && micromamba clean --all --yes
ENV PATH=/opt/conda/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    MPLCONFIGDIR=/tmp/cutoff-matplotlib \
    CUTOFF_PROJECT_ROOT=/app
COPY backend /app/backend
COPY scripts /app/scripts
COPY docs /app/docs
# The runtime disk hides /app/data. Seed only tracked registry/configuration files.
COPY data/scenarios /opt/cutoff-seed/scenarios
COPY data/manifest.json /opt/cutoff-seed/manifest.json
CMD ["python", "-m", "scripts.start_render"]
