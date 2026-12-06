"""산출물 경로 판정: .hwp 이름·기존 HWP 5.0 문서에는 쓰지 않는다 (python-hwpx 7.0 규칙과 동일)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from core import convert
from core.errors import PackageError
from core.package import refuse_hwp_target

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts" / "hwpx.py"
FIXTURE = ROOT / "tests" / "fixtures" / "labor_template.hwp"
CFB = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 504


def _cli(*args, cwd):
    p = subprocess.run([sys.executable, str(CLI), *map(str, args)], cwd=cwd,
                       capture_output=True, text=True)
    return p.returncode, p.stdout


@pytest.mark.parametrize("name", ["out.hwp", "OUT.HWP"])
def test_hwp_name_refused(tmp_path, name):
    with pytest.raises(PackageError, match=r"\.hwpx"):
        refuse_hwp_target(tmp_path / name)


def test_existing_hwp5_refused_whatever_its_name(tmp_path):
    f = tmp_path / "원본인데_이름만.hwpx"
    f.write_bytes(CFB)
    with pytest.raises(PackageError, match="HWP 5.0"):
        refuse_hwp_target(f)
    assert f.read_bytes() == CFB


def test_new_or_hwpx_target_allowed(tmp_path):
    refuse_hwp_target(tmp_path / "new.hwpx")
    (tmp_path / "zip.hwpx").write_bytes(b"PK\x03\x04")
    refuse_hwp_target(tmp_path / "zip.hwpx")


def test_cli_refuses_hwp_output_and_leaves_existing(tmp_path):
    md = tmp_path / "a.md"
    md.write_text("# 제목\n\n본문\n", encoding="utf-8")
    code, out = _cli("new", md, "-o", tmp_path / "a.hwpx", cwd=tmp_path)
    assert code == 0
    victim = tmp_path / "원본.hwp"
    victim.write_bytes(CFB)
    mp = tmp_path / "m.json"
    mp.write_text(json.dumps({"본문": "바뀜"}, ensure_ascii=False), encoding="utf-8")
    code, out = _cli("replace", "--map", mp, tmp_path / "a.hwpx", victim, cwd=tmp_path)
    assert code == 2 and json.loads(out)["ok"] is False
    assert victim.read_bytes() == CFB
    code, out = _cli("new", md, "-o", tmp_path / "b.hwp", cwd=tmp_path)
    assert code == 2 and not (tmp_path / "b.hwp").exists()


def test_cli_bad_json_map_is_reported_not_traceback(tmp_path):
    md = tmp_path / "a.md"
    md.write_text("# 제목\n", encoding="utf-8")
    _cli("new", md, "-o", tmp_path / "a.hwpx", cwd=tmp_path)
    mp = tmp_path / "m.json"
    mp.write_text('{"a": "b\nc"}', encoding="utf-8")
    code, out = _cli("replace", "--map", mp, tmp_path / "a.hwpx", tmp_path / "b.hwpx", cwd=tmp_path)
    assert code == 2 and "JSON" in json.loads(out)["error"]


def test_from_hwp_refuses_hwp_output(tmp_path):
    with pytest.raises(PackageError, match=r"\.hwpx"):
        convert.hwp_to_hwpx(FIXTURE, tmp_path / "out.hwp")


def test_from_hwp_reports_damage_signs(tmp_path):
    res = convert.hwp_to_hwpx(FIXTURE, tmp_path / "out.hwpx", engine="python")
    assert res["report"]["damaged"] == {}
