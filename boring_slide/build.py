"""退屈なスライド型プレゼンを、claude.ai で開ける1枚の HTML に組み立てる

src/shell.html の /*__CSS__*/ に style.css を、<!--__JS__--> に JS をファイルごとの <script> で差し込む。
JS の順番: engine（下の ENGINE の順）→ scenes（名前順）→ story.js → engine/boot.js
使い方: python3 boring_slide/build.py [出力先]（既定は boring-slide.html）
"""
from pathlib import Path
import sys

SRC = Path(__file__).resolve().parent / "src"
ENGINE = ["core.js", "gl.js", "kit.js", "slidekit.js", "overlay.js", "audio.js", "director.js"]


def js_files() -> list[Path]:
    files = [SRC / "engine" / f for f in ENGINE]
    files += sorted((SRC / "scenes").glob("*.js"))
    files += [SRC / "story.js", SRC / "engine" / "boot.js"]
    return files


def build() -> str:
    shell = (SRC / "shell.html").read_text(encoding="utf-8")
    for marker in ("/*__CSS__*/", "<!--__JS__-->"):
        assert shell.count(marker) == 1, marker
    css = (SRC / "style.css").read_text(encoding="utf-8")
    blocks = []
    for f in js_files():
        code = f.read_text(encoding="utf-8")
        # HTML の中に置くので、スクリプトの終わりと読まれる並びが混ざっていないか確かめる
        assert "</script" not in code.lower(), f"{f} に </script が含まれています"
        blocks.append(f"<script>\n{code}\n</script>")
    return shell.replace("/*__CSS__*/", css).replace("<!--__JS__-->", "\n".join(blocks))


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("boring-slide.html")
    out.write_text(build(), encoding="utf-8")
    print(out, len(out.read_bytes()), "bytes")
