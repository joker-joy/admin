import uvicorn

if __name__ == "__main__":
    # 加入 reload_dirs 明确指定监听目录，完美兼容 Windows
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True, reload_dirs=["."])