# LanShare

局域网文件共享工具。零配置，启动即用，浏览器上传下载。

<p align="center">
<img src="1.png" width="700" alt="desktop">
</p>

<p align="center">
<img src="2.png" width="300" alt="mobile">
</p>

## 功能

- 浏览器拖拽/点击上传文件到电脑
- 手机扫码直接访问（终端显示二维码）
- 文件列表实时搜索
- 断点续传下载（Range 请求）
- 杂志排版风格界面，桌面/移动端自适应

## 安装

```bash
pip install jinja2 qrcode
```

## 使用

**直接启动：**

```bash
python lanshare.py
```

**指定参数：**

```bash
python lanshare.py --dir /path/to/share --port 8080
```

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--dir` | 当前目录 | 共享目录路径 |
| `--host` | 0.0.0.0 | 监听地址 |
| `--port` | 8000 | 监听端口 |
| `--no-open` | - | 不自动打开浏览器 |
| `--no-qr` | - | 不显示终端二维码 |

**Windows 双击启动：**

```cmd
start.bat
```

**Linux / macOS：**

```bash
chmod +x start.sh && ./start.sh
```

## 依赖

- Python 3.10+
- jinja2
- qrcode

## License

[MIT](LICENSE)
