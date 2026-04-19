import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Tuple

# Limite de tamanho do markdown (1MB)
MAX_MARKDOWN_SIZE = 1024 * 1024


def safe_decode(data: bytes) -> str:
    """
    Decodifica saída de subprocess de forma segura.
    """
    if not data:
        return ""
    for enc in ("utf-8", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def markdown_to_latex(markdown_text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Converte Markdown para LaTeX usando pandoc.
    
    Args:
        markdown_text: Texto em formato Markdown
    
    Returns:
        Tupla (latex_code, None) em sucesso
        Tupla (None, error_message) em falha
    
    Medidas de segurança implementadas:
    - Limite de tamanho do input
    - Timeout de 30 segundos
    - Dados passados via stdin (não como argumento de comando)
    - Validação de presença do pandoc
    """
    
    # Validação de tamanho
    if len(markdown_text.encode('utf-8')) > MAX_MARKDOWN_SIZE:
        return None, f"Erro: Markdown excede o tamanho máximo permitido ({MAX_MARKDOWN_SIZE} bytes)."
    
    if not markdown_text.strip():
        return None, "Erro: Markdown vazio."
    
    # Comando pandoc: converte de markdown para latex
    # -f markdown: formato de entrada
    # -t latex: formato de saída
    # --standalone: gera documento LaTeX completo
    # --variable=geometry:margin=2cm: margens de 2cm (ocupa mais espaço)
    # --variable=fontsize=12pt: fonte maior (padrão é 10pt)
    # --variable=colorlinks: ativa links coloridos
    # --variable=linkcolor=blue: cor dos links internos
    # --variable=urlcolor=blue: cor dos URLs
    command = [
        "pandoc",
        "-f", "markdown",
        "-t", "latex",
        "--standalone",
        "--variable=geometry:margin=2cm",
        "--variable=fontsize=12pt",
        "--variable=colorlinks",
        "--variable=linkcolor=blue",
        "--variable=urlcolor=blue"
    ]
    
    try:
        # Executa pandoc passando o markdown via stdin (mais seguro)
        result = subprocess.run(
            command,
            input=markdown_text.encode('utf-8'),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return None, "Erro: conversão excedeu o tempo limite de 30 segundos."
    except FileNotFoundError:
        return None, "Erro: pandoc não está instalado no sistema."
    except Exception as e:
        return None, f"Erro inesperado: {str(e)}"
    
    if result.returncode != 0:
        stderr = safe_decode(result.stderr)
        return None, f"Erro do pandoc: {stderr}"
    
    latex_output = safe_decode(result.stdout)
    
    if not latex_output.strip():
        return None, "Erro: pandoc retornou saída vazia."
    
    return latex_output, None
