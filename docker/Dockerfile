# Image de base Python
FROM python:3.10-slim

# Métadonnées
LABEL maintainer="Smart eCommerce Project"
LABEL description="Pipeline ML Smart eCommerce"

# Répertoire de travail
WORKDIR /app

# Copier les fichiers du projet
COPY requirements.txt .
COPY config.py .
COPY ml/ ./ml/
COPY data/ ./data/

# Installer les dépendances
RUN pip install --no-cache-dir \
    requests \
    beautifulsoup4 \
    pandas \
    numpy \
    scikit-learn \
    xgboost \
    lightgbm \
    mlxtend \
    matplotlib \
    seaborn \
    kfp

# Variables d'environnement
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Commande par défaut
CMD ["python", "-m", "ml.pipeline"]