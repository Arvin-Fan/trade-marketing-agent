# Contributing

欢迎提交文档改进、测试用例和不依赖真实账户的代码改进。

提交前请运行：

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
python -m unittest discover -s tests -v
```

请使用合成数据或公开示例，不要提交客户数据、运行快照、报告、日志或任何凭据。
