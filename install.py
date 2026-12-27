"""
Our Live 跨平台一键安装脚本（Windows / macOS / Linux，仅依赖 Python 3.10+ 标准库）。

功能：
1. 将插件文件部署到 Antigravity 全局插件目录（默认 ~/.gemini/config/plugins/our-live），或在当前目录就地配置；
2. 创建隔离的 .venv 并安装 requirements.txt；
3. 自动下载本地 INT8 量化中文语义模型 Xenova/bge-small-zh-v1.5（约 23 MB，支持 HuggingFace / ModelScope 自动切换）；
4. 自动生成适配当前系统与路径的 mcp_config.json 与 hooks.json；
5. 若尚无 data/core_memory.md，从模板自动初始化（绝不覆盖已有记忆）；
6. 自动运行端到端自检脚本 tests/verify_our_live.py。
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

MODEL_FILES = [
    ("onnx/model_quantized.onnx", "model_quantized.onnx"),
    ("tokenizer.json", "tokenizer.json"),
    ("tokenizer_config.json", "tokenizer_config.json"),
    ("special_tokens_map.json", "special_tokens_map.json"),
    ("config.json", "config.json"),
]

MIRRORS = {
    "huggingface": "https://huggingface.co/Xenova/bge-small-zh-v1.5/resolve/main/{src}",
    "modelscope": "https://modelscope.cn/models/Xenova/bge-small-zh-v1.5/resolve/master/{src}",
}

COPY_ITEMS = [
    "plugin.json",
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    "requirements.txt",
    "rules",
    "skills",
    "server",
    "tests",
    "data/core_memory.example.md",
    "data/portrait.example.md",
]


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def venv_python(root: Path) -> Path:
    if is_windows():
        return root / ".venv" / "Scripts" / "python.exe"
    return root / ".venv" / "bin" / "python"


def copy_plugin_files(src_root: Path, dst_root: Path) -> None:
    if src_root.resolve() == dst_root.resolve():
        print(f"[1/5] 已在目标目录中，跳过复制：{dst_root}")
        return

    print(f"[1/5] 部署插件文件到：{dst_root}")
    dst_root.mkdir(parents=True, exist_ok=True)
    for rel in COPY_ITEMS:
        src = src_root / rel
        dst = dst_root / rel
        if not src.exists():
            continue
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "_tmp_test_data"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def setup_venv(target: Path) -> Path:
    py = venv_python(target)
    if not py.exists():
        print(f"[2/5] 创建隔离虚拟环境：{target / '.venv'}")
        subprocess.run([sys.executable, "-m", "venv", str(target / ".venv")], check=True)
    else:
        print(f"[2/5] 复用已有虚拟环境：{target / '.venv'}")

    print("      安装 Python 依赖（requirements.txt）...")
    subprocess.run(
        [str(py), "-m", "pip", "install", "--upgrade", "pip"],
        check=False,
    )
    subprocess.run(
        [str(py), "-m", "pip", "install", "-r", str(target / "requirements.txt")],
        check=True,
    )
    return py


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "our-live-installer/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as fh:
        shutil.copyfileobj(resp, fh)


def download_model(target: Path, mirror: str) -> None:
    model_dir = target / "data" / "bge-small-zh-v1.5"
    model_dir.mkdir(parents=True, exist_ok=True)

    missing = [(src, dst) for src, dst in MODEL_FILES if not (model_dir / dst).exists()]
    if not missing:
        print(f"[3/5] 本地 ONNX 模型已就绪：{model_dir}")
        return

    mirror_order = (
        ["modelscope", "huggingface"]
        if mirror == "modelscope"
        else ["huggingface", "modelscope"]
        if mirror == "huggingface"
        else ["huggingface", "modelscope"]
    )
    print(f"[3/5] 下载离线 INT8 中文向量模型（约 23 MB）到：{model_dir}")
    for src_rel, dst_name in missing:
        dest = model_dir / dst_name
        last_err: Exception | None = None
        for m in mirror_order:
            url = MIRRORS[m].format(src=src_rel)
            print(f"      -> [{m}] {dst_name} ...")
            try:
                download_file(url, dest)
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                if dest.exists():
                    dest.unlink(missing_ok=True)
                print(f"         下载失败（{exc}），尝试备用源...")
        if last_err is not None:
            raise RuntimeError(
                f"模型文件 {dst_name} 下载失败，请检查网络或尝试 `--mirror modelscope`：{last_err}"
            )


def write_configs(target: Path, py_exe: Path) -> None:
    print("[4/5] 生成适配当前系统的 mcp_config.json / hooks.json 并初始化模板...")
    mcp_cfg = {
        "mcpServers": {
            "our-live-memory": {
                "command": str(py_exe),
                "args": ["-X", "utf8", str(target / "server" / "memory_mcp.py")],
                "env": {
                    "PYTHONIOENCODING": "utf-8",
                    "OUR_LIVE_DATA_DIR": str(target / "data"),
                },
            }
        }
    }
    (target / "mcp_config.json").write_text(
        json.dumps(mcp_cfg, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    hook_py = ".venv\\Scripts\\python.exe" if is_windows() else ".venv/bin/python"
    hook_script = "server\\session_hook.py" if is_windows() else "server/session_hook.py"
    hooks_cfg = {
        "our-live-session-recall": {
            "SessionStart": [
                {
                    "type": "command",
                    "command": f"{hook_py} -X utf8 {hook_script}",
                    "timeout": 10,
                }
            ]
        }
    }
    (target / "hooks.json").write_text(
        json.dumps(hooks_cfg, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    core_path = target / "data" / "core_memory.md"
    example_path = target / "data" / "core_memory.example.md"
    if not core_path.exists() and example_path.exists():
        shutil.copy2(example_path, core_path)
        print(f"      已从模板创建初始核心记忆：{core_path}")
    else:
        print(f"      保留已有核心记忆文件：{core_path}")


def run_verify(target: Path, py_exe: Path) -> None:
    print("[5/5] 运行端到端自检脚本 tests/verify_our_live.py ...")
    subprocess.run(
        [str(py_exe), "-X", "utf8", str(target / "tests" / "verify_our_live.py")],
        cwd=str(target),
        check=True,
    )


def main() -> None:
    src_root = Path(__file__).resolve().parent
    default_target = Path.home() / ".gemini" / "config" / "plugins" / "our-live"

    parser = argparse.ArgumentParser(description="安装并配置 Our Live Antigravity 记忆插件")
    parser.add_argument(
        "--target",
        type=Path,
        default=default_target,
        help=f"安装目标目录（默认：{default_target}）",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="直接在当前仓库目录就地配置（适合已 clone 到 ~/.gemini/config/plugins/our-live 的场景）",
    )
    parser.add_argument(
        "--mirror",
        choices=["auto", "huggingface", "modelscope"],
        default="auto",
        help="ONNX 中文向量模型下载源（中国大陆用户推荐 --mirror modelscope）",
    )
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="跳过安装后的端到端自检测试",
    )
    args = parser.parse_args()

    target = src_root if args.in_place else args.target.expanduser().resolve()
    copy_plugin_files(src_root, target)
    py_exe = setup_venv(target)
    download_model(target, args.mirror)
    write_configs(target, py_exe)
    if not args.skip_verify:
        run_verify(target, py_exe)

    print("\n✅ Our Live 安装完成！")
    print(f"   安装目录：{target}")
    print("   - Antigravity 用户：重启 Antigravity（或在插件管理中刷新/启用 our-live）即可生效。")
    print("   - 多 AI 共享大脑（Claude / Cursor / Codex / DeepSeek Harness / Cherry Studio 等）：")
    print("     无需重复安装！直接将下方标准 MCP 配置（指向同一个 OUR_LIVE_DATA_DIR）接入其他 AI 客户端，")
    print("     并把 rules/AGENTS.md 加入其规则/系统提示词，即可让多个 AI 共用一份记忆并共同署名续写成长镜像册：\n")
    print((target / "mcp_config.json").read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    main()
