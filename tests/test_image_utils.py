"""图像工具测试"""
import gc
import tempfile
import os
import pytest
from utils.image_utils import get_image_info, preprocess_image


def _safe_unlink(path):
    """Windows 上 PIL/SQLite 可能持有文件句柄，gc 后重试"""
    gc.collect()
    try:
        os.unlink(path)
    except PermissionError:
        pass


@pytest.fixture
def sample_image():
    """创建临时测试图片"""
    from PIL import Image
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        path = f.name
    img = Image.new("RGB", (100, 50), color="red")
    img.save(path)
    img.close()
    yield path
    for p in [path, path.replace(".png", "_processed.png")]:
        if os.path.exists(p):
            _safe_unlink(p)


def test_get_image_info(sample_image):
    info = get_image_info(sample_image)
    assert info["width"] == 100
    assert info["height"] == 50
    assert info["format"] == "PNG"
    assert info["mode"] == "RGB"
    assert "size_mb" in info


def test_get_image_info_invalid():
    info = get_image_info("/nonexistent/path.png")
    assert "error" in info


def test_preprocess_image(sample_image):
    result = preprocess_image(sample_image)
    assert os.path.exists(result)
    from PIL import Image
    img = Image.open(result)
    assert img.mode == "L"
    img.close()


def test_preprocess_image_resize():
    """大图应被缩小"""
    from PIL import Image
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        path = f.name
    img = Image.new("RGB", (5000, 3000), color="blue")
    img.save(path)
    img.close()
    try:
        result = preprocess_image(path, max_size=1000)
        out = Image.open(result)
        assert max(out.size) <= 1000
        out.close()
    finally:
        for p in [path, path.replace(".png", "_processed.png")]:
            if os.path.exists(p):
                _safe_unlink(p)


def test_preprocess_image_invalid():
    """无效路径应返回原路径"""
    result = preprocess_image("/nonexistent.png")
    assert result == "/nonexistent.png"
