# AnimaPromptDesk

一个 Windows 版 ComfyUI 自定义节点。输入中文画面描述，点击「忠实转为英文」，检查结果后再出图。节点只处理文字，不需要参考图。更换种子或重新运行工作流不会重复请求云端。

## 安装

在 ComfyUI 便携版根目录（包含 `python_embeded` 的文件夹）打开 PowerShell，执行

```powershell
git clone https://github.com/XQS154921/AnimaPromptDesk.git ComfyUI/custom_nodes/AnimaPromptDesk
.\python_embeded\python.exe -m pip install -r ComfyUI/custom_nodes/AnimaPromptDesk/requirements.txt
```

重启 ComfyUI，通过本机 `127.0.0.1` 或 `localhost` 打开页面，按 Ctrl + F5 刷新。双击画布搜索 `AnimaPromptDesk` 或「云端写词」。将 STRING 输出连接到 CLIP Text Encode 的 text 输入。若输入口不可见，在编码节点右键菜单中将 text 控件转换为输入。

## 写词

1. 点击 OpenAI 或 Go，或输入第三方 HTTPS 兼容地址。切换地址后，节点按该地址查找本机凭据。
2. 输入 API Key，点击「保存」。选取支持文本对话的模型。模型列表为空时，检查服务是否支持 GET /models，再点「刷新列表」。
3. 在下方输入中文，点击「忠实转为英文」。上方英文框可编辑，运行工作流时使用此框的当前内容。也可以直接手写英文。
4. 如需清除本机密钥，选择原地址后点击「忘记」。此操作不会撤销供应商处的密钥。

| 服务 | 地址 |
| --- | --- |
| OpenAI Chat Completions | `https://api.openai.com/v1` |
| OpenCode Go | `https://opencode.ai/inference/go/v1` |
| 第三方兼容服务 | 服务商提供的 HTTPS 基础地址，或完整的 /chat/completions 地址 |

Go 请求使用独立的推理路径和会话头。普通 OpenAI 兼容接口使用 Bearer 鉴权。节点不支持仅提供 Responses API 的模型。本地 HTTP、局域网服务和远程访问不在当前支持范围。

## 如何检查翻译

下列示例可用于更换模型后复测。关注含义，英文措辞可能不同。

| 输入 | 检查重点 |
| --- | --- |
| 一个二次元美少女 | 可译为 one beautiful anime girl，不擅加服装、发型或灯光 |
| 画面左边一只蓝色茶杯，右边两只红茶壶，纯白背景，没有人，不要阴影。 | 左右、数量、颜色与两项否定均保留 |
| (银色短发:1.25), green eyes, 穿黑色风衣的成年女性，背对镜头，招牌上写着「月光书店」，不要其他文字 | 权重、背向、原文招牌和排除条件均保留 |

云端翻译仍可能遗漏细节。请在出图前核对英文框。翻译准确也不保证绘图模型会遵循每项约束。

## 数据与费用

- 使用 Windows 凭据管理器保存密钥。点击保存或首次使用新密钥成功转换后会持久化。密钥不随工作流导出。仅安装可信的自定义节点。
- 获取模型列表会联系对应服务。点击转换会发送提示词，可能消耗供应商额度。仅向可信的 API 地址提供密钥。
- 英文结果属于工作流内容，可能出现在工作流文件或图片元数据里。分享前请检查。

## License

MIT © 2026 XQS154921
