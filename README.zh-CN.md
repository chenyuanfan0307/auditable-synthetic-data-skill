<p align="center">
  <img src="docs/assets/hero.svg" alt="可审计合成数据" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/chenyuanfan0307/auditable-synthetic-data-skill/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/chenyuanfan0307/auditable-synthetic-data-skill/ci.yml?branch=main&style=flat-square&label=tests&color=0f766e" /></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-1d4ed8?style=flat-square" />
  <img alt="Codex Skill" src="https://img.shields.io/badge/Codex-Skill-0b1628?style=flat-square" />
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-0f766e?style=flat-square" /></a>
</p>

<p align="center"><strong>有证据、有复现、有披露的合成工程数据。</strong></p>
<p align="center"><a href="README.md">English</a></p>

Auditable Synthetic Data 是一个 Codex Skill 和确定性 Python CLI。它用于核验工程标准与公开数据来源、分析授权 CSV、生成合成表格或传感器时序，并为每次生成保留来源、随机种子、哈希和质量诊断。

> [!IMPORTANT]
> 本项目不会隐藏合成来源或伪造实验。输出始终包含 `data_origin=synthetic`、生成清单、数据卡，并明确声明：**统计相似性不等于现场有效性。**

## 主要能力

- 记录来源类型、许可证与核验状态
- 使用经验边缘分布和高斯 Copula 校准授权参考数据
- 使用 YAML 规格生成工程传感器数据
- 固定随机种子并复现实验输入
- 输出 Manifest、Dataset Card 和质量报告
- 区分 `verified_reference`、`unverified_reference`、`evidence_informed_specification` 和 `user_specified`

## 快速安装

```powershell
git clone https://github.com/chenyuanfan0307/auditable-synthetic-data-skill.git
cd auditable-synthetic-data-skill
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\scripts\install-codex-skill.ps1
```

安装后重启 Codex，再调用 `$auditable-synthetic-data`。

## 三条命令

```powershell
$python = '.\.venv\Scripts\python.exe'
$cli = 'skills\auditable-synthetic-data\scripts\synthetic_data.py'

& $python $cli profile --input reference.csv --time-column timestamp `
  --source-ledger source_ledger.csv --output reference_profile.json

& $python $cli generate --profile reference_profile.json --rows 5000 `
  --seed 20260714 --output-dir run

& $python $cli validate --reference reference.csv --synthetic run\synthetic_data.csv `
  --time-column timestamp --output-dir run
```

没有真实参考数据时，可复制 [`spec_template.yaml`](skills/auditable-synthetic-data/assets/spec_template.yaml) 使用规格驱动模式。真实开放数据工作流见 [MetroPT-3 示例](examples/metropt-3/)。

## 固定输出

| 文件 | 用途 |
|---|---|
| `synthetic_data.csv` | 带强制披露字段的合成数据 |
| `generation_manifest.json` | 种子、算法、哈希、来源和证据等级 |
| `dataset_card.md` | 适用范围、限制和透明 Methods 描述 |
| `quality_report.md/json` | 分布、相关性、时序、缺失率与约束诊断 |
| `source_ledger.csv` | 已核验、未核验和受阻来源台账 |

默认阈值见[数据契约](skills/auditable-synthetic-data/references/data-contract.md)。报告 PASS 只代表诊断在阈值内，不代表真实实验或现场性能。

## 开发验证

```powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
& .\.venv\Scripts\python.exe -m pytest
```

代码采用 [MIT License](LICENSE)；真实参考数据继续遵守各自许可证和署名要求。
