#!/bin/sh
# 把拾卷网页同步进 App（拾卷网页有更新时运行一次，再在 Xcode 里重新安装到手机）
# 默认从上一层文件夹（拾卷仓库根目录）同步；也可以指定：sh 同步网页.sh /path/to/拾卷网页
DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="${1:-$DIR/..}"
[ -f "$SRC/index.html" ] || { echo "找不到 $SRC/index.html"; exit 1; }
mkdir -p "$DIR/Web"
rsync -a --delete --delete-excluded --exclude ".git" --exclude "ios" --exclude "tools" --exclude "_test" --exclude "vendor/tesseract" \
  --exclude "sw.js" --exclude "manifest.webmanifest" --exclude "README.md" --exclude "读我.txt" --exclude ".nojekyll" \
  "$SRC/" "$DIR/Web/"
echo "已同步到 $DIR/Web（$(du -sh "$DIR/Web" | cut -f1)）"
