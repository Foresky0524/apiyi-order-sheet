# Order Sheet · 订单摘录器

[English](README.en.md) · [三份示例](examples) · [如何复核](docs/checks.md) · [MIT](LICENSE)

把几段订单整理成能核对的表格。**一段一行，价格未定留空，两个报价冲突时提醒复核，重复订单保留原行。** 适合收到报价请求后先核对数量、预算和交期。这里的所有示例都使用虚构数据。

| 序号 | 品名 | 数量 | 预算 | 交期 | 缺项 |
|---:|---|---|---|---|---|
| 1 | 石墨色笔记本 | 24 本 | 360 元 | 12 月 28 日 | |
| 2 | 米白色书签 | 100 枚 | | 12 月 30 日 | 预算 |
| 3 | 帆布笔袋 | 30 个 | 240 元 | | 交期 |

上表来自[第一份示例](inputs/demo-cn.txt)。导出的 CSV 还会保留一列 `review`，用来提示需要回看原文的地方。JSON 还会给出能定位到原文的字符位置。

## 先在电脑上跑一遍

用 Python 3.11 或更新版本，下载、解压本仓库，在项目根目录打开终端。以下命令只使用标准库。无需账号、密钥或联网。Windows 也可将 `python` 换成 `py -3`。

~~~sh
python cli.py inputs/demo-cn.txt
python cli.py inputs/demo-cn.txt -o orders.csv
python cli.py inputs/demo-review.txt -o review.json
python cli.py inputs/demo-en.txt --fields "Product|Qty|Budget|Due"
~~~

`orders.csv` 可用表格软件打开。导入时把编号和日期列设为“文本”，以保留前导零和日期原貌。文件已经存在时，请换个文件名。终端中的 `3 rows | 2 to check` 表示共有三行，其中两行需要检查。

## 在 Langflow 中使用

1. 在自己的工作区导入下表任意一个 JSON 流程。流程包含可执行的 Python 代码，导入前请先审阅。请使用可信任的本地环境。
2. 打开流程，确认中间的 **APIYI Order Sheet** 节点中 **Online** 处于关闭状态。打开 Playground，将对应输入粘贴到对话框并运行。
3. 在输出中检查 `missing` 和 `review` 两列。希望核对原文位置时，把 **Format** 切换为 JSON。节点输出文本，保存为本地文件可用上面的命令。
4. 新建自己的流程时，可以把[组件代码](components/order_sheet/apiyi_order_sheet.py)放到自定义组件编辑器。将 Chat Input 连到 Orders，Checked sheet 连到 Chat Output。[Langflow 的组件指南](https://docs.langflow.org/components-custom-components)介绍了其他安装方式。

| 工作流 | 测试输入 | 预期发现 |
|---|---|---|
| [01 中文询价](examples/demo-cn.json) | [原文](inputs/demo-cn.txt) | 书签没有预算，笔袋没有交期 |
| [02 冲突与重复](examples/demo-review.json) | [原文](inputs/demo-review.txt) | 第一行两份预算冲突，第三行与第二行完全相同 |
| [03 English orders](examples/demo-en.json) | [原文](inputs/demo-en.txt) | 自定义英文列名，保留 USD 和单位 |

三个流程已在 LFX 1.14.1 命令行运行，对照离线结果逐项检查。不同版本的 Langflow 图形界面可能有差异。文末提供可重复运行的检查命令。

## 换成自己的列

在 **Fields** 填写 `品名|数量|预算|交期`，或换成你需要的列名。每条订单用单独一行 `---` 分开。离线模式读取带列名的内容，每个字段用换行、英文或中文分号隔开。列名与值之间允许 `:`、`：`、`=`。

~~~text
品名：纸卡；数量：10 盒；预算：待定
---
品名：透明文件袋
数量：8 个
预算：65 元
预算：85 元
~~~

第一行会提示预算和交期缺失。第二行的预算列留空，`review` 会标记预算，避免擅自替你选价。离线模式只按列名识别，无法拆解任意自然语言、PDF、图片或附件。

## 可选的 API易 模式

对于[自然语言示例](inputs/online-fictional.txt)，可在确认授权、模型可用性和价格后使用在线模式。每次运行会将本批文字、列名和所选模型交给 API易 处理，**可能计费**。在关闭状态下，组件不会向 API易 发送请求。Langflow 主机可能自行保存输入、输出或运行记录。

- 在节点的 **APIYI Key** 绑定私密变量，选 **Model ID**，最后打开 **Online**。只用脱敏且有权处理的数据。不要把密钥写入原文、流程、代码、命令参数或截图。
- 命令行用户可在支持隐藏输入的终端运行下方命令。程序优先使用进程内的 `APIYI_API_KEY`，否则提示隐藏输入。未提供密钥会停止。
- 请求使用 [API易 的标准入口](https://docs.apiyi.com/getting-started) `https://api.apiyi.com/v1` 和 Bearer 鉴权，每次调用一个聊天模型。模型返回的候选值仍需逐项比对原文。具体模型和资费以账号显示为准。

~~~sh
python cli.py inputs/online-fictional.txt --live -o online-review.json
~~~

**验证范围**　五个模型选项都已用模拟接口检查请求和回传处理。尚未使用付费服务验证在线精度、响应时间和费用。对模糊的单位、日期、币种和相同数字所属的列，请始终人工核实。切勿将本工具的结果直接用于发货或扣款。

## 测试与复现

~~~sh
python -m unittest discover -s tests
~~~

若要执行导出的流程，建议在单独的 Python 3.12 虚拟环境中运行下列命令。安装依赖需要网络。测试数据均为虚构，下面的检查无需 API 密钥。

~~~sh
python -m pip install -r requirements-langflow.txt
python tools/verify_models.py
python tools/verify_flows.py
~~~

[复核说明](docs/checks.md)收录输入限制、错误处理、输出示例与重新生成方法。独立社区项目，开发和测试使用了 AI 辅助。项目代码采用 [MIT 许可](LICENSE)，示例中随 LFX 导出的上游组件许可见 [第三方声明](THIRD_PARTY_NOTICES.txt)。
