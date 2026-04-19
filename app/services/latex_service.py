import re
import subprocess
import tempfile
import unicodedata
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


def remove_emojis(text: str) -> str:
    """
    Remove TODOS os emojis e símbolos Unicode problemáticos de uma string.
    Usa múltiplas estratégias para máxima cobertura.
    """
    # Estratégia 1: Regex com todos os ranges conhecidos de emoji
    emoji_pattern = re.compile(
        "["
        "\U0001F1E0-\U0001F1FF"  # bandeiras (iOS)
        "\U0001F300-\U0001F5FF"  # símbolos & pictogramas
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F680-\U0001F6FF"  # transporte & símbolos de mapa
        "\U0001F700-\U0001F77F"  # símbolos alquímicos
        "\U0001F780-\U0001F7FF"  # símbolos geométricos estendidos
        "\U0001F800-\U0001F8FF"  # setas suplementares-C
        "\U0001F900-\U0001F9FF"  # símbolos e pictogramas suplementares
        "\U0001FA00-\U0001FA6F"  # símbolos estendidos A
        "\U0001FA70-\U0001FAFF"  # símbolos e pictogramas estendidos A
        "\U0001FB00-\U0001FBFF"  # símbolos e pictogramas estendidos B
        "\U00002600-\U000026FF"  # símbolos diversos
        "\U00002700-\U000027BF"  # dingbats
        "\U0000FE00-\U0000FE0F"  # seletores de variação
        "\U0001F000-\U0001F02F"  # peças de Mahjong
        "\U0001F0A0-\U0001F0FF"  # cartas de baralho
        "\U00002300-\U000023FF"  # símbolos técnicos diversos
        "\U00002B50-\U00002BFF"  # símbolos e setas diversos
        "\U000025A0-\U000025FF"  # formas geométricas
        "\U00002190-\U000021FF"  # setas
        "\U0000FE30-\U0000FE4F"  # formas de compatibilidade CJK
        "\U0001F004\U0001F18E"  # mahjong tile + AB button
        "\U0000200D"  # zero-width joiner
        "\U0000FE0F"  # variation selector-16
        "\U0001F3FB-\U0001F3FF"  # skin tone modifiers
        "]+",
        flags=re.UNICODE
    )
    text = emoji_pattern.sub(r"", text)
    
    # Estratégia 2: Filtrar por categoria Unicode
    # Preserva todos os caracteres ASCII imprimíveis (0x20–0x7E) — essenciais para LaTeX
    # ($, ^, \, {, }, %, #, &, _ etc. são todos ASCII e não devem ser removidos).
    # Remove apenas símbolos Unicode fora do ASCII que não sejam letras, números,
    # pontuação, separadores, marcas ou símbolos matemáticos.
    allowed_chars = []
    for char in text:
        cp = ord(char)
        if cp <= 0x7E:  # ASCII imprimível + controles básicos: sempre preservar
            allowed_chars.append(char)
            continue
        cat = unicodedata.category(char)
        if cat[0] in ('L', 'N', 'P', 'Z', 'M', 'C'):
            allowed_chars.append(char)
        elif cat == 'Sm':  # símbolos matemáticos Unicode
            allowed_chars.append(char)
        # Remove: So, Sk, Sc, etc. fora do ASCII

    return ''.join(allowed_chars)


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

    # Remove emojis antes de compilar
    latex_code = remove_emojis(latex_code)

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
