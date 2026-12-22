# Strata

**v3.0.0　·　Windows x64　·　本机 NEXUS 模拟交易**

Strata 在一个桌面工作台里管理多个策略通道。每条通道可以分别绑定模拟账户、设置预算和策略参数，查看合约净仓、委托、成交及运行记录。

[下载 Windows 便携版](releases/v3.0.0/Strata-3.0.0-Nexus-Windows-x64.zip)　·　[使用说明](docs/使用说明.md)　·　[只读示例](releases/v3.0.0/只读示例.zip)　·　[SHA-256 校验值](releases/v3.0.0/SHA256SUMS.txt)

## 快速开始

1. 下载 ZIP 并完整解压到新的可写目录，双击 `Strata.exe`。需要 .NET Framework 4.7.2 或兼容版本及 WebView2 运行时。程序自带 Python。
2. 在独立运行的 NEXUS 中确认模拟账户与本机端口。在 Strata 顶部打开 **NEXUS 连接**，保存完整的 `http://127.0.0.1:端口/api/v5` 地址并测试。
3. 导入包内的 `只读示例.zip`，新建通道，选择连接。审查示例代码后再确认启动。示例只查询模拟服务状态，输出检查结果后退出。

本发行包不包含 NEXUS 服务、用户账户或交易策略。通道预算不会改变账户余额。当前只支持本机模拟，不提供实盘接入。外部策略拥有当前用户的系统权限，只运行已审查的可信程序。

## 停止通道

- **停止并保留仓位** 会结束策略进程，已有挂单仍可能成交，策略不再管理仓位。
- **停止并平仓** 需要兼容策略和独占登记。该账户合约必须全程专用，无法核实归属或在途委托时会阻止或中断平仓。请在 NEXUS 确认最终成交和剩余仓位。

## 文档导航

| 我想了解 | 文档 |
| --- | --- |
| 运行与排错 | [使用说明](docs/使用说明.md) · [NEXUS 对接说明](docs/NEXUS对接说明.md) · [OpenAPI 参考](docs/nexus-openapi.json) |
| 制作当前桌面端可导入的策略包 | [v3.0.0 策略开发说明](docs/策略开发说明.md) |
| 理解策略核心与公共接口层的分工 | [整体架构](docs/整体架构.md) · [量化程序规范](docs/量化程序规范.md) · [交易接口与风控](docs/交易接口与风控.md) |
| 按纯策略规范离线开发 | [开发必读](AGENTS.md) · [策略接口定义](docs/策略接口定义.md) · [开发与验收](docs/策略开发与验收.md) |
| 查看示例与工具 | [纯策略模板](spec/v1/example/) · [输入输出样例](spec/v1/fixtures/) · [静态检查脚本](tools/check_strategy.py) |

**兼容性提醒**　桌面端 v3.0.0 使用 `main.py` 或 `main.exe` 配合 `strata.json` 的程序包。纯策略接口规范 1.0.0（`strata.strategy/1`）供离线开发与验证，当前桌面端尚不能加载 `strategy.py` 纯策略包。

## 校验下载文件

在下载目录打开 PowerShell，执行下面的命令，将结果与 [SHA256SUMS.txt](releases/v3.0.0/SHA256SUMS.txt) 中同名文件的值对照。

```powershell
Get-FileHash -Algorithm SHA256 .\Strata-3.0.0-Nexus-Windows-x64.zip
```

本仓库分发便携程序、使用与开发文档、示例和检查工具。第三方组件的许可文件随程序保留在 `desktop/lib` 和 `desktop/runtime` 中。
