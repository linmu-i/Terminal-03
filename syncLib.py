#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
只同步 Git 仓库中的指定文件夹（如 include/ 和 src/）
首次运行：稀疏克隆
再次运行：增量拉取
"""

import os
import sys
import subprocess
from pathlib import Path

# ========== 配置区（请按需修改）==========
REPO_URL = "https://github.com/linmu-i/EbbGlow.git"   # 替换为真实仓库地址
LIB_DIR = "Terminal-03/lib/EbbGlow"                       # 本地存放目录（相对或绝对路径）
SPARSE_DIRS = ["EbbGlow/include", "EbbGlow/source", "EbbGlow/lib"]                       # 需要同步的文件夹列表
# =========================================

def run_git_cmd(cmd, cwd=None, capture_output=False):
    """执行 git 命令，出错时抛出异常"""
    try:
        if capture_output:
            result = subprocess.run(
                cmd, cwd=cwd, check=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True
            )
            return result.stdout.strip()
        else:
            subprocess.run(cmd, cwd=cwd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Git 命令执行失败: {' '.join(cmd)}", file=sys.stderr)
        if e.stderr:
            print(e.stderr, file=sys.stderr)
        sys.exit(1)

def check_git_version():
    """检查 Git 版本是否 >= 2.25（支持稀疏检出 + --filter=blob:none）"""
    version_str = run_git_cmd(["git", "--version"], capture_output=True)
    # 输出类似 "git version 2.34.1"
    parts = version_str.split()
    for part in parts:
        if part[0].isdigit():
            ver = part.split('.')
            if len(ver) >= 2:
                major, minor = int(ver[0]), int(ver[1])
                if major > 2 or (major == 2 and minor >= 25):
                    return True
            break
    print(f"错误: Git 版本过低（需要 >= 2.25），当前版本 {version_str}", file=sys.stderr)
    return False

def main():
    # 切换到脚本所在目录（保证相对路径稳定）
    script_dir = Path(__file__).parent.resolve()
    lib_path = script_dir / LIB_DIR

    # 检查 Git 是否可用及版本
    try:
        run_git_cmd(["git", "--version"], capture_output=True)
    except FileNotFoundError:
        print("错误: 未找到 Git 命令，请先安装 Git 并添加到 PATH", file=sys.stderr)
        sys.exit(1)
    if not check_git_version():
        sys.exit(1)

    git_dir = lib_path / ".git"
    if not git_dir.exists():
        # ----- 首次克隆 -----
        print("首次运行，正在初始化稀疏克隆 ...")
        # 确保父目录存在
        lib_path.parent.mkdir(parents=True, exist_ok=True)
        # 执行 sparse clone
        run_git_cmd([
            "git", "clone", "--filter=blob:none", "--sparse",
            REPO_URL, str(lib_path)
        ])
        # 设置要检出的文件夹
        run_git_cmd(["git", "sparse-checkout", "set"] + SPARSE_DIRS, cwd=lib_path)
        print(f"初始化完成，已拉取 {SPARSE_DIRS} 文件夹")
    else:
        # ----- 增量更新 -----
        print("更新已有仓库 ...")
        # 确保 sparse-checkout 配置仍然生效（防止被人为改动）
        run_git_cmd(["git", "sparse-checkout", "set"] + SPARSE_DIRS, cwd=lib_path)
        # 拉取远程更新（快进合并，避免意外合并）
        run_git_cmd(["git", "pull", "--ff-only"], cwd=lib_path)
        print("更新完成")

if __name__ == "__main__":
    main()