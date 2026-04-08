from flask import Flask, request, send_file
from facturas import procesar_pdfs_en_memoria, exportar_a_excel_bytes

app = Flask(__name__, static_folder=".", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf"}


def allowed_file(filename):
    return filename and "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return send_file("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    archivos = request.files.getlist("pdf_files")
    pdf_files = [archivo for archivo in archivos if archivo and allowed_file(archivo.filename)]

    if not pdf_files:
        return "No se recibieron archivos PDF válidos. Solo se puede subir archivos de Enel.", 400

    resultados = procesar_pdfs_en_memoria(pdf_files)
    if not resultados:
        return "No se pudo extraer ningún dato de las facturas. Verifica los archivos de Enel.", 400

    excel_buffer = exportar_a_excel_bytes(resultados)
    if not excel_buffer:
        return "Error al generar el archivo Excel.", 500

    return send_file(
        excel_buffer,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        download_name="facturas_enel.xlsx",
        as_attachment=True,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5051)
