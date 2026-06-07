"""
OCR 识别引擎
支持 PaddleOCR（首选）和 RapidOCR（备选）
"""
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class OCRBlock:
    text: str = ""
    confidence: float = 0.0
    box: list = field(default_factory=list)


@dataclass
class OCRResult:
    raw_text: str = ""
    blocks: list = field(default_factory=list)
    confidence: float = 0.0


class OCREngine:
    def __init__(self, lang: str = "ch", use_gpu: bool = False):
        self.lang = lang
        self.use_gpu = use_gpu
        self._engine = None
        self._backend = None  # "paddle" or "rapid"

    def _lazy_init(self):
        """延迟初始化 OCR 引擎"""
        if self._engine is not None:
            return

        # 尝试 PaddleOCR
        try:
            from paddleocr import PaddleOCR
            # 新版 PaddleOCR 参数可能变化，逐个尝试
            try:
                self._engine = PaddleOCR(use_angle_cls=True, lang=self.lang, use_gpu=self.use_gpu, show_log=False)
            except TypeError:
                try:
                    self._engine = PaddleOCR(use_angle_cls=True, lang=self.lang, use_gpu=self.use_gpu)
                except TypeError:
                    self._engine = PaddleOCR(use_angle_cls=True, lang=self.lang)
            self._backend = "paddle"
            logger.info("OCR 引擎初始化成功: PaddleOCR")
            return
        except Exception as e:
            logger.warning(f"PaddleOCR 不可用: {e}")

        # 备选 RapidOCR
        try:
            from rapidocr_onnxruntime import RapidOCR
            self._engine = RapidOCR()
            self._backend = "rapid"
            logger.info("OCR 引擎初始化成功: RapidOCR")
            return
        except Exception as e:
            logger.warning(f"RapidOCR 不可用: {e}")

        raise RuntimeError(
            "没有可用的 OCR 引擎。请安装 PaddleOCR 或 RapidOCR：\n"
            "  pip install paddlepaddle paddleocr\n"
            "或\n"
            "  pip install rapidocr-onnxruntime"
        )

    def recognize(self, image_path: str) -> OCRResult:
        """识别图片中的文字"""
        self._lazy_init()

        if self._backend == "paddle":
            return self._recognize_paddle(image_path)
        elif self._backend == "rapid":
            return self._recognize_rapid(image_path)
        else:
            raise RuntimeError("OCR 引擎未初始化")

    def _recognize_paddle(self, image_path: str) -> OCRResult:
        """PaddleOCR 识别"""
        result = self._engine.ocr(image_path, cls=True)
        if not result or not result[0]:
            return OCRResult(raw_text="", blocks=[], confidence=0.0)

        blocks = []
        texts = []
        total_conf = 0.0

        for line in result[0]:
            box = line[0]
            text = line[1][0]
            conf = line[1][1]
            blocks.append(OCRBlock(text=text, confidence=conf, box=box))
            texts.append(text)
            total_conf += conf

        avg_conf = total_conf / len(blocks) if blocks else 0.0
        return OCRResult(
            raw_text="\n".join(texts),
            blocks=blocks,
            confidence=round(avg_conf, 4),
        )

    def _recognize_rapid(self, image_path: str) -> OCRResult:
        """RapidOCR 识别"""
        result, _ = self._engine(image_path)
        if not result:
            return OCRResult(raw_text="", blocks=[], confidence=0.0)

        blocks = []
        texts = []
        total_conf = 0.0

        for item in result:
            box = item[0]
            text = item[1]
            conf = item[2]
            blocks.append(OCRBlock(text=text, confidence=conf, box=box))
            texts.append(text)
            total_conf += conf

        avg_conf = total_conf / len(blocks) if blocks else 0.0
        return OCRResult(
            raw_text="\n".join(texts),
            blocks=blocks,
            confidence=round(avg_conf, 4),
        )

    @property
    def backend_name(self) -> str:
        """当前使用的 OCR 后端名称"""
        self._lazy_init()
        return self._backend
