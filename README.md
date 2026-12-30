<h1 align="center">一人一册 · Memory Card</h1>

<p align="center"><strong>把照片、短片和一句记了很久的话，做成一支送给某个人的视频贺卡。</strong></p>

<p align="center">Codex Skill · 9∶16 竖屏 · 1080 × 1920 · 本地渲染</p>

<p align="center">
  <a href="docs/preview/mira-cover.jpg"><img src="docs/preview/mira-cover.jpg" width="32%" alt="乔迁贺卡封面，墨绿丝绒年册上烫着 Mira 的名字，右侧是贝壳书扣"></a>
  <a href="docs/preview/mira-tea.jpg"><img src="docs/preview/mira-tea.jpg" width="32%" alt="十月的书页，窗前一青一白两只茶杯，配文为杯子买了两只，等你来挑。"></a>
  <a href="docs/preview/mira-reply.jpg"><img src="docs/preview/mira-reply.jpg" width="32%" alt="片尾灯塔亮起，Lina 回信说我挑青色的那只。茶叶我带。"></a>
</p>

**朋友搬到海边，给你发来一张照片。** 窗边摆着两只杯子，配文是「杯子买了两只，等你来挑。」

你把这张照片放进送给她的乔迁贺卡。翻到最后一页，远处的灯塔亮了，你在海面上留下一句回信。

> 我挑青色的那只。茶叶我带。

这就是 **Memory Card** 的用法。你告诉 Codex 想送给谁、发生过什么、对方喜欢什么。它帮你挑出值得留下的细节，安排镜头，做成带封面、翻页和署名的手机视频。你也可以只让它选图、摘句或写分镜。

[先试一支样片](#先试一支样片) · [做自己的贺卡](#做自己的贺卡) · [查看乔迁样片配置](assets/example/card.json) · [制作手册](references/production.md)

## 没有对方的原话，也能做吗？

可以。给以前的合伙人送一声问候，就从你们商量店铺设计的那扇窗说起。再翻一页，是她喜欢捡的贝壳。

<p align="center">
  <a href="docs/preview/qinghe-cover.jpg"><img src="docs/preview/qinghe-cover.jpg" width="32%" alt="青禾的中文姓名封面"></a>
  <a href="docs/preview/qinghe-turn.gif"><img src="docs/preview/qinghe-turn.gif" width="32%" alt="实际翻页动画，从两人讨论店铺设计的窗前，翻到一枚贝壳"></a>
  <a href="docs/preview/qinghe-wish.jpg"><img src="docs/preview/qinghe-wish.jpg" width="32%" alt="小林署名的问候，愿下次潮退，你能捡到一枚喜欢的。"></a>
</p>

这支 16 秒贺卡只用送礼人的口吻。回忆停在那扇窗前，祝福留给她下一次看海。[查看样片配置](assets/example/partner.json)

*以上截图和翻页动图取自本项目渲染的两支无声样片。人物、经历和文字均为虚构，场景图片由 AI 生成。点击图片可放大。*

## 先试一支样片

**不需要个人照片、社交账号或付费生成服务。** 如果你在用 Codex，可以复制下面这段话。

```text
请从 https://github.com/Eliza0928/memory-card 安装 memory-card 技能。
如果已经安装，请沿用现有版本。先检查本机渲染环境，
再用仓库自带的虚构素材做一支 20 秒的 1080 × 1920 乔迁样片。
请把 MP4、独立封面和带时间码的预览图放在技能目录之外的新文件夹里。
```

<details>
<summary><strong>喜欢自己运行？展开 Windows PowerShell 命令</strong></summary>

已在 Windows 上验证。需要 Git、Python 3.10+、FFmpeg 和 ffprobe、支持 OpenGL 3.3 的图形环境，以及 Noto Serif SC 或宋体。请确认终端能运行 `git`、`python`、`ffmpeg` 和 `ffprobe`。

```powershell
$skill = Join-Path $HOME '.codex\skills\memory-card'
if (-not (Test-Path -LiteralPath $skill)) {
    git clone https://github.com/Eliza0928/memory-card.git $skill
}
$envDir = Join-Path $HOME '.venvs\memory-card'
$py = Join-Path $envDir 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) {
    python -m venv $envDir
}
& $py -m pip install -r "$skill\scripts\requirements.txt"
$out = Join-Path $HOME ("MemoryCard-Demo-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
& $py -X utf8 "$skill\scripts\card.py" demo $out --height 1920
if ($LASTEXITCODE -eq 0) { Invoke-Item -LiteralPath (Join-Path $out 'card.mp4') }
```

要先快速看版式，可把最后一条渲染命令中的 `1920` 改为 `960`。每次导出使用新目录。想试另一支样片，可接着运行下面的命令。

```powershell
& $py -X utf8 "$skill\scripts\card.py" render "$skill\assets\example\partner.json" "$out-Partner" --height 1920
```

</details>

## 做自己的贺卡

把下面的例子换成你们的故事。只有几张照片也可以开始。

```text
用 $memory-card 给一位曾经带过我的领导做一支 30 秒的退休贺卡。
我第一次独立汇报时，她把白板笔递给我，让我自己讲。
后来我带新人，也养成了把笔递出去的习惯。
我有两张会议室的照片和一段写字的视频。
语气克制，只代表我自己。先给我看选图、开头和结尾的呼应。
```

| 想送给谁 | 可以从什么开始 | 画面怎样接住这份心意 |
| --- | --- | --- |
| 客户 | 对方曾把两张纸样拿到窗边，选了暖白色 | 让晨光掠过纸纹，片尾在同色信笺上致谢 |
| 以前的合伙人 | 第一次出差时一起圈过的地图 | 从地图的折痕翻到对方如今喜欢的山径 |
| 朋友或家人 | 不同季节拍的同一扇窗 | 让四季依次过去，最后停在熟悉的灯光里 |
| 陪伴你一年的创作者 | 一篇真正影响过你的笔记 | 摘录那一句，再用你的行动回应它 |

上面的情境只供构思。想依据小红书等社交账号选材，可以提供可访问的链接和准许使用的素材。**脚本不会自动登录或抓取账号。** 看不到正文时，可以补充原文，或只用自己的回忆。

## 从素材到交付

1. **选片和校对。** 可以按十二个月排成年历，也可以只讲两三件事。原话模式会将节选与录入的正文逐字比对。作者、出处和上下文仍需人工核实。
2. **翻页和回信。** 选择色板、书页标题、正翻或回翻。每页可放一至两个照片或视频镜头。姓名和落款单独排版。复杂的专属动画可先制作成片段再接入。
3. **在手机上验收。** 脚本检查实际解码帧数、时长、音轨和第一帧封面。默认片长上限为 60 秒，成片需短于上限。示例无声，可另配有权使用的本地音频，素材视频的原声不会自动带入。

| 输出文件 | 用途 |
| --- | --- |
| `card.mp4` · `cover.jpg` | 给收件人的竖屏视频和独立封面 |
| `proof.jpg` | 带时间码的画面总览，方便选出要改的那一页 |
| `private-index.md` · `checks.json` | 自己留存的原文出处、镜头清单和检查结果 |

**把真实项目放在仓库之外。** 发送前检查入镜的人和地点。请勿把私人照片、含访问令牌的链接或内部校对文件提交到公开仓库。

[技能说明](SKILL.md) · [素材备忘](assets/brief.md) · [关系与分寸](references/relationships.md) · [原句与镜头](references/editorial.md) · [视觉设计](references/art-direction.md) · [渲染参数](references/production.md)
