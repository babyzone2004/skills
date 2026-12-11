# 用 Fastlane 上传经确认的商店素材

## 定位目标与凭据

1. 从工程的发布配置读取 Bundle ID，从用户指定或已核实的 App Store Connect 记录取数字 App ID，保留已知的当前商店名称。SKU 和 Apple 账号登录名分别是独立字段。
2. 先查看当前项目及已有上传配置、相关环境变量名称和近期成功上传的记录。有可用的 Fastlane API key 配置时，通过 api_key_path 引用原文件。只记录认证结果；密钥内容、会话、密码和验证码留在本机凭据通道。默认 cookie 缺失时继续查已有配置，浏览器登录情况不能单独说明 API 会话是否有效。
3. 以现有凭据只读查询该数字 ID 对应的 App，核对返回 ID、Bundle ID 和已知商店名称（含已核实的更名前名称或本地化名称），再读取对应平台的可编辑版本、状态和版本号。身份或版本冲突时暂停写入，列出冲突字段供用户纠正。若只读访问失败，根据返回区分密钥失效、团队错误或权限不足，只在确实需要时请求用户本机认证。
4. 保存远端涉及的字段及各语言、设备组的媒体 ID、顺序、校验值、处理状态和封面时间。已存在素材时先计算差异；需要替换或删除时核实影响范围并保留可恢复原件。清单和校验值不能恢复原文件。

## 准备上传与执行

- 优先用项目锁定的 Fastlane。用当前安装版的 `fastlane action upload_to_app_store` 检查参数。仅在暂存目录放本轮授权的 locale 和字段，排除内部说明、设计 JSON、审核备注和凭据。截图按 locale、设备和稳定文件名排序，视频使用该版本识别的设备 token 命名。可将规范文件链接至暂存目录，保留已确认成品的原名。
- 例如部分版本能从 `01-IPHONE_67.mp4` 发现大屏 iPhone 视频，对单纯的 `app-preview.mp4` 却可能静默略过。按本机 Fastlane 的设备映射与目标规格选 token，并在写入前用该版本的媒体发现逻辑（如 Deliver::SyncAppPreviews#discover_videos）对照确认清单核对语言、设备、数量、顺序与文件校验值。不可用的参数或设备映射先解决，再传对应媒体。
- 在干净的临时 Fastlane 上下文配置本次上传，避免继承其他 App 的 Deliverfile、价格、分阶段发布或提交设置。下例为已获授权的 iOS 素材上传 lane 内的调用。变量来自前述核验和暂存，按范围开启对应字段或媒体；完全缺席的类别用当前版本的 skip 选项跳过。另行设置已确认的 preview_frame_time_code，或沿用应保留的封面。

```ruby
upload_to_app_store(
  api_key_path: key_config_path,
  app_identifier: verified_bundle_id,
  app_version: verified_version,
  platform: "ios",
  languages: approved_locales,
  metadata_path: staged_metadata,
  screenshots_path: staged_screenshots,
  app_previews_path: staged_videos,
  skip_binary_upload: true,
  skip_app_version_update: true,
  submit_for_review: false,
  automatic_release: false,
  overwrite_screenshots: false,
  overwrite_preview_videos: false,
  force: true
)
```

在项目有 Gemfile 时用 `bundle exec fastlane <lane>` 执行，其他环境使用核对过版本的 `fastlane <lane>`。force 仅用于已审阅 HTML 后跳过 deliver 的交互预览；上传授权来自用户。本轮仅新增或填充缺失项时保留上述覆盖设置，替换已批准的范围时先检查当前版本开关的实际作用范围。[Fastlane deliver](https://docs.fastlane.tools/actions/deliver/)

## 部分成功、回读与回执

- 命令报错时先读取远端差异。曾有 Fastlane 在文案成功后因缺少 review detail 返回 No data；逐个比对 AppInfoLocalization 中的名称和副标题，以及 AppStoreVersionLocalization 中的描述、关键词、宣传文本等。仅在本轮文案均匹配时用 skip_metadata 续传余下媒体。根据失败环节区分身份、输入和服务端处理问题。
- 按 locale 和设备组读取关系中的媒体顺序，与已确认的文件列表逐个比较数量、校验值（按服务端的算法）、处理状态和视频封面时间。异步处理中继续只读轮询；出现失败状态则检查该资产错误。删除、重复写入或整批重试之前先确认实际缺口；处理超时标记待核验，保留远端 ID。
- 最后回读目标版本及发布状态。临时回执记下目标身份、版本、成功字段、各组媒体结果和仍待处理项。仅以远端读回的结果报告成功。
