"""
辅（zuo）助（bi）小工具
可将文本显示在工具中，极域无法查看到工具的窗口
"""

import sys
import os
import ctypes
from PyQt5.QtWidgets import (QApplication, QMainWindow, QTextEdit,
                             QStatusBar, QVBoxLayout, QWidget,
                             QHBoxLayout, QLineEdit, QPushButton,
                             QLabel, QShortcut)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QTextCursor, QColor, QKeySequence, QTextCharFormat, QIcon

import icons_rc

# 定义 Windows API 常量
WDA_EXCLUDEFROMCAPTURE = 0x00000011
WDA_NONE = 0x00000000

# 用于全局热键的 Windows API
try:
    from ctypes import wintypes

    user32 = ctypes.WinDLL('user32', use_last_error=True)

    # 定义函数原型
    user32.RegisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT)
    user32.RegisterHotKey.restype = wintypes.BOOL
    user32.UnregisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int)
    user32.UnregisterHotKey.restype = wintypes.BOOL

    # 热键常量
    MOD_ALT = 0x0001
    MOD_CONTROL = 0x0002
    VK_HOME = 0x24
    VK_S = 0x53
except:
    # 非Windows平台
    pass

# 资源文件路径（打包后使用）
ICON_PATH = ":/icon/blank.ico"


