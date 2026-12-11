"""Build a local review page and a ZIP from staged App Store assets."""
import argparse
from collections import Counter
from html import escape
from pathlib import Path
import re
import tempfile
from urllib.parse import quote
from zipfile import ZipFile

FIELDS = {
    "name": "名称", "subtitle": "副标题", "promotional_text": "宣传文本",
    "description": "描述", "keywords": "关键词", "release_notes": "更新说明",
}

PAGE_HEAD = """<!doctype html>
<html lang="zh-Hans"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>App Store 素材预览</title>
<style>
*{box-sizing:border-box}body{max-width:1150px;margin:auto;padding:clamp(16px,4vw,48px);
color:#23332c;background:#faf9f6;font:1rem/1.55 Inter,system-ui,sans-serif}
header,.field{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}
header{justify-content:space-between;border-bottom:1px solid #ccd3cc;padding-bottom:1rem}
h1{font-size:clamp(1.6rem,4vw,2.8rem)}h2{margin:2rem 0 .6rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(165px,45%),1fr));gap:12px}
img{width:100%;display:block}video{max-width:100%;max-height:60vh;display:block}
a{color:#205b48}textarea{width:100%;font:inherit;padding:.65rem;border:1px solid #a9b5af;
border-radius:6px;background:white}.field{margin-top:1rem}button,select{font:inherit}
</style><body><header><h1>App Store 素材预览</h1>"""
PAGE_END = """<p id="status" role="status"></p><script>
const statusLine = document.querySelector('#status');
document.querySelector('select').onchange = event => {
  document.querySelectorAll('video').forEach(video => video.pause());
  document.querySelectorAll('section').forEach(panel => {
    panel.hidden = panel.dataset.locale !== event.target.value;
  });
  statusLine.textContent = '';
};
document.querySelectorAll('button[data-copy]').forEach(button => {
  button.onclick = async () => {
    const field = document.getElementById(button.dataset.copy);
    try {
      await navigator.clipboard.writeText(field.value);
      statusLine.textContent = '已复制' + field.getAttribute('aria-label');
    } catch {
      field.focus(); field.select();
      statusLine.textContent = '已选中文案，请使用系统复制。';
    }
  };
});
</script></body></html>"""


def media_files(directory, extensions):
    return sorted(p for p in directory.rglob("*") if p.is_file()
                  and p.suffix.lower() in extensions and not p.name.startswith("."))


def panel(root, locale, hidden, files):
    def asset_url(path):
        files.add(path)
        url = quote(path.relative_to(root).as_posix())
        return f"{url}?v={path.stat().st_mtime_ns}"

    parts = [f'<section data-locale="{locale}" {hidden}>']
    screens = media_files(root / "screenshots" / locale, {".png", ".jpg", ".jpeg"})
    videos = media_files(root / "app-previews" / locale, {".mp4", ".mov", ".m4v"})
    if screens:
        parts.append('<h2>截图</h2><div class="grid">')
        for path in screens:
            url = asset_url(path)
            parts.append(f'<a href="{url}" target="_blank" rel="noopener">'
                         f'<img src="{url}" alt="{escape(path.stem)}"></a>')
        parts.append("</div>")
    if videos:
        parts.append("<h2>预览视频</h2>")
        by_folder = Counter(path.parent for path in videos)
        for path in videos:
            poster = path.with_suffix(".jpg")
            if not poster.exists() and by_folder[path.parent] == 1:
                poster = path.parent / "poster.jpg"
            poster_attr = f' poster="{asset_url(poster)}"' if poster.is_file() else ""
            url = asset_url(path)
            parts.append(f'<video controls playsinline preload="metadata"{poster_attr} src="{url}"></video>'
                         f'<a href="{url}" download>下载 {escape(path.name)}</a>')
    fields = []
    for key, label in FIELDS.items():
        path = root / "metadata" / locale / f"{key}.txt"
        if path.is_file():
            files.add(path)
            content = escape(path.read_text(encoding="utf-8").rstrip("\r\n"))
            field_id = f"{locale}-{key}"
            fields.append(f'<div class="field"><label for="{field_id}">{label}</label>'
                          f'<button data-copy="{field_id}">复制</button></div>'
                          f'<textarea readonly id="{field_id}" aria-label="{label}" lang="{locale}" '
                          f'rows="{5 if key == "description" else 2}">{content}</textarea>')
    if fields:
        parts.extend(["<h2>商店文案</h2>", *fields])
    if not (screens or videos or fields):
        raise ValueError(f"{locale} 缺少可预览的素材")
    return "".join([*parts, "</section>"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("locales", nargs="+")
    args = parser.parse_args()
    if len(set(args.locales)) != len(args.locales) or any(
        not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", loc) for loc in args.locales
    ):
        parser.error("请提供互不重复的商店语言代码")
    files = set()
    options = "".join(f'<option>{loc}</option>' for loc in args.locales)
    try:
        sections = [panel(args.root, loc, "hidden" if i else "", files)
                    for i, loc in enumerate(args.locales)]
    except ValueError as error:
        parser.error(str(error))
    with tempfile.TemporaryDirectory(dir=args.root) as temp:
        archive = Path(temp) / "app-store-assets.zip"
        with ZipFile(archive, "w") as bundle:
            for path in sorted(files):
                bundle.write(path, path.relative_to(args.root))
        page = Path(temp) / "review.html"
        page.write_text(PAGE_HEAD + f'<label>语言 <select>{options}</select></label>'
                        f'<a href="{archive.name}?v={archive.stat().st_mtime_ns}" download>'
                        '下载素材包</a></header>' + "".join(sections) + PAGE_END, encoding="utf-8")
        archive.replace(args.root / archive.name)
        page.replace(args.root / page.name)


if __name__ == "__main__":
    main()
