# CYBERSHIELD AI – Windows 11 Setup

## 1. தேவையானவை
- Windows 11
- Python 3.10 அல்லது அதற்கு மேல் (Python 3.11 பரிந்துரை)
- 8 GB RAM போதும்
- முதல் முறை packages install செய்ய Internet தேவை. அதன் பிறகு installed environment-ஐ offline-ல் இயக்கலாம்.

## 2. Python install
1. python.org-ல் இருந்து Python 3.11 (64-bit) install செய்யவும்.
2. Install செய்யும்போது **Add Python to PATH** tick செய்யவும்.
3. Command Prompt திறந்து `py --version` என type செய்து Enter அழுத்தவும்.

## 3. Project run
1. ZIP extract செய்யவும்.
2. `CYBERSHIELD_AI` folder திறக்கவும்.
3. `run_windows.bat` double-click செய்யவும்.
4. Installation முடிந்ததும் browser-ல் `http://localhost:8501` திறக்கும்.
5. நிறுத்த Command Prompt window-ல் Ctrl+C அழுத்தவும்.

## 4. Manual run (விருப்பம்)
```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run app.py
```

## 5. Demo flow
1. URL Intelligence Scanner-ல் `http://secure-account-check.example` போன்ற reserved `.example` test URL கொடுக்கவும்.
2. Risk score மற்றும் காரணங்களைப் பார்க்கவும்.
3. Complaint Analyzer-ல் `data/complaints.csv` sample file upload செய்யவும்.
4. Evidence Vault-ல் ஒரு test text file upload செய்து SHA-256 பார்க்கவும்.
5. URL assessment-ல் PDF report உருவாக்கவும்.

## 6. Offline behavior
- Dashboard, local URL structure rules, CSV processing, SQLite history, evidence hashing, PDF generation offline-ல் இயங்கும்.
- Live website content, DNS/IP/SSL/WHOIS, blacklist updates offline-ல் கிடைக்காது.
- இந்த build live URLs-ஐ visit செய்யாது; இது பாதுகாப்பான offline prototype.

## 7. Data locations
- `data/cybershield.db` – local database
- `evidence/` – uploaded evidence files and index
- `reports/` – generated PDF reports

## 8. Important
Use synthetic test data or material you are authorised to analyse. A score is only a triage signal, not proof. Do not upload real personal data into a student demo.
