import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock

from demo import (
    CHECKS, REPORTS, catalog_inputs, check_baselines, check_source,
    install_catalog, locate, project_complete,
)


def stub_pbix():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as file:
        file.writestr("DataModel", "test")
        file.writestr("Report/definition/report.json", "{}")
    return data.getvalue()


class DemoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "Project copy"
        self.downloads = Path(self.tmp.name) / "Downloads"
        self.root.mkdir()
        self.downloads.mkdir()

    def test_power_bi_project_accepts_one_complete_model_format(self):
        report = self.root / "Sample.pbip"
        report.write_text('{"artifacts":[{"report":{"path":"_Report files/Sample.Report"}}]}')
        report_dir = self.root / "_Report files" / "Sample.Report"
        report_dir.mkdir(parents=True)
        (report_dir / "definition.pbir").write_text(
            '{"datasetReference":{"byPath":{"path":"../Sample.SemanticModel"}}}'
        )
        model = report_dir.with_suffix(".SemanticModel")
        model.mkdir()
        (model / "definition.pbism").touch()
        self.assertFalse(project_complete(report))
        legacy = model / "model.bim"
        legacy.touch()
        self.assertFalse(project_complete(report))
        pages = report_dir / "definition" / "pages"
        visual = pages / "overview" / "visuals" / "sales"
        visual.mkdir(parents=True)
        (pages / "pages.json").write_text('{"pageOrder":["overview"]}')
        self.assertFalse(project_complete(report))
        (pages / "overview" / "page.json").write_text('{"name":"overview"}')
        self.assertFalse(project_complete(report))
        (visual / "visual.json").write_text('{"name":"sales"}')
        self.assertTrue(project_complete(report))
        legacy.unlink()
        definition = model / "definition"
        (definition / "tables").mkdir(parents=True)
        (definition / "database.tmdl").touch()
        (definition / "model.tmdl").touch()
        self.assertFalse(project_complete(report))
        (definition / "tables" / "orders.tmdl").touch()
        self.assertTrue(project_complete(report))
        legacy.touch()
        self.assertFalse(project_complete(report))

    def test_project_rejects_invalid_report_pointer(self):
        report = self.root / "Broken.pbip"
        report.write_text('{"artifacts":[{"report":{"path":"does-not-exist"}}]}')
        self.assertFalse(project_complete(report))
        report.write_text('not valid JSON')
        self.assertFalse(project_complete(report))

    def test_wrong_source_is_rejected(self):
        fake = self.downloads / "fake.zip"
        fake.write_bytes(b"not the original")
        with self.assertRaisesRegex(ValueError, "not the audited Olist ZIP"):
            check_source(fake)

    def test_bad_explicit_path_does_not_silently_fall_back(self):
        candidate = self.downloads / "expected.zip"
        candidate.touch()
        with self.assertRaisesRegex(ValueError, "File not found"):
            locate(self.root / "wrong.zip", [candidate], "No ZIP")

    def test_package_is_used_only_when_the_target_is_missing(self):
        package = self.downloads / "Member2_Catalog_Deliverables.zip"
        expected = stub_pbix()
        with zipfile.ZipFile(package, "w") as archive:
            archive.writestr("deep/folder/catalog.pbix", expected)
        target, payload = catalog_inputs(self.root, self.downloads, None)
        self.assertFalse(target.exists())
        install_catalog(target, payload)
        self.assertEqual(target.read_bytes(), expected)
        self.assertEqual(catalog_inputs(self.root, self.downloads, None), (target, None))
        with self.assertRaises(FileExistsError):
            install_catalog(target, payload)

    def test_package_rejects_two_matching_files(self):
        package = self.downloads / "Member2_Catalog_Deliverables.zip"
        with zipfile.ZipFile(package, "w") as archive:
            for name in ("a/catalog.pbix", "b/catalog.pbix"):
                archive.writestr(name, stub_pbix())
        with self.assertRaisesRegex(ValueError, "exactly one"):
            catalog_inputs(self.root, self.downloads, None)
        self.assertFalse((self.root / REPORTS[1]).exists())

    def test_bad_catalog_report_is_not_installed(self):
        package = self.downloads / "Member2_Catalog_Deliverables.zip"
        with zipfile.ZipFile(package, "w") as archive:
            archive.writestr("catalog.pbix", b"broken")
        with self.assertRaisesRegex(ValueError, "cannot be read"):
            catalog_inputs(self.root, self.downloads, None)

    def test_baselines_fail_closed(self):
        connection = Mock()
        connection.execute.return_value.fetchone.return_value = (96477, None, None)
        with self.assertRaisesRegex(ValueError, "Do not refresh"):
            check_baselines(connection)
        connection.execute.assert_called_once_with(CHECKS[0][1])


if __name__ == "__main__":
    unittest.main()
