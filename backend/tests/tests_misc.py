from pathlib import Path
from models.helper_models import get_stage_paths
from services.ingest_service import _cleanup_stage_subtree
from services.ocr_service import ensure_text_layer
import sys
#random test script to test cleanup of stage subtree


try:
    path = Path("/tmp/sheila/raw/farrells-3.pdf")
    stage_paths = get_stage_paths("sheila")
    _cleanup_stage_subtree(stage_paths.raw, path.relative_to(stage_paths.raw), "test cleanup")
except Exception as e:
    print("test cleanup failed:", e)
    sys.exit(1)