# 《花花栽培》：有条件复用

仅在当前项目确认为《花花栽培》时应用。路径均相对项目根目录，不依赖某台机器的挂载路径。

## 已确认视觉与偏好

- 明亮暖色手绘温室；暖棕描边、自然绿叶、带简洁微表情的花朵。
- 用户不需要游戏图标与游戏名；详情图可用短玩法标题。温室、木桩、喷壶、幼芽、成熟花朵、采收花篮是实际元素。
- 适用三图叙事：温室培育、点击采收入篮、花朵收集。不要把枯萎态计入“可爱花朵数量”的营销承诺，不凭旧文档宣称新增功能。

## 优先检查素材

| 用途 | 路径 |
| --- | --- |
| 当前运行包 | `apps/mini/dist/game.js` |
| 正式环境 | `apps/mini/dist/resources/assets/bg_000.png`、`home/` |
| 花朵与成长原画 | `output/imagegen/flower-redraw/cutouts/` |
| 运行切片 | `apps/mini/dist/resources/assets/flower-samples/` |
| 配乐与音效 | `apps/mini/dist/resources/assets/BGM_P01.mp3`、`HarvestBubble*.wav`、`NmkLand.wav` |
| 实际绘制参考 | `docs/reviews/flower-style/full-catalog/` |
| 运行与触摸隔离示例 | `scripts/test_harvest_combo_runtime.cjs` |
| 静态绘制示例 | `scripts/render_flower_samples.cjs` |
| 已交付封面 | `output/marketing/wechat-cover/` |
| 已交付推广素材和母版 | `output/marketing/wechat-promotion/` |

先确认路径存在且内容与当前游戏一致。`flower_docs/` 早期概念图和 `release/` 资源可能旧于正式资产。

## 合成与录制经验

- `home/wood.png` 有透明留白，先按 alpha 有效边界裁切再定位。
- 本次 `home/picnic-basket.png` 为 700×720 上下双段精灵图：上半完整篮子，下半前沿遮挡片。不要把两段当作一个篮子；新版尺寸变化时重新检查。
- 花朵运行切片可能含多帧，静态图优先用单张 `cutouts/plant-XX.png`，避免把并排动画帧误作双生花。
- 视频使用隔离存储和演示花朵，不碰玩家存档。资源按需加载时，先设演示植物并推进绘制，再等全部相关花朵解码；只等向日葵可能导致片头缺花。
- 录制存档保持正常有水状态。可在隔离环境中暂不展示无关解锁提示，不改正式运行包。使用实际触摸处理采收，不伪造奖励数字。
- 本次视频来自完整运行包在 Chromium 的虚拟时钟采样，不能称为微信真机录像。新录制重新检查当前运行入口，不盲目复制旧 bundle 字符串替换锚点。
