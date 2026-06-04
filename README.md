# Protractor

这是一个用 Python Tkinter 编写的图片量角器工具，可以在图片上选择测量点并计算角度。

## 功能

- 上传图片进行角度测量
- 左键选点测量
- 右键拖拽平移图片
- Ctrl + 鼠标滚轮缩放图片
- 重置测量标记

## 直接运行

Windows 用户可以运行：

```powershell
dist\protractor.exe
```

## 源码运行

安装依赖：

```powershell
python -m pip install Pillow
```

启动：

```powershell
python protractor.py
```

## 打包

仓库保留了 `protractor.spec`，可以使用 PyInstaller 重新打包：

```powershell
pyinstaller protractor.spec
```

`build/` 是构建中间目录，已默认排除；`dist/protractor.exe` 是已打包的可执行文件。
