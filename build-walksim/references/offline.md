# 合成离线 HTML

适用于可信的前端项目，入口为一个 JavaScript 文件，HTML 模板内有 CSS，项目已安装 Node.js 与 esbuild。已有构建工具且能满足交付要求时，沿用原配置。此脚本只内嵌声明的资源，不会自动下载网址、寻找贴图、打包动态请求或修复缺失的授权信息。

在项目根目录用相对路径编写清单，按真实工程替换文件名。示例中的外墙纹理和模型是占位示意，需由项目提供。

```json
{
  "entry": "src/game.js",
  "template": "src/page.html",
  "assets": {
    "FACADE_DATA": "assets/facade.webp",
    "GEOMETRY_DATA": "assets/roof.glb"
  },
  "notices": ["node_modules/three/LICENSE"]
}
```

- 模板在页面元素之后放一个 `<script>/*JS*/</script>` 和一个 `<!--/*LICENSE*/-->`。保留所有所需的依赖及素材许可。模板里不要有额外的相同标记。
- 每个资源键使用唯一的大写标识符。脚本会将这些字符串替换为原始 Base64。图片可写成 `"data:image/webp;base64,FACADE_DATA"`。二进制模型可用 `Uint8Array.from(atob("GEOMETRY_DATA"), c => c.charCodeAt(0)).buffer` 解码后传给加载器。模型中引用的纹理也需要内嵌。只声明实际使用的文件。
- 从技能目录运行 `node scripts/pack_game.cjs project/manifest.json work/play.html`，输出应为新文件。输入路径相对于清单。对大资源先做精度和尺寸取舍，内嵌会增加文件字节数。
- 在无网络的浏览器环境测试发布文件，检查脚本、模型、声音与着色器的控制台消息。关闭原开发服务器，在另一个目录打开副本并实走。发现缺失资源时检查动态导入、远程字体、运行时解码器与外部材质引用。
- 公开前检查 HTML 中是否有项目绝对路径、个人注释、素材来源元数据或调试内容。只将最终发布文件交给需要游戏的收件人。
