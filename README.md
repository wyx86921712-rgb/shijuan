# 拾卷

一个人的书斋：一个安静、极简的电子书阅读器，纯前端、可离线、可装到主屏幕。

- 认得 EPUB、PDF、MOBI / AZW3、FB2、CBZ、DOCX、HTML、Markdown 与 TXT；zip、RAR、7z、tar、gz 压缩包会自动拆开（RAR / 7z 由附带的 7-Zip WebAssembly 版解压，见 vendor/7z-wasm 里的许可），一次收下里面所有的书
- 翻页与无缝滚动、竖排、划线笔记、书签、朗读、生词温习、分类、私密书架、PDF 转文字版、读书日历、年度回顾
- PDF 转文字版：扫描件和乱码页可用文字识别（tesseract.js，Apache-2.0；中文模型来自 tesseract.js-data，见 vendor/tesseract）
- 找书：内置维基文库、互联网档案馆、古登堡计划三个书源，可添加自己的 OPDS 书源（如 Calibre），书源能导入导出
- 对照翻译：Chrome 里用浏览器自带的本机离线翻译；也可选择连接 Claude（填你自己的 Anthropic API Key，只存本机），不连也完全能读
- 书与笔记只存在你自己的设备里，不上传；用「备份全部 / 从备份恢复」在设备间搬运

打开网页后：iPhone 用 Safari「分享 → 添加到主屏幕」，Mac 用 Safari「文件 → 添加到程序坞」。
