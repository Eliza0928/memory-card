# 从素材到成片

## 运行条件

主工作流在 Windows 上验证。用 FFmpeg 和 ffprobe、Python 3.10+、Pillow、NumPy、ModernGL 和 OpenGL 3.3。中文用本机 Noto Serif SC 或宋体，英文手写体随附 Allura 和 OFL。其他平台要为 `album.py` 配置当地可用的中文字库及可用的独立 GL 上下文。缺字或不支持的符号应换字库或用别的完整原句。

本机可在技能根目录用 PowerShell 调用 `scripts/card.ps1`。它优先使用 Codex 自带 Python 和 D 盘现有依赖，可用 `MEMORY_CARD_PYTHON` 指向其他 Python。已有隔离环境可直接在其中运行 `python scripts/card.py`。缺依赖时在隔离环境装 `python -m pip install -r scripts/requirements.txt`。脚本不会登录社交账号、访问生成服务、下载配乐或自动向外发送成片。

## 本地操作

下面的路径仅举例。先确认物理盘、余量、旧版和本轮临时目录。按用户要求存放素材与成品。为每位收件人单独开项目，勿放入技能仓库。命令中的名字、目录与祝福由制作人按当次对话填写。

```powershell
$card = Join-Path $HOME '.codex\skills\memory-card\scripts\card.ps1'
& $card demo 'D:\DevTemp\MemoryCard\demo-01'
$case = 'D:\Projects\PrivateCards\light-01'
& $card init $case --recipient '收件人' --sender '署名' --occasion '乔迁'
& $card inventory "$case\media"
# 由助手完成挑图、原文核对、按配置写好 card.json
& $card audit "$case\card.json"
& $card render "$case\card.json" "$case\preview-01" --height 960
& $card render "$case\card.json" "$case\HD-01" --height 1920
```

`init` 建空白项目，含 [可选备忘](../assets/brief.md)。`inventory` 读取本地可用素材的尺寸、时长和音轨，不猜拍摄日期。每次导出使用新目录，默认保留原版。帧通过管道直接编码。若要复用旧照片可直接写绝对路径，无需复制。试剪、失败后残留与客户资料分开放置。仅在检查成片并核实临时文件归属后清理。

## 填写 card.json

参看 [虚构的完整配置](../assets/example/card.json)。每次都创建新项目，示例只用来理解语法。

- `recipient / sender / occasion` 是称呼、落款、场合。场合供制作人阅读。`theme` 有 ground、ink、gold 和 paper 四色。`limit` 默认为 60，成片严格小于此秒数。每节 `seconds` 取整到 24 fps，含转场。预算包括封面。
- `cover` 是竖版静态图，至少 1 秒，首帧完整进入正片。默认排收件人名和一行可选小字。图已带姓名时设 `printed: true` 和 `lines: []`。封面主字位约为宽 40%、高 44%，右侧留给书扣。
- `letter` 可删。若有，至少 1.25 秒。默认姓名和最多三行信。`closing` 至少 2.25 秒，最多三行祝福并自动签名，正文自 52.5% 高度往下排。两者均可接静态图、预制动态片段或全屏成品镜头。已含字的成品用 `printed: true`，署名须在原片中做好。需要固定上一行、替换下一行的双人对答时，用独立字幕层预制片尾再接入。
- `sources` 中每个来源有唯一 id、kind 为 body、可定位的 locator、含上下文的原文 body 和布尔值 checked。人工对到原文后再设为 true。链接清掉访问参数。脚本验证去掉排版换行的字串在 body 内连续出现，不替用户验证作者、时序、真伪或用图权。
- `pages` 每一页写 label、seconds（至少 1.5）、media（1–2 个）。`lines` 为一至两行，原文必须填 `source` 引用编号。没有文字用空数组和 `role: silent`。只有允许创作页面文案时才把顶层 `quotes_only` 设为 false 再使用 `role: sender`。如每页都必须有亲笔原文，另设顶层 `require_quotes: true`，阻止留白。信笺与片尾独立。
- 页脚 `footer` 可设全局或逐页。回翻的目标页设 `reverse: true`，画面方向改变，页次不变。画面与文字跨帖时用 `note` 写明缘由。若明确要求十二个月，设 `annual: true` 并为每页填数字 month 1 至 12，允许同月多页。脚本按输入字段检查缺月与顺序，素材实际年月仍须核对。
- 路径相对 card.json 或用绝对路径。镜头既可写路径，也可写 `{"path":"media/sea.mp4","start":1.2,"focus":[0.55,0.4]}`。focus 从左上角开始，0–1。页内可单张、实拍视频或两张素材柔焦流动，双镜头在中间交替。裁切先看小样，视频不够长时末帧会停留。竖版画幅 9∶16，书页相框约 4∶5。视频素材不带入原声。
- `music` 为 null 时静音。需要配乐时，按当前项目的创作偏好使用音乐工具生成原创配乐，或使用用户已提供且获授权的本地音频。确认片长后选曲，给片尾留呼吸。脚本要求音频足长，按片长截取并给最后 0.75 秒淡出。保留同期声、语音、翻书声或精准落拍时，先完成独立混音，再传入其路径。

## 同一工作流的不同投入

- 素材已齐时，先做 3–6 个章节的低清样。重要纪念日可用 12 个月和多页重点回忆。用 `audit` 看可读时长，优先减文字和重复镜头。
- 复杂版本可以把封面珠宝、会动的书签、立体景、人物偏爱的远景做成单独镜头。先用绘制稿确定质感，再决定是否真要付费制作其中几秒。图像生成与视频服务各有授权范围。每个新项目重新核实用量、费用和隐私，不上传人物资料作无关测试。
- 封面、标题、画面、配乐各自留可修改源。示例的翻页是真实弯曲网格、双面纸、纸背纹样和翻页阴影。日后若需有不同起落姿势的生物或珠宝机关，应为它做独立绑定或实拍镜头。不要把照片扭动当成真实动作。

## 交付

`card.mp4` 和 `cover.jpg` 是外发候选。`private-index.md` 是含来源和文件名的内部校对单，`proof.jpg` 是带时间的缩览页，`checks.json` 留存视频完整解码、主轨首帧与封面误差、帧数和音轨检查。只有检查通过且看过校样后才能称为完成。自动校验无法判断审美、错人或错年。给用户新版与旧版入口，提及无声、缺失材料和任何未经指定的创意选择。
