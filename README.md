# Farmers For Forests — Document Verification System

An AI-powered document verification system I built during my internship with
[Farmers For Forests](https://farmersforforests.org), an NGO running a
40-year Carbon Credit Program with smallholder farmers across Maharashtra.

## The Problem

Every farmer enrolled in the program submits a bundle of documents — land
records (7/12 Extract / Gaav Namuna Saat, written in Marathi), legal
agreements, identity cards, bank passbooks, and stakeholder meeting paperwork.
NGO staff were checking all of this by hand: verifying scan quality,
cross-referencing names across documents, confirming land areas matched
between the agreement and the official record. It worked, but it didn't
scale, and small inconsistencies were easy to miss.

## What I Built

A pipeline that automates the entire review using **Anthropic's Claude
Vision** instead of a traditional OCR stack. Rather than running documents
through an OCR engine and then parsing noisy text, I send the document image
straight to Claude and get back structured JSON — including farmer name,
village, survey number, and land area read directly off Marathi/Devanagari
text, with no separate OCR step in between.

On top of extraction, the system cross-verifies the whole bundle for a given
farmer:

- **Document Clarity Check** — Laplacian variance blur detection (score 0–100)
- **AI Document Classification** — auto-detects document type from filename heuristics + Claude Vision
- **Marathi/Devanagari Extraction** — native script recognition, no separate OCR
- **Name Consistency** — fuzzy matching across documents, with a character-by-character
  Devanagari → Roman transliteration so it generalizes to any Marathi name
  rather than relying on a fixed list (handles "रमेश शंकर पाटील" vs
  "Ramesh S. Patil" showing up as the same person)
- **Land Area Consistency** — confirms the agreement area doesn't exceed the official land record
- **Completeness Check** — flags missing mandatory documents
- **PDF Report Generation** — color-coded PASS/WARNING/FAIL report per farmer

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, Flask |
| AI/OCR | Anthropic Claude Vision (primary), Tesseract (fallback) |
| Image Processing | OpenCV, Pillow, pdf2image, PyMuPDF |
| Fuzzy Matching | rapidfuzz |
| PDF Reports | ReportLab |
| Frontend | React 18, TypeScript, Tailwind CSS, Vite, lucide-react |
| Containers | Docker, Docker Compose |

## Prerequisites

- Python 3.11+
- Node.js 18+
- Poppler (PDF → image conversion; PyMuPDF kicks in as a fallback if it's missing)
- Tesseract OCR (optional fallback only)
- An Anthropic API key — [console.anthropic.com](https://console.anthropic.com/)

```bash
# Poppler
brew install poppler                     # macOS
sudo apt-get install poppler-utils       # Ubuntu/Debian
choco install poppler                    # Windows (Chocolatey)

# Tesseract (optional)
brew install tesseract tesseract-lang                # macOS
sudo apt-get install tesseract-ocr tesseract-ocr-mar  # Ubuntu/Debian
```

## Setup

```bash
cd farmers-for-forests
cp .env.example .env
# add your ANTHROPIC_API_KEY in .env

# Backend
cd backend
python -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                # http://localhost:5000

# Frontend (new terminal)
cd frontend
npm install
npm run dev                  # http://localhost:3000
```

Open `http://localhost:3000` in your browser.

### Docker alternative

```bash
cp .env.example .env   # add ANTHROPIC_API_KEY
docker-compose up --build
```

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:5000`

## Trying It Out

1. Open `http://localhost:3000`
2. Upload a farmer's document set: a 7/12 land record PDF, agreement PDF, ID image, bank passbook image
3. Click **Run Verification**
4. Review the results dashboard
5. Download the PDF report

## API Reference

```bash
# Upload documents
curl -X POST http://localhost:5000/api/upload \
  -F "files[]=@7_12_extract.pdf" \
  -F "files[]=@agreement.pdf" \
  -F "files[]=@aadhaar.jpg" \
  -F "files[]=@passbook.jpg"

# Response: {"session_id": "f3a1b2c4-...", "files": [...]}

# Run verification
curl -X POST http://localhost:5000/api/verify/<session_id>

# Get results
curl http://localhost:5000/api/results/<session_id>

# Download PDF report
curl http://localhost:5000/api/report/<session_id> -o verification_report.pdf

# Health check
curl http://localhost:5000/health
```

## Project Structure

```
farmers-for-forests/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── pipeline/
│   │   ├── clarity_checker.py
│   │   ├── claude_vision.py
│   │   ├── doc_classifier.py
│   │   ├── land_record_extractor.py
│   │   ├── agreement_extractor.py
│   │   ├── id_extractor.py
│   │   ├── bank_extractor.py
│   │   ├── name_matcher.py
│   │   ├── cross_verifier.py
│   │   └── report_generator.py
│   ├── routes/
│   │   ├── upload.py
│   │   ├── verify.py
│   │   └── report.py
│   └── utils/
│       ├── file_utils.py
│       └── logger.py
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── UploadZone.tsx
│   │   │   ├── DocumentList.tsx
│   │   │   ├── VerifyButton.tsx
│   │   │   ├── ResultsDashboard.tsx
│   │   │   ├── CheckCard.tsx
│   │   │   ├── FarmerSummary.tsx
│   │   │   └── StatusBadge.tsx
│   │   └── services/
│   │       └── api.ts
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

## Document Types Supported

| Document | Mandatory | Extraction |
|----------|-----------|------------|
| Land Record (7/12) | Yes | Farmer name, village, taluka, district, survey #, land area, all names |
| Agreement | Yes | Farmer name, land area, village, survey #, date |
| ID Card (Aadhaar/Voter/PAN) | Yes | Name, ID number (masked), DOB, ID type |
| Bank Passbook | Yes | Account holder, account #, bank name, IFSC |
| Declaration | No | Name mismatch explanation |
| Farmer / Meeting / Water Source Photo | No | Classification only |
| Attendance Sheet / MOM / Feedback Form | No | Classification only |

## Troubleshooting

| Problem | Fix |
|---|---|
| "Poppler not found" | `brew install poppler` / `sudo apt-get install poppler-utils` |
| "Claude API error" | Check `ANTHROPIC_API_KEY` in `.env` — should start with `sk-ant-` |
| "File too large" | 20MB max per file; compress the scan/photo |
| "No text extracted" from land record | Make sure the scan isn't upside-down — auto-deskew handles minor tilt but not heavy skew |
| CORS errors | Confirm backend is on port 5000 and `VITE_API_URL` points to it |

## Notes to myself / next steps

- A single unreadable optional document (e.g. a blurry meeting photo) doesn't
  fail mandatory-document checks, but a blurry mandatory document does — I
  went back and forth on how strict the clarity check should be here and
  landed on treating mandatory vs. optional documents differently.
- ReportLab's default fonts don't render Devanagari — the JSON output and the
  dashboard display Marathi text fine, but the PDF report needs a Unicode
  font (e.g. Noto Sans Devanagari) registered before farmer names show up
  correctly in the downloadable report.
- Haven't load-tested this against a large batch of farmers yet — works
  cleanly on individual bundles so far. Batch upload + an aggregate
  pass/fail view across all enrolled farmers is the next thing I'd build.
- No manual-override path yet — once a check fails, there's no way for staff
  to mark "reviewed manually, this is fine" and have that recorded.

---

Built during my internship with Farmers For Forests, Carbon Credit Program (Maharashtra).
— Pinakin Sharma
