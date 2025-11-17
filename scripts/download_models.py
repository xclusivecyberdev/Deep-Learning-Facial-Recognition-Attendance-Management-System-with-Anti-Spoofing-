#!/usr/bin/env python3
"""
Download Pre-trained Models
Downloads all required ML models for face detection, recognition, and anti-spoofing
"""
import os
import sys
from pathlib import Path
import urllib.request
from tqdm import tqdm

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from config.settings import settings


class DownloadProgressBar(tqdm):
    """Progress bar for file downloads"""

    def update_to(self, b=1, bsize=1, tsize=None):
        if tsize is not None:
            self.total = tsize
        self.update(b * bsize - self.n)


def download_file(url: str, output_path: str):
    """Download a file with progress bar"""
    with DownloadProgressBar(
        unit="B", unit_scale=True, miniters=1, desc=output_path
    ) as t:
        urllib.request.urlretrieve(url, filename=output_path, reporthook=t.update_to)


def main():
    """Download all required models"""
    logger.info("Downloading pre-trained models...")

    # Create model directory
    model_dir = Path(settings.MODEL_DIR)
    model_dir.mkdir(parents=True, exist_ok=True)

    # Model URLs (placeholder - replace with actual URLs or implement downloading from model hubs)
    models = {
        "insightface_buffalo_l": {
            "url": "https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip",
            "path": model_dir / "buffalo_l.zip",
            "description": "InsightFace Buffalo L model for face recognition",
        },
        # Add more models as needed
    }

    logger.info(f"\n{'='*60}")
    logger.info("Model Download Information")
    logger.info(f"{'='*60}\n")

    logger.warning(
        "⚠️  Note: Automatic model download is not fully implemented in this version."
    )
    logger.info("\nTo set up models, please follow these steps:\n")

    logger.info("1. InsightFace Models (Face Recognition):")
    logger.info("   - Install: pip install insightface")
    logger.info(
        "   - Models will be auto-downloaded on first use\n"
    )

    logger.info("2. RetinaFace Model (Face Detection):")
    logger.info("   - Install: pip install retinaface")
    logger.info(
        "   - Model will be auto-downloaded on first use\n"
    )

    logger.info("3. MTCNN Model (Alternative Face Detection):")
    logger.info("   - Install: pip install mtcnn")
    logger.info(
        "   - Model will be auto-downloaded on first use\n"
    )

    logger.info("4. Anti-Spoofing Model (Liveness Detection):")
    logger.info(
        "   - Option A: Train your own model using ml_training/scripts/train_antispoofing.py"
    )
    logger.info(
        "   - Option B: Download pre-trained model from: [URL to be provided]"
    )
    logger.info(
        f"   - Place model at: {model_dir}/liveness_model.pth\n"
    )

    logger.info("5. Verify Installation:")
    logger.info("   - Run: python scripts/test_models.py\n")

    logger.info(f"{'='*60}\n")

    # Create placeholder files
    readme_path = model_dir / "README.md"
    with open(readme_path, "w") as f:
        f.write("# Models Directory\n\n")
        f.write("Place your trained models here:\n\n")
        f.write("- `liveness_model.pth` - Anti-spoofing model\n")
        f.write("- Other custom models as needed\n\n")
        f.write(
            "Most models (InsightFace, RetinaFace, MTCNN) will be auto-downloaded by their respective libraries.\n"
        )

    logger.info(f"✓ Created model directory: {model_dir}")
    logger.info(f"✓ Created README: {readme_path}")
    logger.info("\n✅ Model setup information displayed.")
    logger.info(
        "   Follow the steps above to complete model installation.\n"
    )


if __name__ == "__main__":
    main()
