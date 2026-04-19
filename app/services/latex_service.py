import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Tuple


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


def extract_latex_error(log_text: str, context: int = 5) -> str:
    """
    Extrai erros reais do log do LaTeX, com contexto.
    """
    lines = log_text.splitlines()
    error_blocks = []

    for i, line in enumerate(lines):
        if line.lstrip().startswith("!"):
            start = max(i - context, 0)
            end = min(i + context + 1, len(lines))
            block = "\n".join(lines[start:end])
            error_blocks.append(block)

    if error_blocks:
        return "\n\n---\n\n".join(error_blocks)

    return "\n".join(lines[-40:])


def render_latex_to_pdf(latex_code: str, images: Optional[dict] = None) -> Tuple[Optional[bytes], Optional[str]]:
    """
    Compila código LaTeX para PDF usando latexmk (estilo Overleaf).

    Args:
        latex_code: Código LaTeX a ser compilado.
        images: Dicionário opcional {nome_do_arquivo: bytes} com imagens a disponibilizar
                no diretório de compilação. O código LaTeX pode referenciá-las pelo nome,
                ex: \\includegraphics{diagrama.png}

    Retorna (pdf_bytes, None) em sucesso
    Retorna (None, error_log) em falha
    """
    with tempfile.TemporaryDirectory() as temp_dir_str:
        temp_dir = Path(temp_dir_str)

        # Salva as imagens no diretório temporário para que o LaTeX possa encontrá-las
        if images:
            for filename, data in images.items():
                # Impede path traversal
                safe_name = Path(filename).name
                (temp_dir / safe_name).write_bytes(data)

        tex_path = temp_dir / "document.tex"
        pdf_path = temp_dir / "document.pdf"
        log_path = temp_dir / "document.log"

        tex_path.write_text(latex_code, encoding="utf-8")

        command = [
            "latexmk",
            "-pdf",
            "-pdflatex=pdflatex",
            "-interaction=nonstopmode",
            "-file-line-error",
            "-halt-on-error",
            f"-output-directory={temp_dir_str}",
            str(tex_path),
        ]

        try:
            result = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=60,
            )
        except subprocess.TimeoutExpired:
            return None, "Erro: compilação LaTeX excedeu o tempo limite."

        if result.returncode != 0 or not pdf_path.exists():
            if log_path.exists():
                raw_log = log_path.read_text(
                    encoding="utf-8",
                    errors="ignore"
                )
                return None, extract_latex_error(raw_log)

            stdout = safe_decode(result.stdout)
            stderr = safe_decode(result.stderr)
            return None, stdout + "\n" + stderr

        return pdf_path.read_bytes(), None
