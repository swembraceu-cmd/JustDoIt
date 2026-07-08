# JustDoIt

JustDoIt 是一个轻量级桌面待办事项应用，使用 Python 原生 Tkinter 实现，重点适配 Windows 和 UOS/统信等 Linux 桌面环境。界面采用三栏布局：左侧分类导航，中间任务列表，右侧任务详情，适合日常任务记录、分类管理和完成状态跟踪。

## 功能特性

- 任务新增、编辑、删除、完成/取消完成
- 按重要、进行中、已完成、所有任务查看
- 自定义分类，并按分类筛选任务
- 支持任务优先级、截止日期、标签和备注
- 已完成任务一键清空
- 搜索任务标题、分类、备注和标签
- 自绘任务列表和滚动条，减少 UOS 字体/控件兼容问题
- 本地 JSON 存储，无需数据库和网络服务
- 支持 Windows `.exe` 和 Linux/UOS `.deb` 打包

## 环境要求

源码运行只依赖 Python 标准库。

推荐环境：

- Windows：Python 3.10 或更新版本
- UOS/统信：建议使用兼容目标系统 glibc 的环境打包
- 面向 UOS glibc 2.28 的 `.deb`：推荐在 Ubuntu 18.04 + Python 3.7 环境打包

## 本地运行

```bash
python main.py
```

项目不需要安装第三方依赖，`requirements.txt` 仅保留说明：

```text
# stdlib only
```

## 数据存储

开发环境下，任务数据保存在项目目录的 `todos.json` 中。

Linux/UOS 打包运行后，数据默认保存在：

```text
~/.local/share/justdoit/todos.json
```

如果旧版本曾使用过 `~/.local/share/todo-desk/todos.json`，程序会自动兼容读取旧数据。

## Linux/UOS 打包为 deb

在 Ubuntu 18.04 环境中安装基础依赖：

```bash
sudo apt update
sudo apt install -y python3.7 python3.7-venv python3-pip binutils dpkg-dev tk
```

执行打包脚本：

```bash
PYTHON_BIN=/usr/bin/python3.7 ./packaging/linux/build_deb.sh 1.0.0
```

生成文件位于：

```text
dist/justdoit_1.0.0_amd64.deb
```

安装：

```bash
sudo dpkg -i dist/justdoit_1.0.0_amd64.deb
```

如果缺少依赖，可执行：

```bash
sudo apt -f install
```

## Windows 打包

项目包含 PyInstaller spec 文件：

```text
JustDoIt.spec
```

安装 PyInstaller 后可执行：

```bash
pyinstaller JustDoIt.spec
```

生成结果位于 `dist/` 目录。

## 项目结构

```text
.
├── main.py                      # 主窗口和主要交互逻辑
├── dialogs.py                   # 添加/编辑任务、分类管理弹窗
├── storage.py                   # JSON 数据存储和兼容处理
├── requirements.txt             # 依赖说明
├── JustDoIt.spec                # Windows PyInstaller 打包配置
├── justdoit.ico                 # 应用图标
└── packaging/
    └── linux/
        └── build_deb.sh         # Linux/UOS deb 打包脚本
```

## 说明

JustDoIt 是本地桌面应用，不会上传任务数据。`todos.json`、`build/`、`dist/`、缓存文件和日志文件已通过 `.gitignore` 排除，不建议提交到仓库。
