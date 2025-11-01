#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速启动脚本 - 自动端口检测和选择
"""

import socket
import sys
import subprocess
import time
import datetime
import platform

def check_port_available(port):
    """检查端口是否可用"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('localhost', port))
            return True
    except OSError:
        return False

def find_available_port(start_port=8081):
    """查找可用端口"""
    for port in range(start_port, start_port + 10):
        if check_port_available(port):
            return port
    return None

def kill_existing_servers():
    """终止占用端口的Python服务器进程（不终止当前进程）"""
    import os
    current_pid = os.getpid()
    
    try:
        # 检查8081端口是否被占用
        if check_port_available(8081):
            return False  # 端口空闲，无需清理
        
        # 如果端口被占用，尝试找到占用该端口的进程并终止
        try:
            # Windows下使用netstat查找占用端口的进程
            result = subprocess.run(
                ['netstat', '-ano'], 
                capture_output=True, 
                text=True, 
                check=False
            )
            
            # 查找占用8081端口的进程ID
            for line in result.stdout.split('\n'):
                if ':8081' in line and 'LISTENING' in line:
                    parts = line.split()
                    if len(parts) > 4:
                        pid = parts[-1]
                        try:
                            pid_int = int(pid)
                            # 不终止当前进程
                            if pid_int != current_pid:
                                subprocess.run(
                                    ['taskkill', '/F', '/PID', pid], 
                                    capture_output=True, 
                                    check=False
                                )
                                time.sleep(1)
                                return True
                        except ValueError:
                            pass
        except Exception:
            pass
        
        return False
    except Exception as e:
        print(f"[WARN] 清理进程时出现警告: {e}")
        return False

def print_banner(port):
    """打印启动横幅"""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    python_version = sys.version.split()[0]
    os_info = platform.system()
    
    banner = f"""
{'='*60}
  悬崖行走实验服务器 - Cliff Walking RL Experiment
{'='*60}
  启动时间: {now}
  运行环境: {os_info}, Python {python_version}
  监听端口: {port}
{'='*60}
"""
    print(banner)
    print(f"  访问地址: http://localhost:{port}")
    print(f"  网络地址: http://0.0.0.0:{port}")
    print()
    print("  按 Ctrl+C 停止服务器")
    print('='*60)
    print()

def start_server(port):
    """启动服务器"""
    # 先打印横幅
    print_banner(port)
    
    try:
        # 禁用不必要的日志
        import logging
        logging.getLogger('werkzeug').setLevel(logging.ERROR)
        logging.getLogger('socketio').setLevel(logging.ERROR)
        logging.getLogger('engineio').setLevel(logging.ERROR)
        
        # 启动服务器
        from app import app, socketio
        socketio.run(app, debug=False, host='0.0.0.0', port=port, log_output=False)
        
    except KeyboardInterrupt:
        print("\n")
        print('='*60)
        print("  [INFO] 服务器已停止")
        print('='*60)
    except Exception as e:
        print("\n")
        print('='*60)
        print(f"  [ERROR] 服务器启动失败: {e}")
        print('='*60)

def main():
    """主函数"""
    print('\n正在启动悬崖行走实验服务器...\n')
    
    # 检查依赖
    print("[1/4] 检查依赖...", end=' ')
    try:
        import flask
        import flask_socketio
        import numpy
        print("✓")
    except ImportError as e:
        print("✗")
        print(f"  [ERROR] 缺少依赖: {e}")
        print("  正在安装依赖...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("  [OK] 依赖安装完成")
        except subprocess.CalledProcessError:
            print("  [ERROR] 依赖安装失败，请手动运行: pip install -r requirements.txt")
            return
    
    # 清理现有进程
    print("[2/4] 检查端口状态...", end=' ')
    if kill_existing_servers():
        print("已清理占用进程")
    else:
        print("端口空闲")
    
    # 查找可用端口
    print("[3/4] 查找可用端口...", end=' ')
    port = find_available_port()
    if port is None:
        print("✗")
        print("  [ERROR] 无法找到可用端口（8081-8090均被占用）")
        return
    print(f"端口 {port}")
    
    # 启动服务器
    print("[4/4] 启动服务器...")
    print()
    
    # 启动服务器（会显示横幅）
    start_server(port)

if __name__ == "__main__":
    main()
