# 制作可确认的商店页

## 截图与视频

- 先按目标平台、设备族和方向核对 Apple 接受的画布、尺寸、数量和视频规格，再选取景设备。支持较矮屏幕的 App 可以在该机型实拍，等比放进符合提交规格的画布；检查滚动后的可见内容，使核心操作完整入镜。[截图规格](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) · [App Preview 规格](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications/)
- 首张图优先回答“打开它，我能做什么或感受到什么”。每张图只保留一个醒目的主标题，通常一至两行，省去上下装饰性副标题。放大真实界面、收窄两侧留白。竖屏可从画面占宽约 94% 起稿，再按内容调整。在手机商店缩略图和原尺寸各看一次，核对字能读清、界面无拉伸、按钮和主要结果清楚可辨。
- 配色从实际产品取样。温馨治愈类可用柔和浅底、深色字和圆润粗体，其他产品按气质选字。实际渲染全部标题并核对字形覆盖、地区字形、授权和断行。先调措辞和换行再缩字，避免某个语言的主标题明显变小。
- 用当前版本的真机或 iOS 模拟器截图、录屏。可以准备示例数据或滚到内容最有代表性的位置，保持交互和渲染与实际产品一致。视频尽早展示核心操作，再展示结果与后续用途。按语言检查 UI、字幕、声音权利和封面时间。导出后实际解码，核对画幅、时长、帧率、编码与音轨，抽看首尾及转场；若探测工具只返回时长，用 AVFoundation 等读取轨道。
- 文案从实拍内容取证。名称用已确认的本地化名称，副标题说清核心价值，描述按主要用途展开，关键词按当地搜索用语撰写。确认当前 Apple 字段限制，尤其注意关键词的 UTF-8 字节数。[本地化字段](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information/)

## 生成 HTML 给用户确认

在项目临时目录准备一个仅含本轮可公开素材的预览目录。按下列约定暂存文件，可用本地符号链接指向成品。以下命令中的 SKILL_DIR 指 Skill 安装目录，REVIEW_DIR 指该预览目录。

- `metadata/<locale>/` 放 UTF-8 文案。工具识别 name、subtitle、promotional_text、description、keywords、release_notes 的 .txt 文件。
- `screenshots/<locale>/` 放 PNG 或 JPEG，用 01、02 等前缀表示上架顺序。多个设备规格可分子目录。
- `app-previews/<locale>/` 放 MP4、MOV 或 M4V。同目录可放同名 JPG 作封面，单条视频也可用 poster.jpg。多个设备规格同样可分目录。

先生成只包含简中交付物的独立确认包：

```sh
python3 "$SKILL_DIR/scripts/review.py" "$REVIEW_DIR" zh-Hans
```

确认后，以实际 locale 的顺序重新运行同一命令并列出所有已完成的语言，简中放在第一位。工具在该目录写出 review.html 与 app-store-assets.zip，ZIP 只收录本轮列出的语言和页面实际使用的素材。没有视频需求时可省略对应目录。按本次委托核对每种语言的字段、图数和视频数。

直接打开生成的 HTML，或对该临时目录使用只监听回环地址的静态服务器。逐个切换语言、点开原图、播放视频、复制文案并打开 ZIP 核对内容。返修后重新生成预览和包，保持页面与待上传文件一致。
