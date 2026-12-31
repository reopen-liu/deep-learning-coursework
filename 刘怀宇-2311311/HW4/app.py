"""从仓库根目录运行 python HW4/app.py。"""

import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from HW4.task import run
from shared.server import create_app

app = create_app(4, run)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8004)
