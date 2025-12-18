# IUXL - MOOC 自动刷课工具

<div align="center">

![Version](https://img.shields.io/badge/version-2.1-blue)
![Python](https://img.shields.io/badge/python-3.9+-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)
![Platform](https://img.shields.io/badge/platform-Windows-blue)

现代化的MOOC自动刷课工具，支持批量账号管理、User-Agent轮换、实时状态监控

</div>

## ✨ 特性

### 🎯 核心功能
- ✅ **批量账号管理** - 同时管理多个MOOC账号
- ✅ **User-Agent轮换** - 16种真实浏览器UA，避免被检测
- ✅ **实时状态监控** - 可视化进度条和详细状态
- ✅ **分离式日志** - 每个账号独立日志标签页
- ✅ **现代化GUI** - 基于PyQt5的美观界面

### 🔒 反检测机制
- ✅ 随机User-Agent分配
- ✅ 多种浏览器模拟（Chrome/Firefox/Edge/Safari）
- ✅ 移动端浏览器支持
- ✅ 无头模式选项
- ✅ 静音播放

### 📊 状态可视化
- ✅ 实时进度条
- ✅ 账号状态颜色标记
- ✅ 视频播放进度显示
- ✅ 总体统计面板

## 🚀 快速开始

### 环境要求
- Python 3.9+
- Windows 10/11
- 虚拟环境（推荐）

### 安装依赖
```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate

# 安装依赖
pip install PyQt5 DrissionPage
```

### 启动程序

**注意**：iuxl.py 是GUI程序，不是命令行程序。

```bash
# 日常使用（推荐）- 只有GUI窗口，无控制台
pythonw iuxl.py

# 调试模式 - 会显示控制台，方便查看错误信息
python iuxl.py
```

**区别**：
- `pythonw` - 纯GUI运行，界面更干净
- `python` - GUI + 控制台，方便调试

## 📖 使用指南

### 1. 添加账号
打开程序后，在"📋 账号管理"标签页：
- 输入手机号、密码、课程链接
- 点击"添加账号"
- 系统会自动分配随机User-Agent

### 2. 开始刷课
- 设置播放速度（0.5x - 2.0x）
- 选择是否无头模式（后台运行）
- 点击"🚀 全部开始"

### 3. 查看状态
- 📊 **刷课状态**：实时监控每个账号的进度
- 📝 **运行日志**：按账号分离的详细日志

### 4. 导出日志
在"📝 运行日志"标签页：
- 点击"💾 导出日志"保存完整日志

## 🛠️ 技术架构

### 核心组件
```
iuxl.py
├── MoocWorker (QThread)     # 刷课工作线程
│   ├── 登录验证
│   ├── 任务获取
│   ├── 视频播放控制
│   └── UA轮换管理
│
└── MoocGUI (QMainWindow)    # 主界面
    ├── 账号管理标签页
    ├── 状态监控标签页
    └── 日志管理标签页
```

### User-Agent 池
包含16种真实浏览器UA：
- Chrome (v117-120)
- Firefox (v119-121)
- Edge (v119-120)
- Safari (macOS/iOS/iPadOS)
- Opera
- 移动端浏览器

## 📊 界面预览

```
┌─────────────────────────────────────────────────┐
│  🎓 IUXL 自动刷课工具  v2.1 | 批量刷课 | 状态分离 │
├─────────────────────────────────────────────────┤
│  📋 账号管理  |  📊 刷课状态  |  📝 运行日志      │
├─────────────────────────────────────────────────┤
│  [添加账号] 手机号: 138****1234                 │
│          密码: ********                          │
│          课程链接: https://moocs.unipus.cn/...   │
│  [🚀 全部开始] [⏹️ 全部停止] [速度: 1.0x]       │
├─────────────────────────────────────────────────┤
│  📱 账号列表                                     │
│  序号 手机号      状态    进度  UA               │
│  1    138****1234 ✅完成   100% Chrome 120       │
│  2    139****5678 🔄运行中  45% Firefox 121      │
└─────────────────────────────────────────────────┘
```

**注意**：这是GUI程序，不是命令行工具。推荐使用 `pythonw iuxl.py` 运行，这样不会有黑色的控制台窗口。

## ⚙️ 配置文件

### 账号配置 (mooc_accounts.json)
```json
[
  {
    "phone": "13812345678",
    "password": "your_password",
    "course_url": "https://moocs.unipus.cn/course/...",
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)..."
  }
]
```

## 🔍 技术细节

### 反检测策略
1. **User-Agent轮换** - 每个账号分配不同浏览器UA
2. **随机延时** - 避免固定时间间隔
3. **无头模式** - 可选的后台运行
4. **静音播放** - 自动静音视频

### 视频处理
- 自动识别iframe中的视频元素
- 支持倍速播放（0.5x - 2.0x）
- 实时进度监控
- 自动处理暂停/卡顿

### 任务管理
- 智能识别视频/作业任务
- 跳过已完成课程
- 支持中断后继续

## ⚠️ 免责声明

本工具仅供学习和技术研究使用，请勿用于商业用途。使用本工具时请遵守相关平台的服务条款和法律法规。

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 🙏 致谢

- [DrissionPage](https://github.com/g1879/DrissionPage) - 浏览器自动化
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) - GUI框架

---

<div align="center">
<b>IUXL</b> - 让MOOC学习更高效
</div>