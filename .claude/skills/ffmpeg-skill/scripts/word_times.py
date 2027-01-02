"""複数テイク編集に渡す単語の時刻を作る。

ffmpeg-skill 5.6.0 の prepare は、認識結果に長さゼロの単語があると
invalid or unordered word で止まる。日本語の えー で起きやすい。
長さゼロの単語を次の単語にくっつけて、動画ごとに 名前.words.json を書く。

使い方: python3 word_times.py take1.mp4 take2.mp4
"""

import json
import shutil
import subprocess
import sys

PROGRAM = ["ffmpeg-skill"] if shutil.which("ffmpeg-skill") else ["npx", "-y", "ffmpeg-skill@5.6.0"]


def join(left, right):
    """英数字どうしが隣り合うときだけ空白を入れる。日本語はそのままつなぐ。"""
    latin = left[-1:].isascii() and left[-1:].strip() and right[:1].isascii() and right[:1].isalnum()
    return f"{left} {right}" if latin else left + right


def repair(words):
    out, carry = [], ""
    for word in words:
        if word["end"] <= word["start"]:
            carry = join(carry, word["text"])
            continue
        out.append({**word, "text": join(carry, word["text"])})
        carry = ""
    if carry and out:
        out[-1]["text"] = join(out[-1]["text"], carry)
    return out


def listen(video):
    ask = json.dumps({"action": "listen", "input": video})
    run = subprocess.run([*PROGRAM, "video-editing/takes", ask, "--json"], stdout=subprocess.PIPE, text=True)
    try:
        answer = json.loads(run.stdout)
    except ValueError:
        sys.exit(f"{video}: ffmpeg-skill の返事を読めませんでした（終了コード {run.returncode}）")
    if answer.get("status") != "completed":
        sys.exit(f"{video}: {answer.get('error') or '聞き取れませんでした'}")
    return answer["result"]["words"]


def main(videos):
    for video in videos:
        heard = listen(video)
        words = repair(heard)
        if heard and not words:
            sys.exit(f"{video}: 聞き取れた単語がすべて長さゼロで、時刻を作れませんでした")
        if not words:
            print(f"{video}: 声が見つかりませんでした。単語なしで書き出します", file=sys.stderr)
        path = f"{video}.words.json"
        with open(path, "w", encoding="utf-8") as file:
            json.dump({"words": words}, file, ensure_ascii=False)
        print(path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
