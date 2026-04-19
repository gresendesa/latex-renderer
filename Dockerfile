# Dockerfile — Ambiente LaTeX Overleaf-like

FROM python:3.11-slim

WORKDIR /app

# Evita problemas de locale (ABNT, acentos, babel, etc.)
ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    TEXMFVAR=/var/lib/texmf \
    TEXMFCONFIG=/etc/texmf

# --- INSTALAÇÃO DO PANDOC ---   
RUN apt-get update && apt-get install -y pandoc

# --- ETAPA DE INSTALAÇÃO DO LATEX (OVERLEAF-LIKE) ---
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    # Núcleo LaTeX completo (Overleaf-like)
    texlive-full \
    texlive-fonts-extra \
    \
    # Fontes amplamente usadas
    fonts-dejavu \
    fonts-noto \
    fonts-liberation \
    \
    # Ferramentas auxiliares comuns
    ghostscript \
    make \
    ca-certificates \
    \
    # Debug / inspeção (útil em produção)
    perl \
    && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*
# --- FIM DA ETAPA LATEX ---

# Dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código da aplicação
COPY . .

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "300", "--preload", "run:app"]
