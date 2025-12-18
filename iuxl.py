"""
IUXL 自动刷课工具 - GUI版本 v2.1
基于 PyQt5 + DrissionPage
支持批量账号刷课 + 状态分离显示 + User-Agent轮换
适用于：中国高校外语慕课平台（UMOOCs）
"""

import sys
import json
import os
import time
import random
from datetime import datetime

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QTableWidget, QTableWidgetItem,
    QTabWidget, QGroupBox, QDoubleSpinBox, QCheckBox,
    QMessageBox, QHeaderView, QProgressBar, QSplitter, QTabWidget
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette, QBrush

from DrissionPage import ChromiumPage, ChromiumOptions


# 配置文件路径
CONFIG_FILE = "mooc_accounts.json"

# User-Agent 池 - 多种浏览器和版本，模拟真实用户
USER_AGENTS = [
    # Chrome
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
    
    # Edge
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    
    # Firefox
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:119.0) Gecko/20100101 Firefox/119.0",
    
    # Safari
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15",
    
    # 更多Chrome变体
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 OPR/105.0.0.0",
    
    # 移动端浏览器（模拟移动设备）
    "Mozilla/5.0 (Linux; Android 10; SM-G973F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
]


class MoocWorker(QThread):
    """刷课工作线程"""
    log_signal = pyqtSignal(int, str)  # 账号索引, 日志消息
    progress_signal = pyqtSignal(int, int, str)  # 账号索引, 进度, 状态
    finished_signal = pyqtSignal(int, bool, str)  # 账号索引, 是否成功, 消息
    
    def __init__(self, account_index, phone, password, course_url, speed=1.0, headless=True, user_agent=None):
        super().__init__()
        self.account_index = account_index
        self.phone = phone
        self.password = password
        self.course_url = course_url
        self.speed = speed
        self.headless = headless
        self.user_agent = user_agent or random.choice(USER_AGENTS)
        self.running = True
        self.page = None
    
    def log(self, msg):
        """发送日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_signal.emit(self.account_index, f"[{timestamp}] {msg}")    
    def run(self):
        try:
            self.log("🚀 启动浏览器...")
            self.log(f"🌐 使用User-Agent: {self.user_agent[:60]}...")
            
            # 配置浏览器
            co = ChromiumOptions()
            co.auto_port()
            
            if self.headless:
                co.headless()
                co.set_argument('--window-size=1920,1080')
            
            co.set_argument('--disable-gpu')
            co.set_argument('--no-sandbox')
            co.set_argument('--mute-audio')
            co.set_argument('--disable-blink-features=AutomationControlled')
            
            # 设置自定义User-Agent
            co.set_user_agent(self.user_agent)
            
            self.page = ChromiumPage(co)
            
            # 登录
            if not self.login():
                self.finished_signal.emit(self.account_index, False, "登录失败")
                return
            
            # 进入课程
            self.log(f"📚 进入课程...")
            self.page.get(self.course_url)
            time.sleep(3)
            
            # 开始刷课
            self.run_course()
            
            self.finished_signal.emit(self.account_index, True, "刷课完成")
            
        except Exception as e:
            self.log(f"❌ 错误: {e}")
            self.finished_signal.emit(self.account_index, False, str(e))
        finally:
            if self.page:
                try:
                    self.page.quit()
                except:
                    pass
    
    def login(self):
        """登录MOOC平台"""
        login_url = "https://sso.unipus.cn/sso/gl/login?service=https://moocs.unipus.cn/login/cas/callback?goto=%252F"
        
        for attempt in range(3):
            if not self.running:
                return False
                
            self.log(f"🔐 登录中... (尝试 {attempt + 1}/3)")
            
            try:
                self.page.get(login_url)
                time.sleep(3)
                
                # 输入手机号
                phone_input = self.page.ele('#phone', timeout=5)
                if phone_input:
                    phone_input.clear()
                    phone_input.input(self.phone)
                
                time.sleep(0.5)
                
                # 输入密码
                password_input = self.page.ele('#password', timeout=3)
                if password_input:
                    password_input.clear()
                    password_input.input(self.password)
                
                time.sleep(0.5)
                
                # 勾选同意条款
                checkbox = self.page.ele('#agreement', timeout=2)
                if checkbox:
                    try:
                        checkbox.click()
                    except:
                        self.page.run_js("document.getElementById('agreement').click();")
                
                time.sleep(0.5)
                
                # 点击登录
                login_btn = self.page.ele('css:button.ugsso-btn-primary', timeout=3)
                if login_btn:
                    login_btn.click()
                
                # 等待登录完成
                for i in range(20):
                    time.sleep(1)
                    if 'moocs.unipus.cn' in self.page.url and 'login' not in self.page.url.lower():
                        self.log("✅ 登录成功!")
                        return True
                
            except Exception as e:
                self.log(f"⚠️ 登录出错: {e}")
            
            time.sleep(3)
        
        return False
    
    def get_task_list(self):
        """获取课程列表"""
        time.sleep(2)
        
        # 点击目录
        try:
            catalog = self.page.ele('xpath://a[contains(text(), "目录")]', timeout=2)
            if catalog:
                catalog.click()
                time.sleep(2)
        except:
            pass
        
        tasks = []
        all_links = self.page.eles('tag:a')
        
        for link in all_links:
            try:
                href = link.attr('href') or ''
                text = link.text.strip() if link.text else ''
                
                if 'task' not in href or not text:
                    continue
                if text in ['目录', '笔记', '问答', '退出', '继续学习']:
                    continue
                
                parent = link.parent()
                if not parent:
                    continue
                
                status = "unknown"
                icons = parent.eles('tag:i', timeout=0.1)
                
                for icon in icons:
                    icon_class = icon.attr('class') or ''
                    if 'left-menu' not in icon_class:
                        continue
                    if 'iccheckcircleblack24px' in icon_class:
                        status = "completed"
                        break
                    elif 'doing' in icon_class:
                        status = "in_progress"
                        break
                    elif 'undone-check' in icon_class:
                        status = "not_started"
                        break
                
                is_video = any('videoclass' in (i.attr('class') or '') for i in icons)
                is_assignment = any('zuoye' in (i.attr('class') or '') for i in icons)
                
                tasks.append({
                    'element': link,
                    'text': text.replace('\n', ' '),
                    'href': href,
                    'status': status,
                    'is_video': is_video,
                    'is_assignment': is_assignment
                })
                
            except:
                continue
        
        return tasks
    
    def find_video_frame(self):
        """查找视频iframe"""
        iframes = self.page.eles('tag:iframe')
        for iframe in iframes:
            try:
                frame = self.page.get_frame(iframe)
                video = frame.ele('tag:video', timeout=1)
                if video:
                    return frame
            except:
                continue
        return None
    
    def play_video(self):
        """播放视频"""
        frame = self.find_video_frame()
        if not frame:
            return False
        
        try:
            frame.run_js("document.querySelector('video').muted = true;")
            frame.run_js("document.querySelector('video').play();")
            frame.run_js(f"document.querySelector('video').playbackRate = {self.speed};")
            return True
        except:
            return False
    
    def wait_video_complete(self):
        """等待视频完成"""
        while self.running:
            frame = self.find_video_frame()
            if not frame:
                return False
            
            try:
                current = frame.run_js("return document.querySelector('video').currentTime;")
                duration = frame.run_js("return document.querySelector('video').duration;")
                paused = frame.run_js("return document.querySelector('video').paused;")
                
                if current and duration:
                    # 确保是数值类型
                    try:
                        current = float(current)
                        duration = float(duration)
                    except (TypeError, ValueError):
                        time.sleep(5)
                        continue
                    
                    progress = (current / duration * 100) if duration > 0 else 0
                    self.log(f"📺 进度: {progress:.1f}%")
                    
                    if paused and progress < 99:
                        self.play_video()
                    
                    if progress >= 100:
                        time.sleep(5)  # 额外等待
                        return True
            except:
                pass
            
            time.sleep(5)
        
        return False
    
    def run_course(self):
        """运行刷课"""
        completed_courses = set()
        courses_completed = 0
        
        while self.running:
            tasks = self.get_task_list()
            
            # 统计
            total = len(tasks)
            completed = sum(1 for t in tasks if t['status'] == 'completed')
            pending = [t for t in tasks if t['status'] in ['not_started', 'in_progress'] 
                      and t['is_video'] and not t['is_assignment'] 
                      and t['text'] not in completed_courses]
            
            # 更新进度
            progress = int(completed / total * 100) if total > 0 else 0
            status = f"处理中 ({completed}/{total})"
            self.progress_signal.emit(self.account_index, progress, status)
            
            if not pending:
                self.log("🎉 所有视频课程已完成!")
                break
            
            task = pending[0]
            self.log(f"📌 开始: {task['text'][:30]}")
            
            # 更新当前课程
            self.progress_signal.emit(self.account_index, progress, f"处理中 - {task['text'][:20]}")
            
            # 进入课程
            try:
                href = task['href']
                if not href.startswith('http'):
                    href = 'https://moocs.unipus.cn' + href
                self.page.get(href)
                time.sleep(3)
            except:
                completed_courses.add(task['text'])
                continue
            
            # 播放视频
            if self.play_video():
                self.log("▶️ 开始播放...")
                # 等待视频完成并实时更新进度
                if self.wait_video_complete():
                    courses_completed += 1
                    completed_courses.add(task['text'])
                    self.log(f"✅ 完成! (本次已刷 {courses_completed} 节)")
                else:
                    self.log("⚠️ 视频播放异常")
            else:
                self.log("⏭️ 跳过此课程")
                completed_courses.add(task['text'])
            
            # 重新进入课程页面
            try:
                self.page.get(self.course_url)
                time.sleep(3)
            except:
                self.log("⚠️ 重新加载课程页面失败")
                break
        
        self.log(f"🏁 刷课结束，共完成 {courses_completed} 节")
    
    def wait_video_complete(self):
        """等待视频完成（带进度更新）"""
        last_progress = -1
        stuck_count = 0
        
        while self.running:
            frame = self.find_video_frame()
            if not frame:
                return False
            
            try:
                current = frame.run_js("return document.querySelector('video').currentTime;")
                duration = frame.run_js("return document.querySelector('video').duration;")
                paused = frame.run_js("return document.querySelector('video').paused;")
                
                if current and duration:
                    try:
                        current = float(current)
                        duration = float(duration)
                    except (TypeError, ValueError):
                        time.sleep(3)
                        continue
                    
                    progress = (current / duration * 100) if duration > 0 else 0
                    
                    # 更新视频进度
                    progress_text = f"{progress:.1f}% ({int(current)}s/{int(duration)}s)"
                    self.progress_signal.emit(self.account_index, int(progress), progress_text)
                    
                    # 检测卡顿
                    if abs(progress - last_progress) < 0.1:
                        stuck_count += 1
                        if stuck_count >= 3 and paused:
                            self.log("⚠️ 视频暂停，尝试继续播放...")
                            self.play_video()
                            stuck_count = 0
                    else:
                        stuck_count = 0
                        last_progress = progress
                    
                    if progress >= 100:
                        time.sleep(3)
                        return True
            except Exception as e:
                self.log(f"⚠️ 获取进度失败: {e}")
            
            time.sleep(3)
        
        return False
    
    def stop(self):
        """停止刷课"""
        self.running = False


class MoocGUI(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.workers = []
        self.accounts = []
        self.init_ui()
        self.load_accounts()
    
    def init_ui(self):
        """初始化界面 - 现代化设计"""
        self.setWindowTitle("IUXL 自动刷课工具 v2.1")
        self.setMinimumSize(1100, 800)
        
        # 现代化配色方案
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #f8f9fa, stop:1 #e9ecef);
            }
            QTabWidget::pane {
                border: none;
                background: white;
                border-radius: 8px;
            }
            QTabBar::tab {
                background: #6c757d;
                color: white;
                padding: 8px 20px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background: #0d6efd;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 12px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 8px;
                color: #495057;
            }
            QPushButton {
                background-color: #0d6efd;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #0b5ed7;
            }
            QPushButton:pressed {
                background-color: #0a58ca;
            }
            QPushButton:disabled {
                background-color: #adb5bd;
            }
            QPushButton#dangerBtn {
                background-color: #dc3545;
            }
            QPushButton#dangerBtn:hover {
                background-color: #bb2d3b;
            }
            QPushButton#successBtn {
                background-color: #198754;
            }
            QPushButton#successBtn:hover {
                background-color: #157347;
            }
            QPushButton#secondaryBtn {
                background-color: #6c757d;
            }
            QPushButton#secondaryBtn:hover {
                background-color: #5c636a;
            }
            QTableWidget {
                border: 2px solid #dee2e6;
                border-radius: 6px;
                background-color: white;
                gridline-color: #e9ecef;
                selection-background-color: #cfe2ff;
                selection-color: #084298;
                font-size: 13px;
            }
            QHeaderView::section {
                background-color: #f8f9fa;
                border: none;
                padding: 8px;
                font-weight: bold;
                color: #495057;
            }
            QTextEdit {
                border: 2px solid #dee2e6;
                border-radius: 6px;
                background-color: #f8f9fa;
                font-family: Consolas, monospace;
                font-size: 12px;
                color: #212529;
            }
            QLineEdit, QDoubleSpinBox {
                padding: 8px;
                border: 2px solid #dee2e6;
                border-radius: 6px;
                font-size: 13px;
                background: white;
            }
            QLineEdit:focus, QDoubleSpinBox:focus {
                border-color: #0d6efd;
            }
            QCheckBox {
                spacing: 6px;
                font-size: 13px;
                color: #495057;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QProgressBar {
                border: 2px solid #dee2e6;
                border-radius: 6px;
                text-align: center;
                background: #f8f9fa;
            }
            QProgressBar::chunk {
                background-color: #198754;
                border-radius: 4px;
            }
            QLabel {
                color: #495057;
                font-size: 13px;
            }
        """)
        
        # 主布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(15, 15, 15, 15)
        
        # 标题栏
        header = QWidget()
        header.setStyleSheet("background: white; border-radius: 8px; padding: 15px;")
        header_layout = QHBoxLayout(header)
        
        title = QLabel("🎓 IUXL 自动刷课工具")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title.setStyleSheet("color: #0d6efd;")
        
        subtitle = QLabel("v2.0 | 批量刷课 | 状态分离")
        subtitle.setFont(QFont("Microsoft YaHei", 10))
        subtitle.setStyleSheet("color: #6c757d;")
        
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(subtitle)
        
        main_layout.addWidget(header)
        
        # 主标签页
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # 账号管理标签页
        account_tab = QWidget()
        self.setup_account_tab(account_tab)
        self.tabs.addTab(account_tab, "📋 账号管理")
        
        # 刷课状态标签页
        status_tab = QWidget()
        self.setup_status_tab(status_tab)
        self.tabs.addTab(status_tab, "📊 刷课状态")
        
        # 日志标签页
        log_tab = QWidget()
        self.setup_log_tab(log_tab)
        self.tabs.addTab(log_tab, "📝 运行日志")
    
    def setup_account_tab(self, parent):
        """设置账号管理标签页"""
        layout = QVBoxLayout(parent)
        layout.setSpacing(12)
        
        # 添加账号区域
        input_group = QGroupBox("➕ 添加新账号")
        input_layout = QHBoxLayout(input_group)
        input_layout.setSpacing(10)
        
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("手机号")
        input_layout.addWidget(self.phone_input)
        
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("密码")
        input_layout.addWidget(self.password_input)
        
        self.course_input = QLineEdit()
        self.course_input.setPlaceholderText("课程链接")
        self.course_input.setMinimumWidth(250)
        input_layout.addWidget(self.course_input)
        
        add_btn = QPushButton("添加账号")
        add_btn.clicked.connect(self.add_account)
        input_layout.addWidget(add_btn)
        
        layout.addWidget(input_group)
        
        # 账号列表区域
        list_group = QGroupBox("📱 账号列表")
        list_layout = QVBoxLayout(list_group)
        
        self.account_table = QTableWidget()
        self.account_table.setColumnCount(7)
        self.account_table.setHorizontalHeaderLabels(["序号", "手机号", "课程链接", "状态", "进度", "User-Agent", "操作"])
        self.account_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.account_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.account_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.account_table.setRowHeight(0, 35)
        list_layout.addWidget(self.account_table)
        
        # 按钮区域
        btn_layout = QHBoxLayout()
        
        self.start_all_btn = QPushButton("🚀 全部开始")
        self.start_all_btn.clicked.connect(self.start_all)
        btn_layout.addWidget(self.start_all_btn)
        
        self.stop_all_btn = QPushButton("⏹️ 全部停止")
        self.stop_all_btn.setObjectName("dangerBtn")
        self.stop_all_btn.clicked.connect(self.stop_all)
        self.stop_all_btn.setEnabled(False)
        btn_layout.addWidget(self.stop_all_btn)
        
        btn_layout.addStretch()
        
        # 设置区域
        settings_layout = QHBoxLayout()
        settings_layout.addWidget(QLabel("播放速度:"))
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(0.5, 2.0)
        self.speed_spin.setValue(1.0)
        self.speed_spin.setSingleStep(0.1)
        settings_layout.addWidget(self.speed_spin)
        
        settings_layout.addWidget(QLabel("  "))
        self.headless_check = QCheckBox("无头模式(后台运行)")
        self.headless_check.setChecked(True)
        settings_layout.addWidget(self.headless_check)
        
        settings_layout.addStretch()
        
        list_layout.addLayout(btn_layout)
        list_layout.addLayout(settings_layout)
        
        layout.addWidget(list_group)
    
    def setup_status_tab(self, parent):
        """设置状态监控标签页"""
        layout = QVBoxLayout(parent)
        layout.setSpacing(12)
        
        # 状态概览
        overview_group = QGroupBox("📈 总体进度")
        overview_layout = QHBoxLayout(overview_group)
        
        self.total_label = QLabel("总账号: 0")
        self.total_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.total_label.setStyleSheet("color: #0d6efd;")
        
        self.running_label = QLabel("运行中: 0")
        self.running_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.running_label.setStyleSheet("color: #198754;")
        
        self.completed_label = QLabel("已完成: 0")
        self.completed_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.completed_label.setStyleSheet("color: #198754;")
        
        self.failed_label = QLabel("失败: 0")
        self.failed_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.failed_label.setStyleSheet("color: #dc3545;")
        
        overview_layout.addWidget(self.total_label)
        overview_layout.addWidget(self.running_label)
        overview_layout.addWidget(self.completed_label)
        overview_layout.addWidget(self.failed_label)
        overview_layout.addStretch()
        
        layout.addWidget(overview_group)
        
        # 详细状态表格
        status_group = QGroupBox("🎯 各账号实时状态")
        status_layout = QVBoxLayout(status_group)
        
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(6)
        self.status_table.setHorizontalHeaderLabels(["账号", "当前课程", "状态", "进度", "视频进度", "详细信息"])
        self.status_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.status_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.status_table.setRowHeight(0, 40)
        status_layout.addWidget(self.status_table)
        
        layout.addWidget(status_group)
    
    def setup_log_tab(self, parent):
        """设置日志标签页"""
        layout = QVBoxLayout(parent)
        layout.setSpacing(12)
        
        # 日志控制
        control_layout = QHBoxLayout()
        
        clear_btn = QPushButton("🗑️ 清空所有日志")
        clear_btn.setObjectName("secondaryBtn")
        clear_btn.clicked.connect(self.clear_all_logs)
        control_layout.addWidget(clear_btn)
        
        export_btn = QPushButton("💾 导出日志")
        export_btn.setObjectName("successBtn")
        export_btn.clicked.connect(self.export_logs)
        control_layout.addWidget(export_btn)
        
        control_layout.addStretch()
        
        layout.addLayout(control_layout)
        
        # 日志标签页容器
        self.log_tabs = QTabWidget()
        self.log_tabs.setTabsClosable(True)
        self.log_tabs.tabCloseRequested.connect(self.close_log_tab)
        layout.addWidget(self.log_tabs)
    
    def add_account(self):
        """添加账号"""
        phone = self.phone_input.text().strip()
        password = self.password_input.text().strip()
        course = self.course_input.text().strip()
        
        if not phone or not password or not course:
            QMessageBox.warning(self, "提示", "请填写完整信息")
            return
        
        # 验证手机号格式
        if not re.match(r'^1[3-9]\d{9}$', phone):
            QMessageBox.warning(self, "提示", "请输入有效的11位手机号")
            return
        
        # 为每个账号分配随机User-Agent
        user_agent = random.choice(USER_AGENTS)
        
        # 添加到列表
        account = {
            'phone': phone,
            'password': password,
            'course_url': course,
            'status': '待开始',
            'progress': 0,
            'video_progress': '',
            'current_course': '',
            'user_agent': user_agent
        }
        self.accounts.append(account)
        self.update_all_tables()
        self.save_accounts()
        
        # 清空输入
        self.phone_input.clear()
        self.password_input.clear()
        self.course_input.clear()
        
        self.log_global(f"✅ 添加账号: {phone[:3]}****{phone[-4:]}")
    
    def update_all_tables(self):
        """更新所有表格"""
        # 更新账号管理表格
        self.account_table.setRowCount(len(self.accounts))
        for i, acc in enumerate(self.accounts):
            self.account_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.account_table.setItem(i, 1, QTableWidgetItem(acc['phone']))
            
            course_text = acc['course_url'][:30] + "..." if len(acc['course_url']) > 30 else acc['course_url']
            self.account_table.setItem(i, 2, QTableWidgetItem(course_text))
            
            status_item = QTableWidgetItem(acc.get('status', '待开始'))
            # 根据状态设置颜色
            status = acc.get('status', '待开始')
            if '完成' in status or '✅' in status:
                status_item.setForeground(QBrush(QColor('#198754')))
            elif '运行' in status or '🔄' in status:
                status_item.setForeground(QBrush(QColor('#0d6efd')))
            elif '失败' in status or '❌' in status or '停止' in status:
                status_item.setForeground(QBrush(QColor('#dc3545')))
            self.account_table.setItem(i, 3, status_item)
            
            progress_item = QTableWidgetItem(f"{acc.get('progress', 0)}%")
            self.account_table.setItem(i, 4, progress_item)
            
            # 显示User-Agent（截断显示）
            ua = acc.get('user_agent', '')
            ua_text = ua[:40] + "..." if len(ua) > 40 else ua
            ua_item = QTableWidgetItem(ua_text)
            ua_item.setToolTip(ua)  # 完整UA显示在提示中
            self.account_table.setItem(i, 5, ua_item)
            
            # 删除按钮
            del_btn = QPushButton("🗑️")
            del_btn.setObjectName("dangerBtn")
            del_btn.setFixedSize(60, 28)
            del_btn.clicked.connect(lambda checked, idx=i: self.delete_account(idx))
            self.account_table.setCellWidget(i, 6, del_btn)
        
        # 更新状态监控表格
        self.status_table.setRowCount(len(self.accounts))
        for i, acc in enumerate(self.accounts):
            self.status_table.setItem(i, 0, QTableWidgetItem(acc['phone']))
            
            current_course = acc.get('current_course', '')
            if current_course:
                course_text = current_course[:25] + "..." if len(current_course) > 25 else current_course
            else:
                course_text = '-'
            self.status_table.setItem(i, 1, QTableWidgetItem(course_text))
            
            status_item = QTableWidgetItem(acc.get('status', '待开始'))
            status = acc.get('status', '待开始')
            if '完成' in status or '✅' in status:
                status_item.setForeground(QBrush(QColor('#198754')))
            elif '运行' in status or '🔄' in status:
                status_item.setForeground(QBrush(QColor('#0d6efd')))
            elif '失败' in status or '❌' in status or '停止' in status:
                status_item.setForeground(QBrush(QColor('#dc3545')))
            self.status_table.setItem(i, 2, status_item)
            
            # 进度条
            progress_widget = QWidget()
            progress_layout = QVBoxLayout(progress_widget)
            progress_layout.setContentsMargins(2, 4, 2, 4)
            progress_bar = QProgressBar()
            progress_bar.setValue(acc.get('progress', 0))
            progress_bar.setFixedHeight(18)
            progress_layout.addWidget(progress_bar)
            self.status_table.setCellWidget(i, 3, progress_widget)
            
            self.status_table.setItem(i, 4, QTableWidgetItem(acc.get('video_progress', '-')))
            
            # 显示使用的浏览器类型（从UA解析）
            ua = acc.get('user_agent', '')
            browser_type = self.parse_browser_from_ua(ua)
            self.status_table.setItem(i, 5, QTableWidgetItem(browser_type))
    
    def parse_browser_from_ua(self, ua):
        """从UA解析浏览器类型"""
        if not ua:
            return "-"
        if 'Chrome' in ua and 'Edg' in ua:
            return "Edge"
        elif 'Chrome' in ua:
            return "Chrome"
        elif 'Firefox' in ua:
            return "Firefox"
        elif 'Safari' in ua and 'Chrome' not in ua:
            return "Safari"
        elif 'OPR' in ua:
            return "Opera"
        else:
            return "Unknown"
        
        # 更新概览信息
        self.update_overview()
    
    def update_overview(self):
        """更新概览信息"""
        total = len(self.accounts)
        running = sum(1 for acc in self.accounts if '运行' in acc.get('status', '') or '🔄' in acc.get('status', ''))
        completed = sum(1 for acc in self.accounts if '完成' in acc.get('status', '') or '✅' in acc.get('status', ''))
        failed = sum(1 for acc in self.accounts if '失败' in acc.get('status', '') or '❌' in acc.get('status', '') or '停止' in acc.get('status', ''))
        
        self.total_label.setText(f"总账号: {total}")
        self.running_label.setText(f"运行中: {running}")
        self.completed_label.setText(f"已完成: {completed}")
        self.failed_label.setText(f"失败: {failed}")
    
    def delete_account(self, index):
        """删除账号"""
        if 0 <= index < len(self.accounts):
            phone = self.accounts[index]['phone']
            del self.accounts[index]
            self.update_all_tables()
            self.save_accounts()
            self.log_global(f"🗑️ 删除账号: {phone[:3]}****{phone[-4:]}")
    
    def start_all(self):
        """开始所有刷课"""
        if not self.accounts:
            QMessageBox.warning(self, "提示", "请先添加账号")
            return
        
        # 检查是否有运行中的任务
        if any(w.isRunning() for w in self.workers):
            QMessageBox.warning(self, "提示", "已有任务正在运行中")
            return
        
        self.start_all_btn.setEnabled(False)
        self.stop_all_btn.setEnabled(True)
        
        speed = self.speed_spin.value()
        headless = self.headless_check.isChecked()
        
        # 清空之前的日志标签页
        self.log_tabs.clear()
        
        self.log_global(f"🚀 开始批量刷课，共 {len(self.accounts)} 个账号")
        self.log_global(f"🔐 每个账号将使用不同的User-Agent避免检测")
        
        for i, acc in enumerate(self.accounts):
            # 为每个账号创建日志标签页
            log_text = QTextEdit()
            log_text.setReadOnly(True)
            log_text.setStyleSheet("font-family: Consolas; font-size: 12px;")
            self.log_tabs.addTab(log_text, f"账号{i+1}")
            
            worker = MoocWorker(
                account_index=i,
                phone=acc['phone'],
                password=acc['password'],
                course_url=acc['course_url'],
                speed=speed,
                headless=headless,
                user_agent=acc.get('user_agent')  # 使用账号分配的UA
            )
            worker.log_signal.connect(self.log_account)
            worker.progress_signal.connect(self.update_progress)
            worker.finished_signal.connect(self.on_worker_finished)
            
            self.workers.append(worker)
            worker.start()
            
            # 账号之间间隔3秒启动，避免同时并发过多
            if i < len(self.accounts) - 1:
                time.sleep(3)
    
    def stop_all(self):
        """停止所有刷课"""
        self.log_global("⏹️ 正在停止所有任务...")
        
        for worker in self.workers:
            worker.stop()
            # 强制关闭浏览器
            if worker.page:
                try:
                    worker.page.quit()
                except:
                    pass
        
        # 等待线程结束
        for worker in self.workers:
            worker.wait(3000)  # 最多等3秒
        
        # 恢复按钮状态
        self.workers.clear()
        self.start_all_btn.setEnabled(True)
        self.stop_all_btn.setEnabled(False)
        
        # 更新账号状态
        for i in range(len(self.accounts)):
            if '运行' in self.accounts[i].get('status', ''):
                self.accounts[i]['status'] = '已停止'
        
        self.update_all_tables()
        self.log_global("⏹️ 所有任务已停止")
    
    def update_progress(self, index, progress, status):
        """更新进度"""
        if 0 <= index < len(self.accounts):
            self.accounts[index]['progress'] = progress
            
            # 区分视频进度和状态
            if progress > 0 and '%' in status:
                self.accounts[index]['video_progress'] = status
                self.accounts[index]['status'] = '运行中 🔄'
            else:
                self.accounts[index]['status'] = status
            
            self.accounts[index]['detail'] = status
            
            self.update_all_tables()
    
    def on_worker_finished(self, index, success, message):
        """工作线程完成"""
        if 0 <= index < len(self.accounts):
            status = "✅刷课完成" if success else f"❌{message}"
            self.accounts[index]['status'] = status
            self.accounts[index]['detail'] = message
            
            # 记录使用的UA
            ua = self.accounts[index].get('user_agent', '')
            browser = self.parse_browser_from_ua(ua)
            self.log_global(f"账号{index+1} ({browser}) - {status}")
            
            self.update_all_tables()
        
        # 检查是否全部完成
        all_done = all(not w.isRunning() for w in self.workers)
        if all_done:
            self.start_all_btn.setEnabled(True)
            self.stop_all_btn.setEnabled(False)
            self.workers.clear()
            self.log_global("🏁 所有任务已完成!")
    
    def log_account(self, index, msg):
        """添加账号专属日志"""
        if 0 <= index < self.log_tabs.count():
            log_widget = self.log_tabs.widget(index)
            if isinstance(log_widget, QTextEdit):
                log_widget.append(msg)
                log_widget.verticalScrollBar().setValue(
                    log_widget.verticalScrollBar().maximum()
                )
    
    def log_global(self, msg):
        """添加全局日志（显示在第一个标签页）"""
        if self.log_tabs.count() > 0:
            # 使用第一个标签页作为全局日志
            log_widget = self.log_tabs.widget(0)
            if isinstance(log_widget, QTextEdit):
                log_widget.append(f"[全局] {msg}")
                log_widget.verticalScrollBar().setValue(
                    log_widget.verticalScrollBar().maximum()
                )
    
    def clear_all_logs(self):
        """清空所有日志"""
        if self.log_tabs.count() == 0:
            return
        
        reply = QMessageBox.question(self, "确认", "确定要清空所有日志吗？")
        if reply == QMessageBox.Yes:
            for i in range(self.log_tabs.count()):
                log_widget = self.log_tabs.widget(i)
                if isinstance(log_widget, QTextEdit):
                    log_widget.clear()
            self.log_global("🗑️ 所有日志已清空")
    
    def export_logs(self):
        """导出日志"""
        if self.log_tabs.count() == 0:
            QMessageBox.warning(self, "提示", "没有日志可导出")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "导出日志", 
            f"mooc_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            "文本文件 (*.txt)"
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"MOOC刷课日志 - {datetime.now()}\n")
                    f.write("=" * 60 + "\n\n")
                    
                    for i in range(self.log_tabs.count()):
                        tab_name = self.log_tabs.tabText(i)
                        log_widget = self.log_tabs.widget(i)
                        if isinstance(log_widget, QTextEdit):
                            content = log_widget.toPlainText()
                            if content.strip():
                                f.write(f"\n【{tab_name}】\n")
                                f.write("-" * 40 + "\n")
                                f.write(content)
                                f.write("\n")
                
                QMessageBox.information(self, "成功", f"日志已导出到:\n{filename}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出失败: {e}")
    
    def close_log_tab(self, index):
        """关闭日志标签页"""
        # 保留第一个标签页（全局日志）
        if index == 0:
            QMessageBox.information(self, "提示", "全局日志标签页不可关闭")
            return
        self.log_tabs.removeTab(index)
    
    def save_accounts(self):
        """保存账号"""
        data = []
        for acc in self.accounts:
            data.append({
                'phone': acc['phone'],
                'password': acc['password'],
                'course_url': acc['course_url']
            })
        
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load_accounts(self):
        """加载账号"""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                for acc in data:
                    # 如果旧配置没有UA，随机分配一个
                    user_agent = acc.get('user_agent') or random.choice(USER_AGENTS)
                    
                    self.accounts.append({
                        'phone': acc['phone'],
                        'password': acc['password'],
                        'course_url': acc['course_url'],
                        'status': '待开始',
                        'progress': 0,
                        'video_progress': '',
                        'current_course': '',
                        'detail': '',
                        'user_agent': user_agent
                    })
                
                self.update_all_tables()
                self.log_global(f"📂 已加载 {len(self.accounts)} 个账号")
            except Exception as e:
                self.log_global(f"⚠️ 加载账号失败: {e}")
    
    def save_accounts(self):
        """保存账号"""
        try:
            data = []
            for acc in self.accounts:
                data.append({
                    'phone': acc['phone'],
                    'password': acc['password'],
                    'course_url': acc['course_url'],
                    'user_agent': acc.get('user_agent', '')  # 保存UA
                })
            
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log_global(f"⚠️ 保存账号失败: {e}")
    
    def closeEvent(self, event):
        """关闭窗口"""
        if any(w.isRunning() for w in self.workers):
            reply = QMessageBox.question(
                self, "确认", 
                "有任务正在运行，确定要退出吗？\n正在运行的任务将被强制停止。",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                event.ignore()
                return
        
        # 停止所有工作线程
        for worker in self.workers:
            worker.stop()
            worker.wait(3000)
        
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = MoocGUI()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
