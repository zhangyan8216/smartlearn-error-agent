"""
图像预处理工具
优化 OCR 识别前的图片质量
"""
from pathlib import Path


def preprocess_image(image_path: str, max_size: int = 4000) -> str:
    """
    预处理图片：旋转校正、灰度化、调整大小
    返回处理后的图片路径（可能与原路径相同）
    """
    try:
        from PIL import Image, ImageOps, ImageEnhance

        img = Image.open(image_path)

        # 1) EXIF 旋转校正
        img = ImageOps.exif_transpose(img) or img

        # 2) 如果尺寸过大，按比例缩小
        w, h = img.size
        if max(w, h) > max_size:
            ratio = max_size / max(w, h)
            new_w, new_h = int(w * ratio), int(h * ratio)
            img = img.resize((new_w, new_h), Image.LANCZOS)

        # 3) 转灰度 + 增强对比度（提升 OCR 效果）
        gray = img.convert("L")
        enhancer = ImageEnhance.Contrast(gray)
        enhanced = enhancer.enhance(1.5)

        # 4) 保存处理后的图片
        output_path = str(Path(image_path).with_stem(Path(image_path).stem + "_processed"))
        enhanced.save(output_path, quality=95)
        return output_path

    except Exception:
        # 预处理失败时返回原图
        return image_path


def get_image_info(image_path: str) -> dict:
    """获取图片基本信息"""
    try:
        from PIL import Image
        img = Image.open(image_path)
        return {
            "width": img.size[0],
            "height": img.size[1],
            "format": img.format,
            "mode": img.mode,
            "size_mb": round(Path(image_path).stat().st_size / 1024 / 1024, 2),
        }
    except Exception as e:
        return {"error": str(e)}
