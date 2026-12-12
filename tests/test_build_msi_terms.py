import unittest

from scripts.build_msi_terms import build_terms_rtf


class BuildMsiTermsTests(unittest.TestCase):
    def test_build_terms_rtf_includes_both_documents_and_converts_markdown(self):
        result = build_terms_rtf(
            "# Privacy Policy\n\nThis is **local**.\n- Files.\n",
            "MIT License\n\nCopyright 2026",
        )

        self.assertIn("Terms of Use and Privacy Policy (Terms_and_Policy.md)", result)
        self.assertIn("This is local.", result)
        self.assertIn(r"\u8226?\tab Files.", result)
        self.assertIn("Software License (LICENSE)", result)
        self.assertIn("MIT License", result)


if __name__ == "__main__":
    unittest.main()
