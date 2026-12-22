# AHCLI

**Agent & Human CLI：同一条命令，两种第一用户。**

[English](README.md) | 简体中文

AHCLI 是一份简短的命令行工具规范，适用于人和 AI agent 都要用的工具。它有 8 条规则，还有一个脚本，用来比较两者各自能看到什么。

```console
$ ci wait web 42
error build_failed: web #42 ended as failure after 3m12s.
Nothing was changed.
next: ci log web 42

$ ci wait web 42 --json
{"error":{"kind":"build_failed","message":"web #42 ended as failure after 3m12s.","changed":"no","next":["ci log web 42"]}}
```

命令、事实、退出码和下一步都相同。只有格式不同，而且只因为调用方要求了 JSON。

## 规则

1. **两者用同一条命令。** 没有 agent 专用命令，也没有必须由人守着屏幕才能做的事。
2. **两种输出包含同样的事实。** 文本和 JSON 都不能缺少对方有的事实。结果太长被截断时，两边都要说明。
3. **只有被要求时才换格式。** 管道、CI 或检测到 agent 都不算要求。
4. **有人能回答时才提问。** 否则立即失败，并说明缺哪项输入。
5. **确认时要写出目标名称。** 只给 `--yes` 删不掉任何东西。
6. **错误要说明发生了什么、接下来做什么。** 包括是否已经造成改动。
7. **耗时任务可以接着等。** 先给出 ID，再开始等待。
8. **外部文本只是数据。** 它不能控制终端，也不能夹带命令。

准确条文见[规范正文](SPEC.md)，每条规则的依据见[设计理由](RATIONALE.md)，两者均为英文。

## 检查一条命令

```bash
git clone https://github.com/AHCLI/spec ahcli && cd ahcli
python3 check/parity.py -- mytool list
```

脚本会把命令运行四次，请选择可以安全重复执行的命令。它能发现缺失的值和变化的格式，并列出仍需人工判断的内容；[不覆盖的范围](SPEC.md#checking-a-tool)写在规范正文里。需要 macOS 或 Linux，以及 Python 3.9 或更高版本。

## AHCLI 不管什么

自然语言输入、记忆、规划循环和沙箱，都属于调用工具的 agent。AHCLI 只约束工具本身，也不限定语言、框架或终端 UI 库。

## 相关工作

「人和 agent 同等重要」不是 AHCLI 首先提出的。[The CLI Spec](https://clispec.dev) 和 [Vercel 的 CLI 指南](https://vercel.com/design/cli)都这样主张，AHCLI 以它们为基础，增加了两点：要求两种输出包含同样的事实，以及在真实终端里运行工具的检查。各规范的分歧见[设计理由](RATIONALE.md#how-it-compares)。

## 状态

0.1 版是草案，还会修改。目前没有公开的工具声明支持它。如果某条规则不适合你的工具，请[提交 issue](https://github.com/AHCLI/spec/issues)。提交改动前请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

采用 [Apache 2.0](LICENSE) 许可证。错误格式改编自 The CLI Spec，见[署名](SPEC.md#credits)。
