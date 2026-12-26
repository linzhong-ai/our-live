"""本地 INT8 量化 ONNX 中文语义向量引擎（纯离线、常驻进程内仅加载一次，纯 CPU 毫秒级推理）。"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from config import BGE_QUERY_PREFIX, EMBEDDING_MODEL, LOCAL_MODEL_DIR

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


class LocalEmbedder:
    """直接基于 onnxruntime + tokenizers 运行本地 BGE 中文模型，零外部网络请求。"""

    def __init__(
        self,
        model_dir: Path = LOCAL_MODEL_DIR,
        model_name: str = EMBEDDING_MODEL,
    ) -> None:
        self.model_dir = Path(model_dir)
        self.model_name = model_name
        self._tokenizer: Tokenizer | None = None
        self._session: ort.InferenceSession | None = None
        self._input_names: set[str] = set()

    def _ensure_loaded(self) -> tuple[Tokenizer, ort.InferenceSession]:
        if self._tokenizer is None or self._session is None:
            tok_path = self.model_dir / "tokenizer.json"
            onnx_path = self.model_dir / "model_quantized.onnx"
            if not onnx_path.exists():
                onnx_path = self.model_dir / "model_optimized.onnx"
            if not tok_path.exists() or not onnx_path.exists():
                raise FileNotFoundError(
                    f"本地 ONNX 模型文件缺失，请先运行 install.py 下载模型或检查目录：{self.model_dir}"
                )

            tokenizer = Tokenizer.from_file(str(tok_path))
            tokenizer.enable_truncation(max_length=512)

            sess_opts = ort.SessionOptions()
            sess_opts.log_severity_level = 3  # 仅输出严重错误，保持 MCP stderr 干净
            sess_opts.intra_op_num_threads = max(1, min(4, os.cpu_count() or 2))

            session = ort.InferenceSession(
                str(onnx_path),
                sess_options=sess_opts,
                providers=["CPUExecutionProvider"],
            )
            self._tokenizer = tokenizer
            self._session = session
            self._input_names = {inp.name for inp in session.get_inputs()}

        return self._tokenizer, self._session

    @staticmethod
    def _normalize(vec: np.ndarray) -> np.ndarray:
        arr = np.asarray(vec, dtype=np.float32)
        norm = float(np.linalg.norm(arr))
        if norm > 0.0:
            arr = arr / norm
        return arr

    def _encode_single(self, text: str) -> np.ndarray:
        tokenizer, session = self._ensure_loaded()
        enc = tokenizer.encode(text.strip())
        input_ids = np.array([enc.ids], dtype=np.int64)
        attention_mask = np.array([enc.attention_mask], dtype=np.int64)

        feeds = {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
        }
        if "token_type_ids" in self._input_names:
            feeds["token_type_ids"] = np.array([enc.type_ids], dtype=np.int64)

        outputs = session.run(None, feeds)
        # BGE-v1.5 使用 [CLS] token 池化（index 0）+ L2 归一化
        hidden = outputs[0]
        cls_vec = hidden[0, 0, :] if hidden.ndim == 3 else hidden[0]
        return self._normalize(cls_vec)

    def embed_document(self, text: str) -> bytes:
        """将记忆文本编码为单位长度 float32 向量，返回二进制字节存入 SQLite（512维仅占2KB）。"""
        return self._encode_single(text).tobytes()

    def embed_query(self, query: str) -> np.ndarray:
        """将检索查询编码为单位长度 float32 向量（BGE 中文模型自动加检索前缀）。"""
        q = query.strip()
        if "bge-" in self.model_name.lower() and "zh" in self.model_name.lower():
            q = BGE_QUERY_PREFIX + q
        return self._encode_single(q)

    @staticmethod
    def bytes_to_vec(blob: bytes | None) -> np.ndarray | None:
        if not blob:
            return None
        return np.frombuffer(blob, dtype=np.float32)

    @staticmethod
    def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        if vec_a is None or vec_b is None or vec_a.shape != vec_b.shape:
            return 0.0
        return float(np.dot(vec_a, vec_b))
