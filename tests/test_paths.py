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
        self.assertTrue(self.paths.ARTIFACTS.is_dir())

    def test_pt9_default_points_at_existing_decoder(self):
        # 子模組落地前 fallback 到 vendor 位置，落地後自動切到子模組位置：
        # 不變量是「預設路徑必須真的存在」，不是與實作相同推算出的字串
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
        home = pathlib.Path.home()
        self.assertEqual(self.paths.COSYVOICE_DIR,
                         self.paths.ROOT / "third_party" / "CosyVoice")
        self.assertTrue((self.paths.COSYVOICE_DIR
                         / "cosyvoice" / "cli" / "cosyvoice.py").is_file())
        self.assertEqual(self.paths.TMP_DIR,
                         self.paths.ARTIFACTS / ".tmp")


if __name__ == "__main__":
    unittest.main()
