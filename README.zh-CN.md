# PBIP Doctor

[English README](README.md)

PBIP Doctor 是一个面向 Microsoft Power BI Project（PBIP）、Power BI
Enhanced Report Format（PBIR）和 TMDL 语义模型项目的开源、只读静态分析与质量检查工具。

它用于在 Git、CI/CD 和 Pull Request 中检查 Power BI 源文件，不需要打开 Power BI
Desktop，也不会修改用户项目文件。

## 解决什么问题

Power BI 项目逐渐以源代码方式管理，这让代码审查和自动化成为可能，但也带来新的质量风险：

- 报表或语义模型引用丢失
- JSON 文件语法错误被提交
- 报表导航指向不存在的页面
- 视觉对象超出页面边界或大面积重叠
- 页面、表或度量值名称重复
- 本地绝对路径、缓存文件或本地设置泄漏到 Git

PBIP Doctor 会扫描项目目录，输出带稳定规则编号的发现，方便开发者和 CI 系统读取。

## 安装方法

从本地源码安装：

```bash
python -m pip install -e .
```

开发环境安装：

```bash
python -m pip install -e ".[dev]"
```

需要 Python 3.11 或更高版本。

## 使用示例

```bash
pbip-doctor version
pbip-doctor rules
pbip-doctor scan examples/healthy-project
pbip-doctor scan examples/healthy-project --format json
pbip-doctor scan examples/healthy-project --format markdown
pbip-doctor scan examples/healthy-project --format html --output report.html
```

退出代码：

- `0`：没有错误
- `1`：存在警告，但没有错误
- `2`：存在错误
- `3`：工具自身运行失败

如果希望只有错误才让 CI 失败：

```bash
pbip-doctor scan path/to/project --fail-on error
```

## 示例报告截图占位位置

截图占位文件路径：`docs/assets/report-screenshot.png`

## 支持范围

PBIP Doctor v0.1 支持：

- 自动识别 PBIP 项目根目录
- 发现 PBIR 报表目录
- 发现 TMDL 语义模型文件
- 对 `.json`、`.pbip`、`.pbir`、`.pbism` 文件进行 JSON 语法检查
- 基于公开文档的保守结构检查
- 生成项目清单：
  - 页面数量
  - 视觉对象数量
  - 书签数量
  - 语义模型表数量
  - 度量值数量
  - 数据源类型摘要
- Console、JSON、Markdown、HTML 报告
- `ERROR`、`WARNING`、`INFO` 三种严重程度

## 不支持范围

PBIP Doctor 不会：

- 解析、解包或修改二进制 `.pbix` 文件
- 调用 Power BI Desktop、Microsoft Fabric 或租户 API
- 修改 PBIP、PBIR、TMDL、缓存或本地设置文件
- 猜测未公开的 Power BI 文件结构
- 校验私有或未发布的 schema
- 执行 DAX、Power Query M 或模型刷新逻辑

依赖页面布局、导航和书签内部字段的规则会标记为 `experimental`。

## 安全和隐私说明

PBIP Doctor 默认本地运行且只读。`scan` 命令只读取目标项目目录；只有显式传入
`--output` 时才会写入报告文件。

工具不会上传项目内容、凭据、报表元数据或模型元数据，也不会连接 Power BI Desktop、
Fabric 或外部服务。

报告中可能包含文件路径、页面名称、视觉对象名称、表名和度量值名称。公开分享报告前请先审阅。

## Roadmap

详见 [ROADMAP.md](ROADMAP.md)。

近期方向包括：

- 扩展官方 JSON schema 覆盖
- 增强 PBIR 页面和视觉对象解析
- 增加 SARIF 输出，支持 GitHub code scanning
- 改进 TMDL 解析
- 支持大型仓库的 baseline 和 suppression

## Contributing

欢迎贡献。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 和
[ARCHITECTURE.md](ARCHITECTURE.md)。

提交 PR 前请运行：

```bash
ruff check .
mypy src
pytest --cov=pbip_doctor --cov-report=term-missing --cov-fail-under=80
```

## License

PBIP Doctor 使用 [MIT License](LICENSE)。
