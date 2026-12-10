from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import hashlib


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "infra/modules/data/lambda"
DESTINATION = Path("/tmp/signalo-lambda")

DESTINATION.mkdir(parents=True, exist_ok=True)

for name in ("backup-monitor", "photo-retention"):
    source = SOURCE / name / "handler.py"
    destination = DESTINATION / f"{name}.zip"

    entry = ZipInfo(
        filename="handler.py",
        date_time=(2020, 1, 1, 0, 0, 0),
    )

    entry.create_system = 3
    entry.external_attr = 0o100644 << 16

    with ZipFile(destination, "w") as archive:
        archive.writestr(
            entry,
            source.read_bytes(),
            compress_type=ZIP_STORED,
        )

    checksum = hashlib.sha256(
        destination.read_bytes()
    ).hexdigest()

    print(f"{name}: {checksum}")
