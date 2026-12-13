# 3D 漫步游戏制作 · build-walksim

**给 Codex 一段参考视频、几张图片，或者一段场景描述，做一个能走进去的第一人称 3D 网页游戏。**

这个 Skill 整理自一次雨后天台漫步游戏的制作过程。它帮助 Codex 把参考画面拆成空间、材质和镜头动作，先搭出能用键鼠探索的场景，再打磨光影，最后按需打包成离线 HTML、录制实机演示。

[下载 ZIP](https://github.com/NIGUDASMIKE/3Dgame-walk/archive/refs/heads/main.zip) · [查看 Skill](build-walksim/SKILL.md) · [写实场景指南](build-walksim/references/scene.md) · [实机录制指南](build-walksim/references/capture.md)

> 仓库分享的是制作方法和配套工具。成品游戏源码、原始参考视频、模型和贴图均未收录。你可以用自己的素材做天台、海边、老街或其他场景。

## 快速安装

**用 Codex 安装**

把下面这行发给 Codex。

```text
请用 $skill-installer 安装 https://github.com/NIGUDASMIKE/3Dgame-walk/tree/main/build-walksim
```

**手动安装**

下载 ZIP 后解压，找到含有 `SKILL.md` 的 **`build-walksim`** 文件夹。把这个文件夹整体复制到下列任一位置，保留里面的子目录。

| 使用范围 | 安装后应能找到的文件 |
| --- | --- |
| 当前项目 | `.agents/skills/build-walksim/SKILL.md` |
| 当前用户的所有项目 | `~/.agents/skills/build-walksim/SKILL.md` |

在 Codex 中输入 `$build-walksim` 检查能否选中。如果没有出现，重启 Codex 后再试。更多安装方式见 [Codex Skills 官方文档](https://developers.openai.com/codex/skills/)。

## 做第一个场景

在项目里调用 `$build-walksim`，附上你想参考的素材。可以只描述一个瞬间，也可以分别指定每段视频的用途。

> $build-walksim 雨刚停，我想沿着城市天台慢慢走。左边是隐在雾里的玻璃塔，右边是湿漉漉的水泥立柱。低头能看到脚边的积水，抬头能看见塔顶。用 WASD 行走、鼠标环顾，按住右键看远处。请交付一个可以离线打开的 HTML。

如果已有可玩的版本，也可以只改一处。例如固定开场机位，先解决几栋楼长得太像的问题，再从楼沿走一遍，观察窗框、屋顶设备和倒影在移动时是否自然。

## 它怎样工作

| 阶段 | 实际做法 |
| --- | --- |
| 读参考 | 按时间抽帧，找地平线、道路消失点和主景。把场景外观与转头、停步的节奏分开处理。 |
| 做可玩原型 | 用 Three.js 和 WebGL 2 搭起可行走区域，验证鼠标视角、斜向移动、碰撞与暂停恢复。 |
| 细化光影 | 用近景几何、中景立面和远景雾气拉开层次。需要时用 Blender 与 Cycles 预计算静态光照，水面倒影随相机实时变化。 |
| 打包交付 | 将代码、模型、贴图和必要的许可信息打进单个 HTML，断网重新打开并实走测试。 |
| 录制演示 | 在兼容的游戏里模拟键鼠操作，录下实际视角与界面。示例路线从天台起步，俯看街道，抬头望向楼群，再回到行走方向。 |

## 配套工具

按任务安装所需依赖。只想先试做一个场景，可以从上面的调用示例开始。Blender 是可选的制作工具，玩家打开打包后的游戏时无需安装它。

| 工具 | 用途 | 运行环境 |
| --- | --- | --- |
| [sample_reference.py](build-walksim/scripts/sample_reference.py) | 从本地视频抽取带时间记录的参考帧 | Python、PyAV、Pillow |
| [pack_game.cjs](build-walksim/scripts/pack_game.cjs) | 按[资源清单](build-walksim/references/offline.md)打包离线网页 | Node.js、项目内的 esbuild |
| [record_walk.py](build-walksim/scripts/record_walk.py) | 按[示例路线](build-walksim/references/rooftop.json)录制 MP4 并校验帧数和时长 | Python、PyAV 17+、NumPy、Pillow、Playwright、Chromium 系浏览器 |

录制工具面向本地可信的网页游戏。更换项目时，按[录制指南](build-walksim/references/capture.md)核对加载完成标记、键鼠输入、帧时钟和音频接口。示例路线为 20 秒、30 fps，目标帧率用于视频导出，实际运行帧率取决于设备与场景。
