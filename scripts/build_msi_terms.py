import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rtf_escape(text: str) -> str:
    parts = []
    for char in text:
        codepoint = ord(char)
        if char in "\\{}":
            parts.append("\\" + char)
        elif char == "\t":
            parts.append(r"\tab ")
        elif 32 <= codepoint < 127:
            parts.append(char)
        else:
            encoded = char.encode("utf-16-le")
            for offset in range(0, len(encoded), 2):
                unit = int.from_bytes(encoded[offset : offset + 2], "little")
                if unit >= 0x8000:
                    unit -= 0x10000
                parts.append(f"\\u{unit}?")
    return "".join(parts)


def _format_document(title: str, content: str) -> list[str]:
    paragraphs = [rf"\pard\sb240\sa120\b\fs28 {_rtf_escape(title)}\b0\fs20\par"]
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            paragraphs.append(r"\pard\sa100\par")
            continue

        heading = line.startswith("#")
        if heading:
            line = line.lstrip("#").strip()
        line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        line = re.sub(r"`([^`]+)`", r"\1", line)
        bullet = line.startswith("- ")
        if bullet:
            line = line[2:]
            paragraphs.append(
                rf"\pard\li360\fi-360\sa80 \u8226?\tab {_rtf_escape(line)}\par"
            )
        elif heading:
            paragraphs.append(
                rf"\pard\sb160\sa80\b\fs24 {_rtf_escape(line)}\b0\fs20\par"
            )
        else:
            paragraphs.append(rf"\pard\sa80 {_rtf_escape(line)}\par")
    return paragraphs


def build_terms_rtf(terms_and_policy: str, license_text: str) -> str:
    paragraphs = [
        r"{\rtf1\ansi\ansicpg1252\deff0\uc1",
        r"{\fonttbl{\f0\fnil Segoe UI;}}",
        r"\viewkind4\pard\f0\fs20",
        *_format_document(
            "Terms of Use and Privacy Policy (Terms_and_Policy.md)", terms_and_policy
        ),
        r"\page",
        *_format_document("Software License (LICENSE)", license_text),
        "}",
    ]
    return "\n".join(paragraphs)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the MSI terms and license page.")
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        default=Path("installer") / "ImageMergeTerms.rtf",
    )
    args = parser.parse_args()

    terms_and_policy = (ROOT / "Terms_and_Policy.md").read_text(encoding="utf-8")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_terms_rtf(terms_and_policy, license_text), encoding="ascii")


if __name__ == "__main__":
    main()
