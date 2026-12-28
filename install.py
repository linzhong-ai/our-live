"""
Our Live 跨平台一键安装脚本（v2.0.0 · Windows / macOS / Linux，仅依赖 Python 3.10+ 标准库）。

功能：
1. 将插件文件部署到 Antigravity 全局插件目录（默认 ~/.gemini/config/plugins/our-live），或在当前目录就地配置；
2. 创建隔离的 .venv 并安装 requirements.txt；
3. 自动将 23 MB 本地 INT8 中文语义模型下载到全电脑共享目录 ~/.our-live/models/bge-small-zh-v1.5（多 AI 安装仅需下载一次）；
4. 采用 v1.3.0 统一根目录（~/.our-live/）：为当前 AI 分配专属读写日记本 agents/<agent_id>/，自动无损迁移旧版 data/ 数据，并生成 local_agent.json、mcp_config.json 与 hooks.json；
5. 自动运行端到端自检脚本 tests/verify_our_live.py。
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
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
    "data/self_note.example.md",
]


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def sanitize_agent_id(raw: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z._-]+", "-", (raw or "").strip().lower()).strip("-._")
    return cleaned[:48] or "default"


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
            shutil.copytree(
                src,
                dst,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "_tmp_test_data", "_tmp_test_home"),
            )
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
    subprocess.run([str(py), "-m", "pip", "install", "--upgrade", "pip"], check=False)
    subprocess.run([str(py), "-m", "pip", "install", "-r", str(target / "requirements.txt")], check=True)
    return py


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "our-live-installer/1.3"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as fh:
        shutil.copyfileobj(resp, fh)


def download_model(target: Path, shared_home: Path, mirror: str) -> Path:
    model_dir = shared_home / "models" / "bge-small-zh-v1.5"
    legacy_model_dir = target / "data" / "bge-small-zh-v1.5"

    # 若旧插件目录已有模型而共享目录尚未有，直接无损复用复制到共享目录，免重复下载
    if not (model_dir / "tokenizer.json").exists() and (legacy_model_dir / "tokenizer.json").exists():
        model_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(legacy_model_dir, model_dir, dirs_exist_ok=True)
        print(f"[3/5] 已复用本机旧模型至全局共享目录：{model_dir}")
        return model_dir

    model_dir.mkdir(parents=True, exist_ok=True)
    missing = [(src, dst) for src, dst in MODEL_FILES if not (model_dir / dst).exists()]
    if not missing:
        print(f"[3/5] 全局共享 ONNX 模型已就绪：{model_dir}")
        return model_dir

    mirror_order = (
        ["modelscope", "huggingface"]
        if mirror == "modelscope"
        else ["huggingface", "modelscope"]
    )
    print(f"[3/5] 下载离线 INT8 中文向量模型（约 23 MB，全电脑共享）到：{model_dir}")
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
    return model_dir


def _sqlite_safe_copy(src_db: Path, dst_db: Path) -> None:
    dst_db.parent.mkdir(parents=True, exist_ok=True)
    sconn = sqlite3.connect(str(src_db))
    dconn = sqlite3.connect(str(dst_db))
    try:
        sconn.backup(dconn)
    finally:
        dconn.close()
        sconn.close()


def init_shared_home(target: Path, shared_home: Path, agent_id: str, agent_name: str) -> Path:
    """初始化 ~/.our-live/ 统一根目录，若检测到旧版 target/data 数据则无损迁移（保留旧文件不删）。"""
    agent_dir = shared_home / "agents" / agent_id
    agent_dir.mkdir(parents=True, exist_ok=True)
    legacy_dir = target / "data"

    # 1. 无损迁移旧版 memory.db & core_memory.md（仅当目标不存在时）
    dst_db = agent_dir / "memory.db"
    if not dst_db.exists() and (legacy_dir / "memory.db").exists():
        _sqlite_safe_copy(legacy_dir / "memory.db", dst_db)
        print(f"      已无损迁移旧版海马体数据库 -> {dst_db}")

    dst_core = agent_dir / "core_memory.md"
    if not dst_core.exists():
        if (legacy_dir / "core_memory.md").exists():
            shutil.copy2(legacy_dir / "core_memory.md", dst_core)
            print(f"      已无损迁移旧版核心记忆 -> {dst_core}")
        elif (target / "data" / "core_memory.example.md").exists():
            shutil.copy2(target / "data" / "core_memory.example.md", dst_core)
            print(f"      已从模板创建初始核心记忆 -> {dst_core}")
    else:
        print(f"      保留已有核心记忆文件：{dst_core}")

    # 2. 合并迁移旧版成长镜像册到根目录共享 portraits/
    pdir = shared_home / "portraits"
    pdir.mkdir(parents=True, exist_ok=True)
    if (legacy_dir / "portraits").exists():
        for snap in (legacy_dir / "portraits").glob("*.md"):
            if not (pdir / snap.name).exists():
                shutil.copy2(snap, pdir / snap.name)
    if not (shared_home / "portrait.md").exists() and (legacy_dir / "portrait.md").exists():
        shutil.copy2(legacy_dir / "portrait.md", shared_home / "portrait.md")

    # 3. 写入伙伴元数据 agent.json
    now_iso = datetime.now(timezone.utc).isoformat()
    meta_path = agent_dir / "agent.json"
    existing = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta_path.write_text(
        json.dumps(
            {
                "agent_id": agent_id,
                "display_name": agent_name,
                "created_at": existing.get("created_at") or now_iso,
                "updated_at": now_iso,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return agent_dir


def write_configs(target: Path, py_exe: Path, shared_home: Path, agent_id: str, agent_name: str) -> None:
    print("[4/5] 初始化统一根目录 ~/.our-live 并生成 local_agent.json / mcp_config.json / hooks.json ...")
    init_shared_home(target, shared_home, agent_id, agent_name)

    # 写入 local_agent.json，让不透传 env 的 SessionStart 钩子也能精确识别自身 agent_id 与共享根目录
    (target / "local_agent.json").write_text(
        json.dumps(
            {
                "our_live_home": str(shared_home),
                "agent_id": agent_id,
                "agent_name": agent_name,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    mcp_cfg = {
        "mcpServers": {
            "our-live-memory": {
                "command": str(py_exe),
                "args": ["-X", "utf8", str(target / "server" / "memory_mcp.py")],
                "env": {
                    "PYTHONIOENCODING": "utf-8",
                    "OUR_LIVE_HOME": str(shared_home),
                    "OUR_LIVE_AGENT_ID": agent_id,
                    "OUR_LIVE_AGENT_NAME": agent_name,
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


def run_verify(target: Path, py_exe: Path, model_dir: Path) -> None:
    print("[5/5] 运行端到端自检脚本 tests/verify_our_live.py ...")
    env = os.environ.copy()
    env["OUR_LIVE_MODEL_DIR"] = str(model_dir)
    subprocess.run(
        [str(py_exe), "-X", "utf8", str(target / "tests" / "verify_our_live.py")],
        cwd=str(target),
        env=env,
        check=True,
    )


def main() -> None:
    src_root = Path(__file__).resolve().parent
    default_target = Path.home() / ".gemini" / "config" / "plugins" / "our-live"
    default_home = Path.home() / ".our-live"

    parser = argparse.ArgumentParser(description="安装并配置 Our Live v2.0.0 三轴类人脑记忆插件")
    parser.add_argument("--target", type=Path, default=default_target, help=f"代码部署目录（默认：{default_target}）")
    parser.add_argument("--in-place", action="store_true", help="直接在当前仓库目录就地配置")
    parser.add_argument("--home", type=Path, default=default_home, help=f"多 AI 统一共享根目录（默认：{default_home}）")
    parser.add_argument(
        "--agent-id",
        type=str,
        default="",
        help="当前 AI 专属日记本 ID（如 gemini-antigravity / deepseek-harness / claude-code / codex）",
    )
    parser.add_argument(
        "--agent-name",
        type=str,
        default="",
        help="当前 AI 显示与署名名称（如 'Gemini (Antigravity)' / 'DeepSeek Harness'）",
    )
    parser.add_argument(
        "--mirror",
        choices=["auto", "huggingface", "modelscope"],
        default="auto",
        help="ONNX 中文向量模型下载源（中国大陆用户推荐 --mirror modelscope）",
    )
    parser.add_argument("--skip-verify", action="store_true", help="跳过安装后的端到端自检测试")
    args = parser.parse_args()

    target = src_root if args.in_place else args.target.expanduser().resolve()
    shared_home = args.home.expanduser().resolve()

    default_aid = "gemini-antigravity" if not args.in_place else "default"
    default_aname = "Gemini (Antigravity)" if default_aid == "gemini-antigravity" else default_aid
    agent_id = sanitize_agent_id(args.agent_id or default_aid)
    agent_name = (args.agent_name or "").strip() or (default_aname if agent_id == default_aid else agent_id)

    copy_plugin_files(src_root, target)
    py_exe = setup_venv(target)
    model_dir = download_model(target, shared_home, args.mirror)
    write_configs(target, py_exe, shared_home, agent_id, agent_name)
    if not args.skip_verify:
        run_verify(target, py_exe, model_dir)

    print("\n✅ Our Live v2.0.0 安装完成！")
    print(f"   代码目录：{target}")
    print(f"   全电脑统一共享根目录：{shared_home}")
    print(f"   当前 AI 专属日记本（可读可写）：{shared_home / 'agents' / agent_id}")
    print(f"   共享成长镜像册：{shared_home / 'portrait.md'}（快照目录：{shared_home / 'portraits'}）")
    print("   - 接入电脑里第 2 个 AI（DeepSeek Harness / Claude Code / Codex / Cursor 等）：")
    print("     复用下方同一份 MCP 命令，仅修改 OUR_LIVE_AGENT_ID 与 OUR_LIVE_AGENT_NAME 即可拥有各自独立日记本并互相只读串门：\n")
    print((target / "mcp_config.json").read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    main()
