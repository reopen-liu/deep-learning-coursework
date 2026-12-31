"""从仓库根目录运行 python HW2/app.py。"""

import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from HW2.task import run
from shared.server import create_app

app = create_app(2, run)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8002)