class TextEditor(QMainWindow):
    def __init__(self, file_path=None):
        super().__init__()
        self.central_widget = None
        self.file_path = file_path
        self.search_results = []
        self.current_search_index = -1
        self.init_ui()
        self.setWindowTitle(" ")
        self.setGeometry(100, 100, 800, 600)
        self.setFont(QFont('Microsoft YaHei UI', 10))
        # 设置窗口图标
        self.setWindowIcon(QIcon(ICON_PATH))

        # 设置窗口置顶
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        # 注册全局热键
        self.register_hotkeys()

        # 显示提示
        self.show_tip()

        # 初始防录屏状态
        self.protection_enabled = False

    def init_ui(self):
        # 创建中央部件
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        main_layout = QVBoxLayout(self.central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)

        # 创建搜索框布局
        search_layout = QHBoxLayout()
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(5)

        # 搜索框
        self.search_label = QLabel("搜索:")
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("输入搜索内容...")
        self.search_box.textChanged.connect(self.perform_search)

        # 搜索结果导航
        self.prev_button = QPushButton("上一条")
        self.prev_button.clicked.connect(self.go_to_previous_result)
        self.prev_button.setEnabled(False)

        self.next_button = QPushButton("下一条")
        self.next_button.clicked.connect(self.go_to_next_result)
        self.next_button.setEnabled(False)

        self.result_label = QLabel("0/0")
        self.result_label.setFixedWidth(60)
        self.result_label.setAlignment(Qt.AlignCenter)

        # 添加到搜索布局
        search_layout.addWidget(self.search_label)
        search_layout.addWidget(self.search_box)
        search_layout.addWidget(self.prev_button)
        search_layout.addWidget(self.next_button)
        search_layout.addWidget(self.result_label)

        # 添加到主布局
        main_layout.addLayout(search_layout)

        # 创建文本编辑器
        self.text_edit = QTextEdit()
        self.text_edit.setFont(QFont("Microsoft Yahei UI", 12))
        main_layout.addWidget(self.text_edit)

        # 创建状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # 加载文件（如果提供了路径）
        if self.file_path and os.path.exists(self.file_path):
            self.load_file()

        # 设置初始状态
        self.status_bar.showMessage("按Home键隐藏窗口，按Ctrl+Alt+S显示窗口 | 窗口已置顶")

        # 添加快捷键
        self.setup_shortcuts()

    def show_tip(self):
        # 保存当前文本
        current_text = self.text_edit.toHtml()

        # 添加测试提示
        tip = "<h1 style='color:red;'>请一定测试Home按键是否可以隐藏窗口！！！</h1>"
        self.text_edit.setHtml(tip)

        # 设置定时器，2秒后恢复原始内容
        QTimer.singleShot(2000, lambda: self.text_edit.setHtml(current_text))

    def setup_shortcuts(self):
        # 搜索快捷键
        search_shortcut = QShortcut(QKeySequence("Ctrl+F"), self)
        search_shortcut.activated.connect(self.focus_search_box)

        # 搜索结果导航快捷键
        next_shortcut = QShortcut(QKeySequence("F3"), self)
        next_shortcut.activated.connect(self.go_to_next_result)

        prev_shortcut = QShortcut(QKeySequence("Shift+F3"), self)
        prev_shortcut.activated.connect(self.go_to_previous_result)

        # 切换置顶状态快捷键
        toggle_top_shortcut = QShortcut(QKeySequence("Ctrl+T"), self)
        toggle_top_shortcut.activated.connect(self.toggle_topmost)

    def toggle_topmost(self):
        """切换窗口置顶状态"""
        if self.windowFlags() & Qt.WindowStaysOnTopHint:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
            self.status_bar.showMessage("取消窗口置顶", 2000)
        else:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
            self.status_bar.showMessage("窗口已置顶", 2000)
        self.show()  # 重新显示窗口以应用标志更改

    def focus_search_box(self):
        """将焦点设置到搜索框"""
        self.search_box.setFocus()
        self.search_box.selectAll()

    def perform_search(self):
        """执行搜索操作"""
        search_text = self.search_box.text()
        self.search_results = []
        self.current_search_index = -1

        if not search_text:
            self.clear_highlights()
            self.prev_button.setEnabled(False)
            self.next_button.setEnabled(False)
            self.result_label.setText("0/0")
            return

        # 获取文档内容
        document = self.text_edit.document()
        cursor = QTextCursor(document)

        # 搜索格式设置
        format = QTextCharFormat()
        format.setBackground(QColor(255, 255, 0))  # 黄色背景高亮

        # 清除之前的高亮
        self.clear_highlights()

        # 执行搜索
        cursor.beginEditBlock()

        # 重置到文档开头
        cursor.movePosition(QTextCursor.Start)

        # 查找所有匹配项
        while True:
            cursor = document.find(search_text, cursor)
            if cursor.isNull():
                break

            # 添加高亮
            cursor.mergeCharFormat(format)
            # 保存结果位置
            self.search_results.append(cursor.position())

        cursor.endEditBlock()

        # 更新UI
        total_results = len(self.search_results)
        if total_results > 0:
            self.prev_button.setEnabled(True)
            self.next_button.setEnabled(True)
            self.go_to_next_result()  # 跳转到第一个结果
        else:
            self.prev_button.setEnabled(False)
            self.next_button.setEnabled(False)
            self.result_label.setText("0/0")
            self.status_bar.showMessage(f"未找到: '{search_text}'", 3000)

    def clear_highlights(self):
        """清除所有高亮"""
        document = self.text_edit.document()
        cursor = QTextCursor(document)

        # 清除格式
        format = QTextCharFormat()
        format.setBackground(Qt.transparent)  # 透明背景

        cursor.beginEditBlock()
        cursor.movePosition(QTextCursor.Start)

        # 选择整个文档
        cursor.movePosition(QTextCursor.End, QTextCursor.KeepAnchor)
        cursor.mergeCharFormat(format)

        cursor.endEditBlock()

        # 强制重绘文本编辑区
        self.text_edit.viewport().update()

    def go_to_next_result(self):
        """导航到下一个搜索结果"""
        if not self.search_results:
            return

        if self.current_search_index < len(self.search_results) - 1:
            self.current_search_index += 1
        else:
            self.current_search_index = 0  # 循环到第一个结果

        self.highlight_current_result()

    def go_to_previous_result(self):
        """导航到上一个搜索结果"""
        if not self.search_results:
            return

        if self.current_search_index > 0:
            self.current_search_index -= 1
        else:
            self.current_search_index = len(self.search_results) - 1  # 循环到最后一个结果

        self.highlight_current_result()

    def highlight_current_result(self, selectFlag=True):
        """高亮当前搜索结果并滚动到位置"""
        if not self.search_results or self.current_search_index < 0:
            return

        position = self.search_results[self.current_search_index]

        # 创建光标并定位
        cursor = QTextCursor(self.text_edit.document())
        cursor.setPosition(position)

        # 选择匹配文本
        cursor.movePosition(QTextCursor.Left, QTextCursor.KeepAnchor, len(self.search_box.text()))

        # 设置高亮格式
        format = QTextCharFormat()
        format.setBackground(QColor(255, 200, 0))  # 橙色高亮当前结果

        # 应用格式
        cursor.mergeCharFormat(format)

        # 滚动到位置
        self.text_edit.setTextCursor(cursor)
        self.text_edit.ensureCursorVisible()

        # 更新结果计数
        total_results = len(self.search_results)
        self.result_label.setText(f"{self.current_search_index + 1}/{total_results}")

        # 强制重绘文本编辑区
        self.text_edit.viewport().update()

    def register_hotkeys(self):
        """使用原生Windows API注册全局热键"""
        try:
            # 注册Home键
            if user32.RegisterHotKey(self.winId().__int__(), 1, 0, VK_HOME):
                self.status_bar.showMessage("全局热键已注册: Home隐藏", 3000)
            else:
                self.status_bar.showMessage("Home键注册失败，将无法紧急隐藏！！！", 5000)

            # 注册Ctrl+Alt+S
            if user32.RegisterHotKey(self.winId().__int__(), 2, MOD_CONTROL | MOD_ALT, VK_S):
                self.status_bar.showMessage("全局热键已注册: Ctrl+Alt+S显示", 3000)
            else:
                self.status_bar.showMessage("Ctrl+Alt+S注册失败", 5000)
        except Exception as e:
            # 如果注册失败，使用备用方案
            self.status_bar.showMessage(f"全局热键注册失败: {str(e)}", 5000)
            QTimer.singleShot(0, self.fallback_hotkey_warning)

    def fallback_hotkey_warning(self):
        """显示热键备用方案警告"""
        self.status_bar.showMessage("警告: 全局热键不可用", 10000)

    def unregister_hotkeys(self):
        """注销全局热键"""
        try:
            user32.UnregisterHotKey(self.winId().__int__(), 1)
            user32.UnregisterHotKey(self.winId().__int__(), 2)
        except:
            pass

    def hide_window(self):
        """隐藏窗口"""
        # 在隐藏前禁用防录屏保护
        self.disable_window_protection()

        self.hide()
        self.status_bar.showMessage("窗口已隐藏，按Ctrl+Alt+S显示", 3000)

    def show_window(self):
        """显示窗口"""
        self.show()
        self.raise_()  # 将窗口置于最前面
        self.activateWindow()  # 激活窗口

        # 重新启用防录屏保护
        self.enable_window_protection()

        self.status_bar.showMessage("窗口已显示", 2000)

    def load_file(self):
        """加载文件内容"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                self.text_edit.setHtml(content)
        except Exception as e:
            self.text_edit.setPlainText(f"无法加载文件: {str(e)}")

    def save_file(self):
        """保存文件"""
        if not self.file_path:
            return

        try:
            with open(self.file_path, 'w', encoding='utf-8') as file:
                file.write(self.text_edit.toHtml())
                self.status_bar.showMessage(f"文件已保存: {self.file_path}", 3000)
        except Exception as e:
            self.status_bar.showMessage(f"保存失败: {str(e)}", 5000)

    def closeEvent(self, event):
        """窗口关闭时注销热键并保存文件"""
        self.unregister_hotkeys()
        self.save_file()
        event.accept()

    def nativeEvent(self, eventType, message):
        """处理原生Windows事件"""
        try:
            msg = ctypes.wintypes.MSG.from_address(message.__int__())
            if msg.message == 0x0312: # WM_HOTKEY
                if msg.wParam == 1: # Home键
                    self.hide_window()
                    return True, 0
                elif msg.wParam == 2: # Ctrl+Alt+S
                    self.show_window()
                    return True, 0
        except:
            pass
        return False, 0

    def set_window_protection(self):
        """使用 Windows API 设置窗口防录屏"""
        self.enable_window_protection()

    def enable_window_protection(self):
        """启用防录屏保护"""
        try:
            hwnd = self.winId().__int__()
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
            self.protection_enabled = True
            self.status_bar.showMessage("保护已启用", 3000)
        except Exception as e:
            self.status_bar.showMessage(f"保护失败，请一定留意！！！: {e}", 5000)

    def disable_window_protection(self):
        """禁用防录屏保护"""
        try:
            hwnd = self.winId().__int__()
            ctypes.windll.user32.SetWindowDisplayAffinity(hwnd, WDA_NONE)
            self.protection_enabled = False
        except Exception as e:
            pass


def main():
    app = QApplication(sys.argv)
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True) # 启用高分屏缩放支持
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True) # 使用高分屏像素贴图

    # 从命令行参数获取文件路径（如果有）
    file_path = sys.argv[1] if len(sys.argv) > 1 else None

    editor = TextEditor(file_path)
    editor.show()

    # 启用防录屏保护
    editor.set_window_protection()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()