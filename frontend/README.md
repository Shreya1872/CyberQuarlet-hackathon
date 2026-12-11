# Ghost Paper — Hackathon MVP

## Run (Windows / VS Code)
1. Extract this folder and open it in VS Code.
2. In terminal:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
3. Open http://127.0.0.1:5000

## Demo credentials
- Trustees: T1 / trustee1pass through T5 / trustee5pass (approve with any 3 distinct IDs).
- Centre: C001 / centre-demo-pass
- Generate `PAPER-DEMO-01`, approve with 3 trustees, then release from C001.

## Question CSV schema
`question_id,topic,question,option_a,option_b,option_c,option_d,answer,difficulty,setter_id`
The bundled CSV is synthetic demo data, not real exam content. Replace it with approved questions.
The generator enforces 10 topics × 9 questions and a maximum of 6 questions per setter on each paper.

## Release-time demo
Set `RELEASE_TIME_UTC` to an ISO-8601 UTC timestamp in the future before starting the app, e.g.
`$env:RELEASE_TIME_UTC="2026-12-10T18:00:00Z"`
Leave it unset to demo immediate release. The app simulates a trusted-time service; it does not provide production-grade time-lock cryptography.

## Important scope / security disclosures
- The 200-byte offline object is an authorization token only. The encrypted paper must already be cached at the centre; sending 90 questions inside 200 bytes is impossible.
- AES-GCM encrypts the paper at rest/in transit in this demo; HMAC signs compact release claims.
- Trustee approvals are a demo 3-of-5 gate, not cryptographic threshold decryption. For a production design, use audited threshold cryptography (e.g. Shamir secret sharing + authenticated share handling) and independent trusted time infrastructure.
- The leak matcher reports candidate papers/setters and similarity evidence only. It must never be presented as proof or used for automatic punishment.
- This is a hackathon prototype, not a production examination system. Use HTTPS, a real identity provider, hardware-backed key storage, immutable external audit logs, independent security review and a robust time authority before deployment.
