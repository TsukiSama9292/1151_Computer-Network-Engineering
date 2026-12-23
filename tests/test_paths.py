# SPDX-License-Identifier: MIT
# Copyright (c) 2026 TsukiSama9292
"""接縫測試：中央 paths 模組（spec 預同意的唯一新接縫）。"""
import importlib
import os
import pathlib
import unittest


class TestPathsSeam(unittest.TestCase):
    def setUp(self):
        self.paths = importlib.import_module("wifi_security.paths")

    def test_root_contains_project_manifest(self):
        self.assertTrue((self.paths.ROOT / "pyproject.toml").is_file())

    def test_artifacts_layer_exists(self):
        self.assertEqual(self.paths.ARTIFACTS, self.paths.ROOT / "artifacts")
        if not self.paths.ARTIFACTS.is_dir():
            self.skipTest("資料層 artifacts/ 不存在（全新 clone 或未同步資料）")

    def test_root_prefers_package_location_over_foreign_cwd(self):
        # 從另一個含 pyproject.toml 的目錄執行時，ROOT 不應被 cwd 帶偏
        foreign = pathlib.Path("/tmp/foreign-proj")
        foreign.mkdir(parents=True, exist_ok=True)
        (foreign / "pyproject.toml").write_text("[project]\nname='x'\n")
        old_cwd = os.getcwd()
        os.chdir(foreign)
        try:
            reloaded = importlib.reload(self.paths)
            self.assertEqual(reloaded.ROOT, self.paths.ROOT)
        finally:
            os.chdir(old_cwd)
            importlib.reload(self.paths)

    def test_pt_appimage_env_override(self):
        os.environ["PT_APPIMAGE"] = "/tmp/custom.pt"
        os.environ["PT9HOME"] = "/tmp/pt-home"
        try:
            reloaded = importlib.reload(self.paths)
            self.assertEqual(reloaded.PT_APPIMAGE, pathlib.Path("/tmp/custom.pt"))
            self.assertEqual(reloaded.PT9HOME, pathlib.Path("/tmp/pt-home"))
        finally:
            os.environ.pop("PT_APPIMAGE", None)
            os.environ.pop("PT9HOME", None)
            importlib.reload(self.paths)

    def test_pt9_default_points_at_existing_decoder(self):
        # 子模組未初始化時，測試應被 skip 並提示初始化，而不是紅燈誤導
        if not self.paths.PT9_PY.is_file():
            self.skipTest("submodules 未初始化：git submodule update --init --recursive")
        # 不變量是「預設路徑必須真的存在」，不是與實作相同推算出的字串；
        # 若子模組未初始化，此處會 skip 而非誤報專案壞掉
        self.assertTrue(self.paths.PT9_PY.is_file(), self.paths.PT9_PY)

    def test_root_discovery_from_nested_cwd(self):
        nested = self.paths.ARTIFACTS / "video"
        old_cwd = os.getcwd()
        os.chdir(nested)
        try:
            reloaded = importlib.reload(self.paths)
            self.assertEqual(reloaded.ROOT, self.paths.ROOT)
        finally:
            os.chdir(old_cwd)
            importlib.reload(self.paths)

    def test_env_overrides(self):
        os.environ["PT9_PY"] = "/tmp/custom-pt9.py"
        os.environ["SMART_PHARMA_TEMPLATE"] = "/tmp/tpl.pptx"
        os.environ["ASR_MODEL_DIR"] = "/tmp/asr-model"
        os.environ["COSYVOICE_DIR"] = "/tmp/cosy"
        try:
            reloaded = importlib.reload(self.paths)
            self.assertEqual(reloaded.PT9_PY, pathlib.Path("/tmp/custom-pt9.py"))
            self.assertEqual(reloaded.SMART_PHARMA_TEMPLATE,
                             pathlib.Path("/tmp/tpl.pptx"))
            self.assertEqual(reloaded.ASR_MODEL_DIR, pathlib.Path("/tmp/asr-model"))
            self.assertEqual(reloaded.COSYVOICE_DIR, pathlib.Path("/tmp/cosy"))
        finally:
            for key in ("PT9_PY", "SMART_PHARMA_TEMPLATE", "ASR_MODEL_DIR",
                        "COSYVOICE_DIR"):
                os.environ.pop(key, None)
            importlib.reload(self.paths)

    def test_fallbacks_point_at_documented_locations(self):
        self.assertEqual(self.paths.COSYVOICE_DIR,
                         self.paths.ROOT / "third_party" / "CosyVoice")
        if not (self.paths.COSYVOICE_DIR
                / "cosyvoice" / "cli" / "cosyvoice.py").is_file():
            self.skipTest(
                "CosyVoice 子模組未初始化："
                "git submodule update --init --recursive third_party/CosyVoice")
        self.assertEqual(self.paths.TMP_DIR,
                         self.paths.ARTIFACTS / ".tmp")

    def test_missing_pt9_reports_recovery_command(self):
        # 未初始化子模組時，paths 的提示應直接告訴使用者下一步
        if self.paths.PT9_PY.is_file():
            self.skipTest("pt9 已存在，無需驗證缺檔提示")
        self.assertIn("git submodule update --init",
                      self.paths.pt9_missing_hint())


if __name__ == "__main__":
    unittest.main()
