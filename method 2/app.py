import os
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from backend.pdf_reader import extract_text
from backend.gemini_qmaker import generate_mcqs

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    try:
        num_questions = int(request.form.get("num_questions", 15))
    except ValueError:
        return jsonify({"error": "num_questions must be a number"}), 400

    # Save file and extract text (same pattern as method1)
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)
    
    if len(file.read()) > 5 * 1024 * 1024:
        return jsonify({"error": "File too large"}), 400
    file.seek(0)

    text = extract_text(file_path)
    if not text or text == "Unsupported file format":
        return jsonify({"error": "Could not extract text from file"}), 400

    # Generate MCQs using Gemini
    try:
        mcqs = generate_mcqs(text, num_questions=num_questions)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    if not mcqs:
        return jsonify({"error": "Could not generate questions. Try a different file."}), 400

    return jsonify({"questions": mcqs, "total": len(mcqs)})


if __name__ == "__main__":
    app.run(debug=True)