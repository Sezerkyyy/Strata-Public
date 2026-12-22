# Strata 与 NEXUS 对接说明

NEXUS 独立运行，负责模拟撮合、账户和结算。Strata 的运行代码只需要网络连接，不需要 NEXUS 的安装目录或数据库。两个工程没有启动顺序以外的文件依赖。Strata 可先打开，启动模拟通道时所选服务必须可用。

## 配置与确认

1. 在 NEXUS 确认本机服务和端口。隔离测试使用各自的端口、数据库与目录。一个端口的别名不能证明数据库身份，运行时不得替换该端口对应的账户。
2. 在 Strata 保存完整的 `http://127.0.0.1:<port>/api/v5` 地址并为通道选中该账户。只接受明确的本机 HTTP 地址，不带额外路径、账号、代理、查询串或重定向。不允许回退到默认端口、私有账本或其他账户。
3. 先访问 `GET /sim/status?instId=BTC-USDT-SWAP`。以下路径均相对绑定的 API 根地址。核对响应 code 为字符串 0、mode 为 local-paper、serviceOnline 为 true、liveTradingAvailable 为 false、instId 与通道一致。marketReady 和 reason 单独判断。连接被拒、超时、行情过期和时钟未同步分别显示。
4. v3 顶部连接测试使用 BTC-USDT-SWAP，实际通道还要检查自己的标的。盘口请求可能推进模拟撮合，不用它探活。公开行情和历史查看留在 NEXUS。

## 平台字段由接口层转换

| 用途 | NEXUS 路径或字段 | 约束 |
| --- | --- | --- |
| 服务与时间 | GET /sim/status、/public/time | 校时、合约和行情就绪后才评估新开仓 |
| 合约规格 | GET /public/instruments | 核对合约类型、面值、最小量与价格步长 |
| 行情 | GET /market/candles | 按时间升序取已闭合记录，确认字段为 1，按正确时间边界计算结束时刻 |
| 账户 | GET /account/balance、/account/positions | 分清总权益、可用余额、净仓和可平数量 |
| 未决和历史 | GET /trade/orders-pending、/trade/orders-history、/trade/order | 查全分页，按客户委托号或订单号核实 |
| 成交和资金 | GET /trade/fills、/account/bills | 成交量、成交价、手续费与资金费以实际记录为准 |
| 交易指令 | POST /trade/order、/trade/cancel-order | 仅在获准的本机模拟场景下执行，查单后再确认结果 |

例如标准标的 `BTC/USDT:PERP` 对应 NEXUS `BTC-USDT-SWAP`。仅在线性合约且每张面值以基础币计量时，持仓基础币数量为 `abs(pos) × ctVal`，方向由 pos 的符号决定。K 线数组第 0 项是起始毫秒，第 1 至 4 项是开高低收，第 6 项是币量，第 8 项为收线标记。不能把合约张数直接当币量。周期起点不一致时不能仅改字段名。

## 接口参考与版本

[OpenAPI 接口清单](nexus-openapi.json) 仅供开发参考。servers 中的示例地址不参与账户绑定。实际服务升级后，应在隔离的模拟环境里验证字段和订单语义。

3.0.0 的外部策略程序通过环境变量接收绑定。新纯策略协议将平台交互交给 Strata 的公共接口层。当前发行版不支持实盘，切勿将模拟地址替换成真实交易地址。
