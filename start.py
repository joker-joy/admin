import os
import sys
import subprocess
import platform

# ================= 配置区 =================
# 你的 conda 环境绝对路径（根据截图）
CONDA_ENV_PATH = r"D:\Conda\envs\new_confi"

# 你的项目路径（假设 start.py 在项目根目录）
ROOT = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(ROOT, "backend")
FRONTEND = os.path.join(ROOT, "frontend")
# ==========================================

IS_WIN = platform.system() == "Windows"

if IS_WIN:
    VENV_PY = os.path.join(CONDA_ENV_PATH, "python.exe")
    VENV_UVICORN = os.path.join(CONDA_ENV_PATH, "Scripts", "uvicorn.exe")
else:
    VENV_PY = os.path.join(CONDA_ENV_PATH, "bin", "python")
    VENV_UVICORN = os.path.join(CONDA_ENV_PATH, "bin", "uvicorn")

# 检查环境是否存在
if not os.path.exists(VENV_PY):
    sys.exit(f"❌ 找不到 Python：{VENV_PY}，请检查路径是否正确")

print(f"✅ 成功锁定虚拟环境: {CONDA_ENV_PATH}")
print("✅ 正在启动后端 (热重载) 和 前端 (HMR)...\n")

# 复制当前环境变量，把 conda 环境的路径加进去（模拟激活）
env = os.environ.copy()
env["PATH"] = os.path.dirname(VENV_PY) + os.pathsep + env.get("PATH", "")

# 1. 启动后端
# 注意：这里直接调用环境里的 uvicorn.exe，并且带上 --reload
backend_proc = subprocess.Popen(
    [VENV_UVICORN, "main:app", "--reload", "--port", "8000"],
    cwd=BACKEND,
    env=env
)

# 2. 启动前端
# 前端直接用全局的 npm 就行，不需要 conda 环境
frontend_proc = subprocess.Popen(
    ["npm", "run", "dev"],
    cwd=FRONTEND,
    shell=IS_WIN
)

try:
    # 阻塞主进程，保持运行
    backend_proc.wait()
    frontend_proc.wait()
except KeyboardInterrupt:
    print("\n🛑 正在关闭前后端服务...")
    backend_proc.terminate()
    frontend_proc.terminate()
    print("👋 拜拜！")