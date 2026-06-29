# PBIP Doctor

[English README](README.md)

PBIP Doctor 是一个面向 Power BI 源代码项目的只读质量门禁工具。它可以在本地或 GitHub Actions 中扫描 PBIP、PBIR 和受支持的 TMDL 文件，帮助 Power BI 团队在合并代码前发现结构、布局、导航和源代码管理问题。

![PBIP Doctor CLI demo](docs/assets/pbip-doctor-cli-demo.svg)

## 快速开始

从当前仓库安装：

```bash
python -m pip install -e .
pbip-doctor version
pbip-doctor scan examples/healthy-project
```

常用报告格式：

```bash
pbip-doctor scan path/to/project --format console
pbip-doctor scan path/to/project --format json --output pbip-doctor.json
pbip-doctor scan path/to/project --format markdown --output pbip-doctor.md
pbip-doctor scan path/to/project --format html --output pbip-doctor.html
pbip-doctor scan path/to/project --format sarif --output pbip-doctor.sarif
```

## GitHub Action

在其他仓库中加入下面的 workflow，即可在每次 push 和 pull request 时扫描：

```yaml
name: PBIP Doctor

on:
  pull_request:
  push:
    branches:
      - main

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: Adam-pd/pbip-doctor@v0.2.0
        with:
          path: .
          fail-on: error
```

SARIF 上传、矩阵运行和 Windows 示例见 [docs/github-action.md](docs/github-action.md)。

## 配置文件

生成带注释的默认配置：

```bash
pbip-doctor init
pbip-doctor config validate
```

PBIP Doctor 会优先读取 `pbip-doctor.yml`，其次读取 `.pbip-doctor.yml`。CLI 参数优先于配置文件，配置文件优先于程序默认值。详情见 [docs/configuration.md](docs/configuration.md)。

## 退出码

- `0`：没有达到失败阈值的问题
- `1`：warning 达到失败阈值
- `2`：error 达到失败阈值
- `3`：配置、工具或运行环境失败

默认阈值是 `--fail-on error`。如果希望 pull request 更严格，可以使用 `--fail-on warning`；如果只想生成报告，可以使用 `--fail-on none`。

## 功能状态

| Capability               | Status        |
| ------------------------ | ------------- |
| PBIP structure scan      | Stable        |
| PBIR layout scan         | Experimental  |
| Navigation validation    | Experimental  |
| TMDL duplicate detection | Stable        |
| GitHub Action            | Experimental  |
| SARIF                    | Experimental  |
| PBIX parsing             | Not supported |

## 支持范围

PBIP Doctor v0.2 支持：

- 识别 PBIP 项目根目录，包括父目录中存在多个项目根的场景
- 对 PBIR `definition/` 报表目录进行保守的页面、视觉对象、书签和导航检查
- 对 TMDL 表、度量值和数据源线索进行轻量发现
- 对 `.json`、`.pbip`、`.pbir` 和 `.pbism` 文件进行 JSON 语法检查
- 生成页面、视觉对象、书签、语义模型表、度量值和数据源类型清单
- Console、JSON、Markdown、HTML 和 SARIF 报告
- GitHub Actions Job Summary 和 workflow command annotation
- 严格 YAML 配置文件

## 不支持范围

PBIP Doctor 不会：

- 解析、反编译或修改二进制 `.pbix` 或 `.pbit` 文件
- 操作 Power BI Desktop
- 部署到 Microsoft Fabric
- 修改 PBIP、PBIR、TMDL、缓存或本地设置文件
- 猜测未公开的 Power BI 文件结构
- 执行 DAX、Power Query M、模型刷新或工作区操作
- 通过 GitHub API 自动发布 PR 评论
- 使用 OpenAI 或任何外部 AI 服务

## 安全和隐私

核心扫描器完全离线、只读运行。它不会上传项目文件、凭据、报表元数据或模型元数据。在 GitHub Actions 中，它只会根据本地扫描结果写入报告、annotation 和可选 SARIF。

报告可能包含文件路径、页面名、视觉对象名、表名和度量值名。公开分享报告前请先审阅。

## 文档

- [配置文件](docs/configuration.md)
- [GitHub Action](docs/github-action.md)
- [SARIF](docs/sarif.md)
- [GitHub Job Summary](docs/github-summary.md)
- [规则](docs/rules.md)
- [架构](ARCHITECTURE.md)
- [路线图](ROADMAP.md)

## 参与贡献

欢迎贡献。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，并运行：

```bash
ruff check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

测试数据必须是自行构造的合成数据。请不要加入真实客户、雇主、课程作业或有版权的 Power BI 文件。

## License

PBIP Doctor 使用 [MIT License](LICENSE)。
