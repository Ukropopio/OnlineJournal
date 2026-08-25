import sys
import asyncio
from importlib import reload

import uvicorn


# 1. Apply the policy immediately at the top of the file
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", reload=True)