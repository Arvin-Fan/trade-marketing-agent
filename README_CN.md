# Trade Marketing Agent

一个离线优先的 B2B 外贸营销分析工具，用于产品内容审查、网站追踪检查、SEO/GEO 页面检查和只读投放准备。

## 当前可用功能

- 检查产品描述、属性、HTML 参数表、分类、价格和图片 ALT 信息
- 检查 HTML 页面标题、Meta Description、H1、Canonical、内链、JSON-LD 和基础 GEO 可引用性信号
- 生成 GA4 只读报表请求计划和本地分析结果
- 校验 Meta 只读配置并生成不可发布的本地广告草稿
- 通过受限 WordPress 公开 GET 连接器读取经过授权的公开数据
- 输出 JSON、Markdown 和 HTML 报告
- 支持批量 CSV/JSON 审查、规则阈值配置，并保留技术参数作为受保护的输入证据

## 安装和运行

需要 Python 3.11 或更高版本。

```powershell
git clone <repository-url>
cd trade-marketing-agent
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -e .
trade-marketing-agent --help
trade-marketing-agent demo
trade-marketing-agent seo --input examples/page.html --url https://example.com/product
```

项目默认离线运行，不需要 API Key。示例数据全部是合成数据。

## 安全边界

项目不会自动修改网站、发布内容、创建广告或调整预算。缺少凭据的数据保持未知，不会被写成零值。请不要提交 API Token、OAuth 文件、客户数据、订单数据或生产快照。

## 架构

连接器负责读取和标准化数据，审查模块负责生成带证据的 Findings，报告模块负责输出 JSON、Markdown 或 HTML。可选的 AI 总结层尚未包含在当前版本中。

## 路线图

请查看 [ROADMAP.md](ROADMAP.md)。

## 许可证

MIT License，详见 [LICENSE](LICENSE)。第三方依赖说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
