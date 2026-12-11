
import qrcode
import json
from pathlib import Path

BASE = Path("generated_papers/online")
QR_FOLDER = Path("generated_papers/qr_codes")

QR_FOLDER.mkdir(parents=True, exist_ok=True)

count = 0

for paper in sorted(BASE.glob("centre_*.csv")):

    if paper.stem.endswith("_manifest"):
        continue

    signature = paper.with_name(
        paper.stem + "_signature.bin"
    )

    manifest = paper.with_name(
        paper.stem + "_manifest.json"
    )

    if not signature.exists() or not manifest.exists():
        print(paper.stem, "MISSING SIGNATURE OR MANIFEST")
        continue

    stored = json.loads(
        manifest.read_text(encoding="utf-8")
    )

    data = {
        "centre": paper.stem,
        "paper": paper.name,
        "sha256": stored["h"],
        "signature": signature.name
    }

    qr = qrcode.QRCode(
        version=1,
        box_size=10,
        border=4
    )

    qr.add_data(json.dumps(data))
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    image.save(
        QR_FOLDER / f"{paper.stem}_QR.png"
    )

    print(paper.stem, "QR GENERATED")
    count += 1

print("\n========== QR SUMMARY ==========")
print("QR codes generated:", count)
print("QR folder:", QR_FOLDER)