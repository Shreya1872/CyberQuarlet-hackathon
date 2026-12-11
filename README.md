# CyberQuarlet-hackathon
## 24 Hour Hackathon Project

### AI-Powered Secure Examination Paper Generation and Leakage Detection System

## 1. Project Overview

GHOST PAPER (CYBERQUARLET) is a secure examination management system designed to prevent question paper leakage and ensure the integrity of examination papers.

The system generates unique question papers for different examination centres, protects them using RSA digital signatures, verifies document authenticity, and detects possible question paper leaks through text similarity analysis.

It also provides trustee-based authorization and secure paper release mechanisms.

## 2. Problem Statement

Traditional examination systems face several security challenges:

- Question paper leakage before examinations.
- Unauthorized access to confidential papers.
- Difficulty identifying the source of leaked questions.
- Possibility of modifying question papers without detection.
- Lack of secure examination paper distribution.

GHOST PAPER addresses these challenges using digital security and intelligent text analysis.

## 3. Key Features

### 1. Automated Question Paper Generation
- Generates 500 unique question papers.
- Assigns papers to examination centres (101–600).
- Each paper contains 90 questions.
- Generates separate question papers and answer keys.

### 2. RSA Digital Signature
- Uses RSA public-key cryptography.
- Signs generated PDF documents using a private key.
- Creates separate digital signature files.
- Helps ensure document integrity and authenticity.

### 3. Signature Verification
- Verifies PDF signatures using the corresponding public key.
- Identifies authentic and tampered documents.
- Detects missing signatures.
- Provides a verification report.

### 4. Question Paper Leakage Detection
- Accepts suspected leaked question text.
- Compares submitted text with stored questions.
- Uses text similarity analysis.
- Displays matching questions and similarity percentages.
- Categorizes leakage risk.

### 5. Trustee Authorization
- Supports multiple trustee approvals.
- Validates trustee credentials.
- Records approval information.

### 6. Secure Paper Release
- Validates examination centre credentials.
- Checks paper availability.
- Generates an authorization token.
- Maintains release activity records.

### 7. Audit Trail
- Records important system activities.
- Maintains timestamps and event details.
- Helps track examination-related operations.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Backend API development |
| React | Frontend development |
| SQLite | Database management |
| RSA Cryptography | Digital signing and verification |
| ReportLab | PDF generation |
| Pandas | Question dataset processing |
| Difflib | Text similarity detection |
| HTML, CSS, JavaScript | Frontend development |

## 5. System Workflow

1. Load the question dataset.
2. Generate 500 unique question papers.
3. Create separate answer keys.
4. Convert question papers and answer keys into PDFs.
5. Digitally sign PDFs using RSA private keys.
6. Verify signatures using RSA public keys.
7. Allow secure examination paper release.
8. Analyse suspected leaked questions.
9. Maintain audit logs of system activities.

## 6. Project Structure

```text
GHOST-PAPER/
│
├── frontend/
│   ├── app.py
│   ├── static/
│   └── templates/
│
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── paper_generator.py
│   ├── generate_pdf.py
│   ├── sign_all_papers.py
│   ├── verify_keys.py
│   ├── keys/
│   │   ├── private_key.pem
│   │   └── public_key.pem
│   ├── generated_papers/
│   │   └── pdf/
│   └── .env
│
├── README.md
└── requirements.txt
```

*The structure above is a simplified representation. Additional project files may be present.*

## 7. Installation and Setup

### Prerequisites
- Python 3.10 or above
- Node.js and npm
- Visual Studio Code
- Git

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Navigate to the Project

```bash
cd GHOST-PAPER
```

### Step 3: Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file inside the backend directory if your private-key implementation requires it.

### Step 5: Run the Backend

```bash
python app.py
```

Backend runs at:

```text
http://127.0.0.1:5001
```

### Step 6: Run the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the frontend URL displayed in the terminal.

## 8. Important API Endpoints

| Endpoint | Method | Function |
|---|---|---|
| `/` | GET | Backend status |
| `/health` | GET | Health check |
| `/api/status` | GET | Dashboard status |
| `/questions` | GET | Retrieve questions |
| `/questions` | POST | Add questions |
| `/api/generate` | POST | Generate one paper |
| `/api/generate-all` | POST | Generate all papers |
| `/api/approve` | POST | Trustee approval |
| `/api/release` | POST | Secure paper release |
| `/api/leak-check` | POST | Detect suspected leaks |
| `/api/audit` | GET | View audit logs |
| `/api/generate-pdfs` | POST | Generate and sign PDFs |
| `/api/verify-pdfs` | GET/POST | Verify PDF signatures |

## 9. Security Mechanisms

- RSA-based digital signatures.
- Private and public key pair management.
- PDF integrity verification.
- Trustee-based authorization.
- Secure release authorization.
- Audit logging.
- Similarity-based leakage investigation.

## 10. Expected Output

- 500 unique question papers.
- 500 corresponding answer keys.
- 1000 generated PDF documents.
- Digital signatures for generated PDFs.
- Verification report showing authentic, tampered and missing signatures.
- Leakage detection results with similarity percentages.
- Examination activity audit records.

## 11. Future Scope

- Integration of advanced AI-based leakage detection.
- Biometric authentication for trustees.
- Cloud-based secure examination paper storage.
- Blockchain-based examination audit records.
- Advanced anomaly detection for unauthorized access.
- Integration with institutional examination platforms.

## 12. Conclusion

GHOST PAPER – CYBERQUARLET provides a secure and intelligent approach to examination paper management. By combining automated paper generation, RSA digital signatures, document verification, and leakage detection, the system aims to improve examination security, maintain document integrity, and reduce the risk of unauthorized question paper distribution.

---





