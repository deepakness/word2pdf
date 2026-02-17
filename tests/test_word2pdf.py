import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import word2pdf


class Word2PdfTests(unittest.TestCase):
    def test_discover_word_files_non_recursive(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a.docx").write_text("x")
            (base / "b.doc").write_text("x")
            (base / "c.txt").write_text("x")
            nested = base / "nested"
            nested.mkdir()
            (nested / "d.docx").write_text("x")

            files = word2pdf.discover_word_files(base, recursive=False)
            self.assertEqual([f.name for f in files], ["a.docx", "b.doc"])

    def test_output_path_preserves_relative_structure(self):
        input_dir = Path("word")
        output_dir = Path("pdfs")
        input_file = input_dir / "nested" / "doc 1.docx"

        output = word2pdf.output_path_for(input_file, input_dir, output_dir)
        self.assertEqual(output, output_dir / "nested" / "doc 1.pdf")

    def test_convert_files_converts_with_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            input_dir = base / "word"
            output_dir = base / "pdfs"
            input_dir.mkdir()
            output_dir.mkdir()

            src = input_dir / "a.docx"
            src.write_text("x")
            existing_pdf = output_dir / "a.pdf"
            existing_pdf.write_text("existing")

            with patch("word2pdf.get_converter", return_value=lambda *_: None) as mocked_get_converter:
                converted, skipped = word2pdf.convert_files(
                    [src], input_dir, output_dir, overwrite=True, dry_run=False
                )

            mocked_get_converter.assert_called_once()
            self.assertEqual((converted, skipped), (1, 0))

    def test_convert_files_skip_only_does_not_require_docx2pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            input_dir = base / "word"
            output_dir = base / "pdfs"
            input_dir.mkdir()
            output_dir.mkdir()

            src = input_dir / "a.docx"
            src.write_text("x")
            (output_dir / "a.pdf").write_text("existing")

            with patch("word2pdf.get_converter") as mocked_get_converter:
                converted, skipped = word2pdf.convert_files(
                    [src], input_dir, output_dir, overwrite=False, dry_run=False
                )

            mocked_get_converter.assert_not_called()
            self.assertEqual((converted, skipped), (0, 1))

    def test_convert_files_dry_run_does_not_require_docx2pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            input_dir = base / "word"
            output_dir = base / "pdfs"
            input_dir.mkdir()

            src = input_dir / "a.docx"
            src.write_text("x")

            with patch("word2pdf.get_converter") as mocked_get_converter:
                converted, skipped = word2pdf.convert_files(
                    [src], input_dir, output_dir, dry_run=True
                )

            mocked_get_converter.assert_not_called()
            self.assertEqual((converted, skipped), (1, 0))
            self.assertFalse(output_dir.exists())

    def test_main_returns_error_when_dependency_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            input_dir = base / "word"
            input_dir.mkdir()
            (input_dir / "needs-convert.docx").write_text("x")

            with patch("word2pdf.get_converter", side_effect=RuntimeError("missing")):
                with patch("builtins.print") as mocked_print:
                    exit_code = word2pdf.main(
                        ["--input", str(input_dir), "--output", str(base / "pdfs")]
                    )

        self.assertEqual(exit_code, 1)
        self.assertTrue(any(call.args and str(call.args[0]) == "missing" for call in mocked_print.call_args_list))

    def test_main_returns_error_for_missing_input_directory(self):
        with patch("builtins.print") as mocked_print:
            exit_code = word2pdf.main(["--input", "does-not-exist"])

        self.assertEqual(exit_code, 1)
        mocked_print.assert_called_once()

    def test_main_returns_success_when_no_word_files_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty_input = Path(tmp) / "empty"
            empty_input.mkdir()

            with patch("builtins.print") as mocked_print:
                exit_code = word2pdf.main(["--input", str(empty_input)])

        self.assertEqual(exit_code, 0)
        mocked_print.assert_called_once()


if __name__ == "__main__":
    unittest.main()
