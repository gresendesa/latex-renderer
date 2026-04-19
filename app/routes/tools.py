# /app/routes/tools.py
from flask import Blueprint, request, jsonify, send_file
from app.services import latex_service, markdown_service
import io

bp = Blueprint('tools', __name__)

ALLOWED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.pdf', '.eps', '.svg'}


def _parse_latex_request():
    """
    Extrai latex_code e imagens da requisição.
    Suporta application/json (sem imagens) e multipart/form-data (com imagens).
    Retorna (latex_code, images_dict, error_response).
    images_dict: {filename: bytes}
    """
    images = {}

    if request.content_type and 'multipart/form-data' in request.content_type:
        latex_code = request.form.get('latex_code', '').strip()
        if not latex_code:
            return None, None, (jsonify({'success': False, 'error': 'Campo "latex_code" é obrigatório.'}), 400)

        for file in request.files.getlist('images'):
            if not file.filename:
                continue
            ext = '.' + file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                return None, None, (jsonify({'success': False, 'error': f'Extensão de imagem não permitida: {ext}'}), 400)
            images[file.filename] = file.read()

    else:
        data = request.get_json(silent=True)
        if not data or not data.get('latex_code', '').strip():
            return None, None, (jsonify({'success': False, 'error': 'Corpo da requisição inválido. Chave "latex_code" é obrigatória.'}), 400)
        latex_code = data['latex_code'].strip()

    return latex_code, images, None


@bp.route('/render-latex', methods=['POST'])
def render_latex_route():
    """
    Compila código LaTeX e retorna o PDF gerado.

    Aceita dois formatos:
    - application/json:          {"latex_code": "..."}
    - multipart/form-data:       latex_code=..., images=<arquivo>, images=<arquivo>, ...

    As imagens enviadas ficam disponíveis pelo nome do arquivo no código LaTeX,
    por exemplo: \\includegraphics{diagrama.png}
    """
    latex_code, images, err = _parse_latex_request()
    if err:
        return err

    pdf_bytes, error_log = latex_service.render_latex_to_pdf(latex_code, images)

    if error_log:
        return jsonify({'success': False, 'error': 'Falha na compilação do documento.', 'log': error_log}), 400

    return send_file(io.BytesIO(pdf_bytes), mimetype='application/pdf', as_attachment=False)


@bp.route('/check-latex-errors', methods=['POST'])
def check_latex_errors_route():
    """
    Verifica erros de compilação LaTeX sem retornar o PDF.
    Retorna 200 com has_errors=true se houver erros.
    Retorna 404 com has_errors=false se não houver erros.

    Aceita os mesmos formatos que /render-latex.
    """
    latex_code, images, err = _parse_latex_request()
    if err:
        return err

    pdf_bytes, error_log = latex_service.render_latex_to_pdf(latex_code, images)

    if error_log:
        return jsonify({'success': True, 'has_errors': True, 'error': error_log}), 200

    return jsonify({'success': False, 'has_errors': False, 'error': 'Nenhum erro encontrado.'}), 404


@bp.route('/markdown-to-latex', methods=['POST'])
def markdown_to_latex_route():
    """Converte Markdown para LaTeX usando pandoc."""
    data = request.get_json(silent=True)
    if not data or not isinstance(data.get('markdown'), str) or not data['markdown'].strip():
        return jsonify({'success': False, 'error': 'Corpo da requisição inválido. Chave "markdown" é obrigatória.'}), 400

    latex_code, error_msg = markdown_service.markdown_to_latex(data['markdown'])

    if error_msg:
        return jsonify({'success': False, 'error': error_msg}), 400

    return jsonify({'success': True, 'latex_code': latex_code})

