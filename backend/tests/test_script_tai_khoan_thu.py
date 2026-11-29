"""Script CloudShell tạo / làm mới tài khoản thử nghiệm."""

import importlib.util
from pathlib import Path

from app.service import Service
from app.store import MemoryStore

_spec = importlib.util.spec_from_file_location(
    "tai_khoan_thu_script", Path(__file__).resolve().parents[1] / "scripts" / "tai_khoan_thu.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
main = _mod.main


def test_thieu_table_name(monkeypatch, capsys):
    monkeypatch.delenv("TABLE_NAME", raising=False)
    assert main(["--ten", "giamkhao1", "--kich-ban", "trong"]) == 2
    assert "TABLE_NAME" in capsys.readouterr().err


def test_tao_roi_lam_moi(capsys):
    store = MemoryStore()
    assert main(["--ten", "giamkhao1", "--kich-ban", "co_du_lieu"], store=store) == 0
    out = capsys.readouterr().out
    assert "giamkhao1" in out and "không lưu vào repo" in out
    assert main(["--ten", "giamkhao1", "--kich-ban", "trong"], store=store) == 0
    assert "mật khẩu giữ nguyên" in capsys.readouterr().out


def test_tai_khoan_that_bi_tu_choi(capsys):
    store = MemoryStore()
    Service(store).tao_tai_khoan("chutro_that", "matkhau123", "Nhà thật")
    assert main(["--ten", "chutro_that", "--kich-ban", "trong"], store=store) == 1
    assert "không phải tài khoản thử nghiệm" in capsys.readouterr().err
