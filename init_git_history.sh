#!/bin/bash
# Run once from inside the project root to set up a logical git history.
# Safe to delete after running.
set -e

git init -b main 2>/dev/null || git init

git add .gitignore backend/requirements.txt backend/config.py \
        backend/utils/__init__.py backend/utils/logger.py backend/utils/file_utils.py \
        backend/pipeline/__init__.py backend/routes/__init__.py .env.example
git commit -m "Scaffold backend: config, logging, file utils"

git add backend/pipeline/pdf_handler.py backend/pipeline/preprocessor.py \
        backend/pipeline/clarity_checker.py
git commit -m "Add PDF-to-image conversion, deskew/denoise preprocessing, blur detection"

git add backend/pipeline/claude_vision.py
git commit -m "Add Claude Vision extraction module"

git add backend/pipeline/land_record_extractor.py backend/pipeline/agreement_extractor.py \
        backend/pipeline/id_extractor.py backend/pipeline/bank_extractor.py \
        backend/pipeline/doc_classifier.py
git commit -m "Add per-document extractors and document type classifier"

git add backend/pipeline/name_matcher.py backend/pipeline/cross_verifier.py
git commit -m "Add cross-script fuzzy name matching and cross-document verification checks"

git add backend/pipeline/report_generator.py
git commit -m "Add color-coded PDF report generation"

git add backend/routes/upload.py backend/routes/verify.py backend/routes/report.py \
        backend/app.py backend/Dockerfile
git commit -m "Wire up Flask API routes and app entrypoint"

git add frontend/
git commit -m "Add React + TypeScript + Tailwind frontend"

git add docker-compose.yml README.md
git commit -m "Add docker-compose setup and project documentation"

echo ""
echo "Done. Log:"
git log --oneline
